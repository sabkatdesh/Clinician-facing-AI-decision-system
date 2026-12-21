# PDF Extraction (Tables, Figures, Flowcharts) and High-Recall Clinical RAG over Medical Textbooks (state as of Dec 2026)

Scope note: research done 2026-12-21 with web search/fetch. Many of the 2026 sources are arXiv preprints (not peer-reviewed) or vendor/third-party blogs. Benchmark numbers differ across benchmark versions (OmniDocBench v1.5 vs v1.6) and evaluation protocols, so cross-source comparison is approximate. Items marked "background knowledge" in Inferences were not re-verified in this session.

## 1. PDF parsing tools: table/figure performance, benchmarks, cost, licensing

### Takeaway
In 2026 the best open document parsers are small (about 1B-parameter) vision-language "document parsing" models: PaddleOCR-VL, MinerU2.5-Pro and GLM-OCR. They top OmniDocBench at about 95-97 overall and run cheaply on your own GPU. Hosted APIs are the practical alternative at about $1-15 per 1,000 pages: Mistral OCR is cheap and strong, and LlamaParse Agentic costs more. Older pipeline tools (Docling, Marker) are good for orchestration and structure but trail the VLM parsers on hard pages. Licensing varies a lot and matters for a startup.

### Cited Findings
**OmniDocBench (the main end-to-end parsing benchmark, CVPR 2025, by OpenDataLab):**
- Repo and official leaderboard: [OmniDocBench GitHub](https://github.com/opendatalab/OmniDocBench). It evaluates text, formulas, tables (TEDS) and reading order across varied document types.
- PaddleOCR-VL-1.6 scores 96.34% on OmniDocBench v1.6 (0.9B params, Apache-2.0). MinerU2.5-Pro scores 95.75% (1.2B, "Apache-2.0 with additional terms"). GLM-OCR scores 95.22% on v1.6 and 94.62% on v1.5 (0.9B, MIT). Large general VLMs score lower: Qwen3-VL-235B 89.78%, Ovis2.6-30B-A3B 93.70%. — [Roboflow, "Best Open-Source OCR Models in 2026", Aug 3 2026](https://roboflow.com/blog/best-open-source-ocr-models)
- The PaddleOCR-VL-1.6 paper reports 96.33 overall, the best among the compared models. In the same table dots.ocr is 90.77 and the older MinerU-2.5 about 93.04. — [PaddleOCR-VL-1.6 arXiv 2606.03264](https://arxiv.org/pdf/2606.03264) (as summarized by search)
- PaddleOCR-VL-1.8 claims 97.44 overall (Dec 2026, self-reported). — [arXiv 2612.04209](https://arxiv.org/pdf/2612.04209)
- A Koncile roundup lists OXR-1.0 at 97.03 (paid licence) and TeleOCR at 96.91. These could not be verified against the official leaderboard. — [Koncile](https://www.koncile.ai/en/ressources/10-open-source-ocr-tools-you-should-know-about)
- A separate benchmark, Real5-OmniDocBench, physically reconstructs OmniDocBench pages "in the wild" (photographed or scanned) to test robustness. — [arXiv 2603.04205](https://arxiv.org/pdf/2603.04205)
- Aggregated leaderboard snapshots: [CodeSOTA OmniDocBench](https://www.codesota.com/ocr/benchmark/omnidocbench). These were April 2026 snapshots, and their composite scores differ from the papers.

**olmOCR-Bench (Ai2, unit-test style benchmark):**
- In the olmOCR 2 paper, Marker 1.10.1 scores 76.1 ± 1.1 and the Mistral OCR API 72.0 ± 1.1. Ai2 reproduced these in-house except where marked. — [olmOCR 2, arXiv 2510.19817](https://arxiv.org/pdf/2510.19817); original olmOCR: [arXiv 2502.18443](https://arxiv.org/html/2502.18443)
- Chandra OCR 2 scores 85.8% on olmOCR-Bench (Modified OpenRAIL-M licence), and dots.mocr (~3B, MIT with additional terms) 83.9%. — [Roboflow](https://roboflow.com/blog/best-open-source-ocr-models); [dots.mocr HF card](https://huggingface.co/dots-studio/dots.mocr)
- In an independent reproducible run on a 40-document, 223-test subset, Mistral OCR 4 scored 74.9%, Marker 55.2% and Docling 37.7%. — [ukanwat/ocr4-structure-benchmark](https://github.com/ukanwat/ocr4-structure-benchmark)
- Mistral OCR 4 reports 85.20 on olmOCR-Bench in vendor-reported material. This is unverified. — [agentpedia roundup](https://agentpedia.codes/blog/best-ocr-and-document-parsing-apis-for-ai-agents-2026)
- dots.ocr paper (single-VLM multilingual layout parsing): [arXiv 2512.02498](https://arxiv.org/pdf/2512.02498)

**Hosted APIs: accuracy and price:**
- Mistral OCR: OCR 4.1 costs $4 per 1,000 pages ($0.4 per 1,000 for cached input), and Document AI $5 per 1,000 pages. Older OCR 3 costs $2 per 1,000 pages, or $1 per 1,000 with the Batch API. — [Mistral pricing](https://mistral.ai/pricing/api/); [Mistral OCR 3 model card](https://docs.mistral.ai/models/ocr-3-25-12)
- LlamaParse v2 tiers cost Fast 1, Cost-effective 3 and Agentic 10 credits per page. Credits cost $1.50 per 1,000 (pay-as-you-go) or $1.25 per 1,000 (Pro), so Agentic is about $15 per 1,000 pages (computed). Layout extraction adds 3 credits per page. Sources conflict on Agentic Plus: 25 vs 45 credits per page. — [LlamaParse pricing](https://developers.llamaindex.ai/llamaparse/general/pricing/); [tiers](https://developers.llamaindex.ai/llamaparse/parse/guides/tiers/)
- On VLM-based parsing (Gemini/GPT/Claude), Mistral's own tables put Mistral OCR ahead of Gemini 2.0 Flash. — [Mistral OCR announcement](https://mistral.ai/news/mistral-ocr). Reducto's independent test contradicts this: on its sample, which included a military medical report, Mistral OCR was 43.4% less accurate than Gemini 2.0 Flash. — [Reducto blog](https://reducto.ai/blog/lvm-ocr-accuracy-mistral-gemini)
- OpenRouter's benchmark rates mistral-ocr best value at about $2.02 per 1,000 pages. — [OpenRouter](https://openrouter.ai/blog/insights/best-ocr-model/). Gemini 2.0 Flash converted about 6,000 pages per dollar in 2025. — [Gigazine](https://www.gigazine.net/gsc_news/en/20250210-ingesting-pdf-gemini-2-0)

**Licensing:**
- Marker (Datalab): the code is Apache-2.0. The model weights use a modified AI Pubs OpenRAIL-M licence, free for research, personal use and startups under $5M funding/revenue. — [marker-pdf on PyPI](https://pypi.org/project/marker-pdf/)
- MinerU: older releases are AGPL-3.0 (including AGPL dependencies such as YOLO and PyMuPDF). — [MinerU README mirror](https://www.huggingface.co/spaces/derful/MinerU/blob/main/README.md); [medevel](https://medevel.com/mineru/). A single secondary source says that around June 2026 the licence moved to a custom "MinerU Open Source License" based on Apache-2.0, with thresholds of 100M MAU or $20M monthly revenue plus attribution for online services. — [Qiita](https://qiita.com/kai_kou/items/5895061d4aed6d7b2864). Roboflow calls MinerU2.5-Pro "Apache-2.0 with additional terms", which is consistent with that. — [Roboflow](https://roboflow.com/blog/best-open-source-ocr-models)
- Docling (IBM) is MIT-licensed. — [pasqualepillitteri.it roundup](https://pasqualepillitteri.it/en/news/25568/best-local-ocr-pc-server-2026). The same roundup lists PaddleOCR, GLM-OCR, Docling and olmOCR as Apache-2.0 or MIT.

### Inferences
- For born-digital textbook PDFs like Cecil, Davidson's and Nelson, the hard parts are multi-column layout, tables that span pages, boxed "key points" and algorithm figures, not OCR of characters. That favours layout-aware VLM parsers (PaddleOCR-VL, MinerU2.5, GLM-OCR, dots.ocr) or hosted Mistral OCR or LlamaParse Agentic over plain text-layer extraction (PyMuPDF, Unstructured "fast").
- Docling remains useful as an orchestration and document-model layer. From background knowledge: it produces a hierarchical DoclingDocument with headings, tables via TableFormer, and figures with captions, and it can plug in VLM backends. Its raw accuracy on hard pages trails the VLM parsers in the one independent run.
- Nougat, GOT-OCR and DeepSeek-OCR did not appear in the 2026 top tables I found. Nougat is from 2023 and aimed at scientific/maths papers, so it is likely superseded for this use case (background knowledge).
- Practical pick: use one open VLM parser as the primary, either PaddleOCR-VL (Apache-2.0, cleanest licence) or MinerU2.5 (check the current licence). Use Mistral OCR (batch) or a frontier VLM as a second opinion on pages flagged as table/figure-heavy, and diff the outputs.

### Gaps
- No medical-textbook-specific parsing benchmark was found. All numbers come from general documents. The user should build a 50–100-page gold sample from their own books, mixing tables, flowcharts and boxes.
- Not found this session: current 2026 prices for Azure AI Document Intelligence, Google Document AI and AWS Textract, and current benchmark numbers for Unstructured, Nougat, GOT-OCR and DeepSeek-OCR.
- Table-specific TEDS scores per tool were not extracted. They are on the OmniDocBench leaderboard.
- The current official MinerU LICENSE file and the PaddleOCR-VL weight licence were not checked directly.

## 2. Visual / multimodal retrieval (ColPali, ColQwen, VisRAG, page images): when is it better?

### Takeaway
Late-interaction page-image retrieval (ColPali/ColQwen) clearly beats OCR text when the target is a flowchart and the query is paraphrased. But page-level visual retrieval was clearly worse than structure-aware element retrieval for clinical guideline evidence in general. The best design is hybrid: structured text units for retrieval and grounding, with page or figure images kept as attachments and as an extra visual index for algorithm figures.

### Cited Findings
- **Case2Flow / FlowAtlas** (KIT + University Hospital Essen, arXiv Aug 2026): 202 flowcharts from about 2,080 guideline PDFs (CDC, WHO, ESMO, Onkopedia) and 1,911 synthetic case-to-flowchart pairs. Recall@1 on the mixed 257-chart pool: ColQwen3 78.44%, ColQwen3+CRISP 83.69%, ColPali 55.48% rising to 70.98% with CRISP. The best text pipeline (VLM captioning + BM25) reaches 71.83%; CLIP reaches 15.17%. Text pipelines degrade on paraphrased queries and strong visual models hold up better. Failure modes include over-weighting generic tokens ("patient", "mg"), spurious matches on blank background, and confusion with topical neighbours. In blinded physician rating of 50 real case reports, the system returned an acceptable chart 48% of the time and a directly applicable one 28%. — [arXiv 2608.26414](https://arxiv.org/html/2608.26414)
- **From PDF to Evidence** (Lin & Du, ICASSP 2027 submission): 26 clinical guidelines, 3,619 pages (Chinese and English), 199 queries. Pages are parsed into typed units: sections, table rows, flowchart paths (one per directed edge) and graded recommendations. With hybrid retrieval, Element Hit@1 is 0.382 and MRR_e improves by 0.107 over per-element OCR text (p=0.002). Page Hit@5 is matched (0.879 vs 0.889) while the method uses 3.8x less context. It clearly beats the ColPali page-level baseline (PH@5 0.497; another summary gives PH@1 0.332). — [arXiv abs 2609.33447](https://arxiv.org/abs/2609.33447)
- A biomedical study compared four augmentations built with Docling: none, text RAG, multimodal conversion, and ColPali late-interaction retrieval. The snippet reports ColPali as top on several metrics, but the excerpt was fragmentary. — [arXiv 2512.16802](https://arxiv.org/pdf/2512.16802)
- Text-only retrieval systematically discards dosage tables, diagnostic flowcharts and anatomical diagrams. ColPali produces about 1,000 patch vectors per page, a large storage cost. — search summaries of [arXiv 2604.27724](https://arxiv.org/html/2604.27724v1) and related papers
- Fine-tuning MedGemma for clinical captioning of figures and tables improved multimodal RAG over Malaysian clinical practice guidelines. — [arXiv 2510.15418](https://arxiv.org/pdf/2510.15418)

### Inferences
- For about 20 textbooks (~30–60k pages), a ColQwen page index costs about 1,000 vectors × 60k pages = ~60M vectors. That is feasible with binarisation or token pooling but heavy. A cheaper path is to index only pages or figures flagged by the parser as figure, algorithm or table, about 10–20% of pages.
- Recommended split:
  - Text: convert tables to Markdown/HTML plus an LLM summary, and convert algorithms to a text "decision path" representation.
  - Visual: store the cropped figure image and serve it to a multimodal LLM at answer time, so the clinician sees the original algorithm. This also mitigates errors from flowchart-to-text conversion.
- Always evaluate with paraphrased, lay-language patient-case queries, not textbook wording. That is where text-only retrieval fails.

### Gaps
- No study found compares visual and text retrieval on medical textbooks specifically, as opposed to guidelines.
- VisRAG was not specifically researched this session.
- These arXiv IDs (2608.x, 2609.x) are recent preprints and not yet peer-reviewed.

## 3. Chunking strategies that preserve complete clinical sections

### Takeaway
The "half-retrieved management plan" problem is mostly a retrieval-unit problem, not an embedding problem. Benchmarks show advanced chunking gives inconsistent gains on general corpora. But retrieving small units and returning the whole parent section (small-to-big), anchored on the textbook's own heading hierarchy, directly targets the completeness failure. Contextual retrieval plus reranking adds a further, documented reduction in retrieval failures.

### Cited Findings
- **Anthropic Contextual Retrieval:** baseline top-20 retrieval failure is 5.7%. Contextual embeddings cut it to 3.7% (−35%), adding contextual BM25 to 2.9% (−49%), and adding reranking to 1.9% (−67%). Retrieve 150, rerank, pass the top 20; 20 beat 5 or 10. Each chunk gets 50–100 tokens of LLM-generated context prepended. Cost is about $1.02 per million document tokens with prompt caching (Claude 3 Haiku, 800-token chunks, 8k documents). For knowledge bases under about 200k tokens, skip RAG and put everything in the prompt. — [Anthropic](https://www.anthropic.com/news/contextual-retrieval)
- A 2026 benchmark of 36 chunking strategies across 6 domains and 5 embedding models found Paragraph Group Chunking best (mean nDCG@5 ≈ 0.459, Hit@5 ≈ 59%). — [arXiv 2603.06976](https://arxiv.org/html/2603.06976v1)
- Late chunking vs contextual retrieval: contextual retrieval keeps coherence better but costs more compute, while late chunking is cheaper but loses some relevance and completeness. — [arXiv 2504.19754](https://arxiv.org/abs/2504.19754)
- A reproduction study found contextualised chunking improves in-corpus retrieval but degrades in-document retrieval. — [arXiv 2602.16974](https://arxiv.org/html/2602.16974v1)
- Splunk's review of the benchmarks: fixed-size chunking beat semantic chunking on 3 of 5 datasets in a 2025 study, and the embedding model mattered more than the chunking method. Reserve advanced chunking for identified failures. — [Splunk blog](https://www.splunk.com/en_us/blog/artificial-intelligence/chunking-techniques.html)
- MedRAG's textbook corpus split 18 textbooks into about 125.8k snippets averaging 182 tokens. — [MIRAGE/MedRAG, arXiv 2402.13178](https://arxiv.org/abs/2402.13178)
- Structure-aware units (sections, table rows, flowchart paths) improved element ranking with 3.8x less context in guidelines. — [arXiv 2609.33447](https://arxiv.org/abs/2609.33447)

### Inferences
- Red flag: the user's plan of about 1M chunks for about 20 textbooks implies very small chunks. MedRAG used about 126k snippets of 182 tokens for 18 textbooks. Tiny chunks like these almost guarantee "criteria retrieved, management missing" fragments. Fewer, structurally defined units with parent expansion should help more than further tuning of the reranker or the corrective-RAG loop.
- Recommended retrieval-unit design:
  1. Parse each book into a heading tree: Book > Part > Chapter (disease) > Section (Clinical features / Diagnosis / Investigations / Management / Prognosis) > Subsection, using the parser's heading detection plus the book's TOC.
  2. Index small "leaf" units: paragraphs, table rows with their header, each bullet list, and algorithm paths. Each unit carries contextual-retrieval style context ("Nelson Ch. X, Acute bronchiolitis > Management").
  3. At retrieval, map hits back to their parent section. Return the full section, or the whole disease chapter if it is under about 10–20k tokens.
  4. If the query asks for management, always also pull the sibling "Management/Treatment" section of the same disease node. This is a deterministic, structure-driven expansion, not an LLM hack.
- Long-context models make "whole disease chapter as the unit" viable: one disease in Cecil or Nelson is typically a few thousand to about 20k tokens (estimate). Retrieve the chapter IDs, then load the full chapters.
- Table-as-unit: keep each table intact (Markdown/HTML) with its caption, a one-paragraph LLM summary, and its parent heading path. Embed the summary and caption, and return the full table.
- RAPTOR (recursive summary trees) mainly helps thematic "big picture" questions. A textbook's own heading tree is already a high-quality human-made hierarchy, so a RAPTOR-style summary tree is likely redundant here (background knowledge; not benchmarked this session).

### Gaps
- No benchmark found specifically measures parent-document/small-to-big against flat chunking on clinical completeness.
- RAPTOR medical results were not retrieved this session.

## 4. Knowledge-graph / structured approaches (disease cards, GraphRAG/LightRAG, ontologies)

### Takeaway
Graph RAG for medicine has peer-reviewed support (MedGraphRAG, ACL 2025, which uses UMLS as its foundational layer). But the most defensible "professional" move for textbook content is a schema-first structured layer: "disease cards" extracted from sections and grounded in source spans. Ontology codes (SNOMED CT/ICD-11/UMLS CUIs) on those cards and on queries serve as a normalisation and expansion tool.

### Cited Findings
- MedGraphRAG (ACL 2025) is a graph-based medical RAG that links user documents to credible papers and to foundational medical dictionaries, with UMLS as the base layer. It reports outperforming state-of-the-art models on 9 medical QA benchmarks, 2 health fact-checking sets and long-form generation (self-reported). — [arXiv 2408.04187](https://arxiv.org/html/2408.04187v2); [ACL Anthology 2025.acl-long.1381](https://aclanthology.org/2025.acl-long.1381); code at github.com/MedicineToken/Medical-Graph-RAG
- AMG-RAG (Agentic Medical Graph-RAG) automates building and continuously updating medical knowledge graphs. — [arXiv 2502.13010](https://arxiv.org/html/2502.13010v3)
- Structured "evidence units" that follow document structure (table rows, flowchart paths, graded recommendations) outperform per-element OCR text for element-level ranking in guidelines. — [arXiv 2609.33447](https://arxiv.org/abs/2609.33447)

### Inferences
- A disease card schema, for example: {disease, ICD-11/SNOMED code, definition, epidemiology, clinical features, diagnostic criteria, investigations (first-line/confirmatory), differentials, management (first/second line, by severity, paediatric dosing), complications, red flags, source spans with page and book}.
  - Build cards by LLM extraction from the already section-scoped text, constrained by a JSON schema, with every field carrying source citations.
  - Cards give the system completeness by construction: a management query returns the whole management field.
  - This is also publishable: "textbook-to-structured-clinical-knowledge with provenance, evaluated for completeness".
- Use the cards plus the original section text together. The card is the index and checklist, and the raw text is the evidence given to the LLM. This avoids losing nuance through LLM summarisation.
- Use GraphRAG/LightRAG-style entity graphs selectively, for cross-book links (disease ↔ drug ↔ finding) and differential diagnosis. They are not required to fix completeness. LightRAG medical results were not found this session.
- Ontologies: map query terms and card entities to UMLS CUIs and SNOMED CT concepts for synonym expansion (MI ↔ myocardial infarction ↔ heart attack) and for linking to FHIR (Condition.code uses SNOMED/ICD). Licensing: UMLS needs a free NLM licence, and SNOMED CT is free in member countries (affiliate licence otherwise). This is background knowledge, not verified this session.

### Gaps
- No 2025–2026 evaluation of UMLS-based query expansion in clinical RAG was found in this session.
- No LightRAG medical benchmark was found.
- No published study of "disease cards from textbooks" was found. This is potentially a novelty for the user, but a deeper literature search is needed before claiming it.

## 5. Evaluating retrieval completeness for clinical RAG and building a gold set

### Takeaway
Existing medical RAG benchmarks (MIRAGE) are multiple-choice and do not measure management-plan completeness. The user needs their own gold set where each query is annotated with all required evidence units, plus element-level recall metrics. Context recall in the RAGAS style and element Hit@k / MRR in the style of the guideline paper are appropriate.

### Cited Findings
- MIRAGE has 7,663 questions from 5 medical QA datasets and evaluates 41 combinations of corpora, retrievers and LLMs. It is multiple-choice only. Textbooks and StatPearls helped mainly on exam-style questions, while PubMed was robust across tasks. BM25 and MedCPT were strong retrievers, and combining retrievers helped. The paper found log-linear scaling and "lost-in-the-middle" effects. — [arXiv 2402.13178](https://arxiv.org/abs/2402.13178); [MedRAG GitHub](https://github.com/Teddy-XiongGZ/MedRAG); follow-up comparing BM25/TF-IDF/MedCPT/RRF: [arXiv 2606.04127](https://arxiv.org/html/2606.04127)
- Element-level metrics (Element Hit@k, MRR_e, Page Hit@k) and a context-size measure (3.8x less context) are used for clinical guideline retrieval. — [arXiv 2609.33447](https://arxiv.org/abs/2609.33447)
- Physician blinded rating (acceptable / directly applicable) is used as an external validation step. — [arXiv 2608.26414](https://arxiv.org/html/2608.26414)
- Retrieval failure rate at top-k is used as the metric in contextual retrieval. — [Anthropic](https://www.anthropic.com/news/contextual-retrieval)

### Inferences
- Gold set recipe:
  1. Pick about 100–200 diseases across the target niche.
  2. For each, write 3–5 queries: a patient-case vignette, a "management of X" question, a "diagnostic criteria" question and a paraphrased lay version.
  3. A clinician marks the complete set of required evidence units in the parsed corpus, e.g. "management requires sections 4.3.1–4.3.4 plus Table 112-3 plus Figure 112-2".
  4. Measure:
     - Required-unit recall@k (completeness)
     - Precision and context tokens used
     - Answer-level checklist coverage, where an LLM judge plus clinician spot-checks verify every required management step is present
     - Faithfulness/citation accuracy
- RAGAS-style "context recall" can be computed against this gold checklist. Report it per content type (prose, table, flowchart), since that is the user's specific failure.
- This gold set (completeness-annotated, multimodal, textbook-sourced) is itself a publishable contribution, given that MIRAGE does not cover it.

### Gaps
- Current RAGAS metric definitions and versions were not fetched this session.
- No existing public benchmark found that targets management-plan completeness.

## 6. Recommended 2026 pipeline and cost to process ~20 textbooks

### Takeaway
A professional pipeline would have these stages, all of which are defensible and reproducible rather than "LLM hacks":
1. A layout-aware VLM parser, with a second parser on hard pages.
2. A document tree built from headings.
3. Typed units: prose, table, figure/algorithm.
4. Contextual hybrid indexing plus reranking.
5. Parent-section expansion at retrieval.
6. Schema-validated disease cards with provenance.
7. Visual retrieval and image passthrough for algorithms.
8. A completeness-annotated gold set.

One-time parsing for about 20 textbooks costs from tens to a few hundred US dollars, depending on the tool.

### Cited Findings (price inputs)
- Mistral OCR 4.1 costs $4 per 1,000 pages, and OCR 3 batch $1 per 1,000 pages. — [Mistral pricing](https://mistral.ai/pricing/api/); [OCR 3 card](https://docs.mistral.ai/models/ocr-3-25-12)
- LlamaParse Agentic is 10 credits per page at $1.25–1.50 per 1,000 credits. — [LlamaParse pricing](https://developers.llamaindex.ai/llamaparse/general/pricing/)
- Gemini 3 Flash costs about $0.0044 per page according to a third-party comparison. — [search summary of LlamaIndex/third-party comparisons](https://www.llamaindex.ai/agents/llamaparse-vs-gpt-claude-and-gemini-for-pdf-parsing-2026)
- Contextual chunk enrichment costs about $1.02 per million document tokens (Claude 3 Haiku pricing at the time). — [Anthropic](https://www.anthropic.com/news/contextual-retrieval)
- Open parsers (PaddleOCR-VL 0.9B, MinerU2.5 1.2B, GLM-OCR 0.9B) are small enough to self-host. — [Roboflow](https://roboflow.com/blog/best-open-source-ocr-models)

### Inferences (cost estimate; my arithmetic, assumptions stated)
- Assumption: 20 books × 1,500–3,000 pages = **30k–60k pages**, and about 600–800 text tokens per page, so **~20–50M tokens** in total.
- Parsing cost:

  | Option | Price | Cost for 30–60k pages |
  |---|---|---|
  | Mistral OCR 3 batch | $1 / 1k pages | $30–60 |
  | Mistral OCR 4.1 | $4 / 1k pages | $120–240 |
  | Gemini Flash-class VLM | ~$0.0044 / page | ~$130–260 |
  | LlamaParse Agentic | ~$15 / 1k pages | ~$450–900 |
  | Self-hosted PaddleOCR-VL / MinerU | GPU time only | roughly a day or less on one modern GPU (unverified throughput) |

- Contextual retrieval enrichment costs about $20–50 at the Haiku-era rate. It could be several times more with newer models, which is still small.
- Disease-card extraction, at about 3,000–6,000 disease sections × ~10–20k input tokens, comes to ~30–120M input tokens. That is tens to low hundreds of dollars on a mid-tier model with caching (rough estimate).
- Overall, one-time processing for the corpus is plausibly **under $1,000** even with redundancy (two parsers on hard pages plus LLM enrichment). Engineering time and clinician QA are the real costs.
- Copyright caveat: Cecil, Davidson's and Nelson are copyrighted (Elsevier). Ingesting them for a commercial product needs a licence. For a paper or internal research this is a lesser issue, but it is a serious startup risk. The structured-card approach does not remove it. This is background knowledge, and legal advice is needed.
- Suggested pipeline (concrete):
  1. **Parse:** PaddleOCR-VL or MinerU2.5 as the primary, giving Markdown/JSON with layout blocks, tables as HTML, and figure crops. Use the book TOC and bookmarks to build the heading tree. Route pages classified as table- or figure-heavy to a second parser (Mistral OCR or a frontier VLM). Flag disagreements for review.
  2. **Normalise:** tables stay intact with caption and headers, plus an LLM summary. Algorithm figures get (a) the cropped image, (b) a VLM-generated decision-path text (node → condition → next step), checked by a human for a sample, and (c) an optional ColQwen visual index.
  3. **Units and metadata:** each unit carries book, edition, chapter, heading path, disease concept (SNOMED/ICD-11), section type (dx/ix/mx), page numbers and bounding boxes.
  4. **Index (Weaviate):**
     - Hybrid BM25 plus dense embeddings on contextualised leaf units (Anthropic-style context).
     - A biomedical retriever such as MedCPT as an extra signal (MIRAGE found it strong).
     - Rerank over about 150 candidates.
  5. **Retrieve:**
     - Resolve the query to a disease concept or concepts.
     - Retrieve leaf units, then aggregate to parent sections.
     - Deterministically expand to sibling management/diagnosis sections and linked tables or algorithms.
     - Pack full sections or chapters into a long-context model.
     - Attach the original table and figure images for the multimodal LLM and for clinician display.
  6. **Structured layer:** disease cards validated against a JSON schema with field-level citations, used as a completeness checklist ("did the answer cover first-line, second-line, monitoring, referral?").
  7. **Evaluate:** completeness-annotated gold set (section 5), with regression tests on every pipeline change.

### Gaps
- No page counts for the specific textbooks were verified.
- Self-hosted throughput (pages per GPU-hour) for PaddleOCR-VL and MinerU was not retrieved.
- Current Azure, Google Document AI and Textract prices are missing.
- The Gemini 3 Flash per-page figure comes from a third-party summary, not Google's price sheet.
