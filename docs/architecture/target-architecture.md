# Target architecture (V1, up to diagnosis confirmation)

This is where we are going. How the code works **today** is in [`overview.md`](overview.md). The decisions behind this design are ADRs [0003](../decisions/0003-disease-cards-not-raw-chunks.md), [0007](../decisions/0007-calibrated-confidence.md), [0008](../decisions/0008-copyright-content-rule.md), [0009](../decisions/0009-supabase-pgvector.md) and [0010](../decisions/0010-rag-architecture-and-flow.md). Milestones M02–M06 fill in the details, and this doc is updated as they land.

## 1. Knowledge layers

```mermaid
flowchart TB
  subgraph Offline["Offline (ingestion + authoring)"]
    PDF[Book / guideline PDFs] --> P[Parser + book profile YAML]
    P --> T[Heading tree from PDF outline]
    T --> S[(Section store<br/>sections, tables, figure texts)]
    S --> C[Small chunks + contextual headers<br/>vector + full-text]
    S --> D[LLM card drafting<br/>field-level citations]
    D --> O[Overlap check ADR 0008]
    O --> R[Pediatrician review + sign-off]
    R --> K[(Disease cards<br/>signed versions only)]
  end
  subgraph Runtime
    F[Structured findings] --> Q[Candidate retrieval]
    K --> Q
    Q --> G[Diagnosis from cards]
  end
```

| Layer | What | Shown to users? |
| --- | --- | --- |
| **Ingestion** | Parse each source with a generic parser + per-book profile YAML. The heading tree comes from the PDF outline; Nelson Essentials has 2,853 outline entries, 7 levels. Tables are kept whole as units. Figures are described in text by a VLM; the images are never copied. | no |
| **Section store** | Full sections with `disease_id`, `section_type` and a page range. Small child chunks with a contextual header ("book › chapter › section") are indexed for search. Search results expand to the **full parent section** (small-to-big). | **no, internal only** (ADR 0008) |
| **Disease cards** | One per disease (ICD-11 ID), schema-validated, written in our own words, each field cited to section IDs. Source priority: BD guideline > WHO/IMCI > textbook. Conflicts are flagged and resolved by the pediatrician. | **yes**, with citations |

**Adding a book** = adding a `book_profiles/<book>.yaml` plus a `sources` row with its license. No per-book code.

## 2. Diagnosis flow

```mermaid
flowchart TD
  A[Intake + structured exam findings] --> B[Candidate-disease retrieval<br/>hybrid search over card clinical features<br/>+ symptom-disease links + rerank]
  B --> C[Fetch top 5-8 cards by ID<br/>no search noise]
  C --> D[LLM: card-grounded differential<br/>every claim cites a card field]
  D --> E[Citation verifier - code<br/>unsupported claims dropped]
  E --> F[Calibrated confidence<br/>self-consistency + criteria rules + top-2 margin]
  F --> G{Enough?}
  G -- no --> H[HITL 3b: targeted missing data<br/>not available / awaiting report]
  H --> D
  G -- yes --> I[HITL 3: doctor confirms diagnosis]
```

What changes compared with today:
- **Retrieval moves before diagnosis.** Today the diagnosis is generated from the LLM's memory and only verified afterwards.
- **Stage 1C-i is removed:** findings arrive structured.
- **The hard-coded chapter list is gone.**
- **Confidence becomes calibrated** (ADR 0007).
- **Card fallback:** if a needed fact is not in a card, the system fetches full parent sections, but only from sources licensed for the product (ADR 0008). Otherwise it says "not in knowledge base" and defers to the doctor.

## 3. Data model (Supabase Postgres + pgvector)

Clinical tables (doctors, patients, sessions, HITL logs, reports) stay as in [`schema.sql`](schema.sql). Knowledge tables are separate and never contain patient data.

```mermaid
erDiagram
  sources ||--o{ documents : has
  documents ||--o{ sections : contains
  sections ||--o{ sections : parent_of
  sections ||--o{ chunks : split_into
  sections ||--o{ kb_tables : has
  sections ||--o{ figures : has
  diseases ||--o{ cards : described_by
  cards ||--o{ card_fields : has
  card_fields ||--o{ card_citations : cites
  card_citations }o--|| sections : points_to
  cards ||--o{ card_reviews : reviewed_in
```

| Table | Key columns |
| --- | --- |
| `sources` | title, edition, publisher, license, commercial_use, priority |
| `sections` | document_id, parent_id, path, title, level, page_start, page_end, section_type, disease_id, text, content_hash |
| `chunks` | section_id, contextual_header, text, `embedding vector(d)`, `tsv tsvector` |
| `diseases` | icd11_code, name, synonyms[] |
| `cards` | disease_id, version, status (draft/in_review/signed/retired) |
| `card_fields` | card_id, field, value (JSON), conflict_flag |
| `card_citations` | card_field_id, section_id, quote_hash (no verbatim quote stored for serving) |
| `card_reviews` | card_id, version, reviewer, decision, notes, signed_at |

The final DDL is set in M02.

## 4. Model roles

| Task | Model type | Notes |
| --- | --- | --- |
| Clinical reasoning (differential) | strong hosted frontier LLM (Amazon Bedrock, ADR 0013) | picked by eval; open-weight medical models (e.g. MedGemma) are eval candidates, mainly for future in-country hosting (PDPO) |
| Extraction, small structuring | small, cheap hosted LLM | |
| Doses, interactions, red flags, vitals | **deterministic engines** (ADR 0004) | after M08 (Stage 2) |
| PDF parsing (offline) | own layout rules on PyMuPDF; Docling as the alternative | M03a bake-off, [ADR 0015](../decisions/0015-pdf-parser-rules.md) |
| Lab-report photos | vision-capable hosted model | lab values always confirmed by a doctor |
| Book figures | written notes, no model call in the pipeline (M03b) | a doctor checks every flowchart before its steps are used |
| X-ray image interpretation | **not in V1** | regulated device risk; use the radiologist's report |
| Embeddings | hosted embedding model | Titan V2, 1024, for section chunks and the card index (ADR 0014, 0018) |
| Eval judge | pinned LLM + prompt version | trusted only after calibration (framework) |

## 5. Observability

Every graph node and LLM call is traced in Langfuse (M00), with:
- inputs and outputs (synthetic data in dev; PHI redaction before any real data);
- latency, tokens and cost;
- the IDs of the retrieved cards/sections.

A session can be replayed from its LangGraph checkpoint.
