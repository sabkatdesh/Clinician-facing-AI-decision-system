# Decisions (ADRs)

Each file records **one** decision: what we chose, why, and what we rejected. Decisions are the "why" a new session can't recover from the code.

- **New decision:** copy [`0000-template.md`](0000-template.md) to the next number and add a row below. Status starts at `proposed`, and becomes `accepted` once the owner agrees.
- **Changing a decision:** don't edit the old ADR's content. Write a new ADR, then set the old one's status to `superseded by NNNN`.
- **Rule for Claude:** a decision with status `accepted` is not reopened inside a coding task. If the code fights it, stop and raise it with the owner.

| # | Decision | Status |
| --- | --- | --- |
| [0001](0001-pediatrics-bangladesh-niche.md) | Start with pediatrics in Bangladesh, one anchor hospital | accepted |
| [0002](0002-two-versions.md) | Split the product: V1 = Stage 1+2, V2 = Stage 3+4 | accepted |
| [0003](0003-disease-cards-not-raw-chunks.md) | Knowledge = pediatrician-approved disease cards, not raw textbook chunks | accepted |
| [0004](0004-deterministic-safety-engines.md) | Dosing, interactions, red flags and vitals are rule engines, never the LLM | accepted |
| [0005](0005-system-is-the-ehr-fhir.md) | The system is the EHR, stored as FHIR R4; interop shown via a SMART/CDS Hooks demo | accepted |
| [0006](0006-case-lifecycle.md) | Cases close only by a doctor; a no-show becomes "lost to follow-up", never auto-resolved | accepted |
| [0007](0007-calibrated-confidence.md) | Replace the self-reported 0.90 confidence with calibrated confidence | accepted |
| [0008](0008-copyright-content-rule.md) | Product shows only our own cited cards; verbatim book text stays internal | accepted |
| [0009](0009-supabase-pgvector.md) | Supabase Postgres + pgvector replaces Weaviate for all knowledge layers | accepted |
| [0010](0010-rag-architecture-and-flow.md) | Three knowledge layers; retrieval before diagnosis; no GraphRAG | accepted (direction) |
| [0011](0011-evaluation-and-clinical-grade-tiers.md) | Evaluation datasets, metrics (incl. RAGAS) and clinical-grade tiers T0–T4 | proposed |
| [0012](0012-observability-langfuse.md) | Langfuse tracing, metadata-only by default; no patient text or error text leaves the process | accepted |
| [0013](0013-llm-on-bedrock.md) | LLM is Claude on Amazon Bedrock, one client | accepted |
| [0014](0014-embeddings-titan-v2.md) | Embeddings: Titan Text V2 on Bedrock, 1024 dimensions | accepted |
| [0015](0015-pdf-parser-rules.md) | Books are parsed by our own layout rules on PyMuPDF | accepted |
| [0016](0016-ai-checked-beta-cards.md) | AI-checked cards for the beta; a doctor signs before real patients | accepted |
| [0017](0017-card-format-and-copy-rule.md) | Card format, source priority and the 10-word copy rule | accepted |
| [0018](0018-retrieval-v2.md) | Retrieval v2 reads whole cards and finds diseases from a claim index | proposed |
| [0019](0019-differential-citations-out-of-kb.md) | Differential returns ids, code checks them; unsourced names kept apart | proposed |
| [0020](0020-confidence-from-samples-and-cards.md) | Confidence from sample agreement and card claims; targeted questions | proposed |
| [0021](0021-structured-intake-and-findings.md) | Intake and examination are sent as structured data; no text round trip | proposed |
| [0022](0022-reference-ranges-in-code.md) | Lab and vital reference ranges are a cited data file applied by code | proposed |
| [0023](0023-prototype-for-presentation.md) | A presentation prototype first; an AI stand-in does the pediatric review | accepted |
