# PLAN (replaces the old one). 4 steps, in order. Do ONE step per session, then stop.

Rules for all steps
- NO git commands at all (no init/add/commit/status/diff/push). The owner handles git. List files touched instead.
- Never open, print or copy values from `.env`. Variable NAMES only.
- Do not edit prompt text, parser classes, Pydantic fields, validator logic, frozen constants
  (K=250, ALPHA=0.5, TOP_N=15, USE_RERANK, CONFIDENCE_THRESHOLD=0.90, MAX_CRAG_ATTEMPTS=3, preference_score weights,
  INTENT_TO_SUBSECTION, indexing chunking constants), LangGraph node/edge names, API routes, Celery task name strings
  (`tasks.run_pipeline_task`, `tasks.resume_pipeline_task`), Supabase table/column names.
- crag.py stays on Gemini. Do not touch its logic.
- If anything is unclear or fails: write the question in docs/QUESTIONS.md and stop. Do not improvise.
- Live calls (Azure, Weaviate, Supabase) only where a step says so.
- Dev machine is Windows PowerShell. Use `python -m`, no bash-only syntax.

---------------------------------------------------------------------------------------------------
## STEP 1 — requirements file
- [ ] Scan every .py file's imports. Write `requirements.txt` with only packages the project really uses
      (include `langchain-openai` and `certifi`; keep `langchain-groq` and `langchain-google-genai` only while some file
      still imports them). Pin versions that are installed in the current venv (`pip freeze` is allowed);
      do not upgrade or downgrade anything.
Acceptance: `pip install -r requirements.txt --dry-run` shows no conflicts; every third-party import in the code
maps to a line in requirements.txt (list any that don't).

**Result (partial pass — checkbox NOT ticked, two blockers in QUESTIONS.md):**
1. `requirements.txt` written: 9 pinned packages + 10 unversioned packages covering all third-party imports found.
2. Pinned-only dry-run PASSED: all 9 versions already satisfied, no conflicts.
3. Full dry-run BLOCKED: `cohere` caused indefinite pip backtracking (likely needs `requests>=2.32.5`; env has 2.32.4). See Q2.
4. `chapter_findings.py` is missing from the project directory — imported by `rag_llm.py` and `main_2.py`. See Q1.

## STEP 2 — switch all LLM calls to Azure gpt-5-mini (flat files, before any move)
- [ ] In prompts.py replace the 4 ChatGroq objects (GPT_OSS_120B, GPT_OSS_20B, LLAMA_3_70B, LLAMA_4_SCOUT) with
      `ChatOpenAI(model=AZURE_FOUNDRY_DEPLOYMENT, base_url=AZURE_FOUNDRY_ENDPOINT, api_key=AZURE_OPENAI_API_KEY)`
      read from env. Do NOT pass temperature=0. Keep the 4 variable names (aliases of one shared client is fine).
- [ ] Replace the separate Groq client in chapter_findings.py the same way.
- [ ] Remove the unused ChatGroq import in crag.py only if nothing in that file uses it. Do not change anything else there.
Acceptance (needs `--live`): run each of the 4 chains once on a FAKE clinical note; each returns and parses into its
Pydantic model. Report any parse failure in docs/QUESTIONS.md. Do NOT edit prompts to fix them.

## STEP 3 — fix the architecture (move files, no logic changes)
- [ ] First copy the whole project folder to `../backup-before-restructure/` (do not overwrite if it exists).
- [ ] Create the tree in docs/FILE_MAP.md ("Target tree") and move/rename/split files exactly as the FILE_MAP table says.
- [ ] Create `app/config.py` per FILE_MAP (env names, `COLLECTION_NAME` default `ClinicalRAG`, certifi SSL setup).
- [ ] Rewrite imports to absolute `from app.<pkg>.<module> import ...`. Update lazy imports inside Celery tasks and
      the `frontend/` path in the API. Task name strings stay identical.
- [ ] Delete only what FILE_MAP marks dead: `3_new_indexing_1.py`, `rag_llm.orchestrate` + its `from main import ...`,
      unused `RedisSaver` import (grep first; if used, STOP), unused `ChatGoogleGenerativeAI` import in prompts,
      stale "Redis checkpointer" comments.
- [ ] `abstruct_retriving.py` runs queries at import: wrap in `main()` + `if __name__ == "__main__":` (structure only).
Acceptance: `python -m compileall app` clean; no file left with a name containing `_2`, `_1` or a typo; every old name
in FILE_MAP has a new home; list any FILE_MAP file that was missing from the folder.

## STEP 4 — add `if __name__ == "__main__":` to every file
- [ ] Every module under `app/` and every script in `scripts/` ends with a main block.
- [ ] `python -m <module>` = OFFLINE self-test (no network, no DB writes, no files outside a temp dir).
      Prints one final line `SMOKE <module> PASS` or `SMOKE <module> FAIL: <reason>`; exit code 0/1.
- [ ] Modules that do work at import (graph, crag, database/supabase_db, api/server, celery_app, clients) must NOT
      be imported by their offline test: check with `ast.parse` that the expected top-level names exist instead.
- [ ] Optional `--live` flag only where it makes sense (search, list_chapters, clients, build_index).
- [ ] Add `scripts/smoke_all.py` that runs every module's offline test in a subprocess and prints a PASS/FAIL table.
Acceptance: `python scripts/smoke_all.py` shows all PASS and exits 0.

---

## OUT-OF-BAND — Replace HuggingFace vectorizer with Azure OpenAI embeddings
- [x] Backup copied to `../backup-before-azure-embeddings/`
- [x] `3_new_indexing.py`: removed HF header; added Azure env vars; collection created with `Configure.Vectors.self_provided()`; batch loop now calls `OpenAIEmbeddings.embed_documents()` and `batch.add_object(..., vector=vec)`.
- [x] `filter_by_rag_2.py`: removed HF header; added Azure env vars; `hybrid_retrieve_with_scores()` accepts `query_vector`; `main()` calls `embedder.embed_query()` and passes vector to hybrid.
- [x] `requirements.txt` updated with pinned versions for newly installed packages.
- [x] `docs/ENV.md` updated: `AZURE_EMBEDDING_DEPLOYMENT` added; `HF_API_KEY` marked removed.
- [ ] **BLOCKED** — live test failed: Azure embedding API returned 401 (auth). See Q3 in QUESTIONS.md.
      ClinicalRAG collection was recreated with self-provided vectors config (0 objects). Once Q3 is resolved, re-run `python 3_new_indexing.py` (no code changes needed).