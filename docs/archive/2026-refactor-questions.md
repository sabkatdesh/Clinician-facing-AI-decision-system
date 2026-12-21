# QUESTIONS (agent writes here when blocked; human answers inline)

## Q4 — Chain 4 parse failure after Azure LLM swap (systemic_exam_cot_recommendation)
**Raised by:** LLM-swap acceptance run (--live)
**Chain:** `systemic_exam_cot_recommendation` → `SystemicExaminationCoT`
**Error (verbatim excerpt):**
```
Failed to parse SystemicExaminationCoT from completion ...
Got: 2 validation errors for SystemicExaminationCoT
step_5_differential_narrowing.conclusion.str
  Input should be a valid string [type=string_type, input_value=['Most likely: ...'], input_type=list]
step_5_differential_narrowing.conclusion.dict[any,any]
  Input should be a valid dictionary [type=dict_type, input_value=['Most likely: ...'], input_type=list]
```
**What happened:** The Azure model returned a JSON list for `step_5_differential_narrowing.conclusion`
but the Pydantic model expects a string (or dict). Chains 1, 2, 3 and CRAG_LLM trivial call all PASS.
**What was NOT done:** Prompts, parsers, and Pydantic models were not edited (per task rules).
**Question for owner:** Should the `conclusion` field type in the `SystemicExaminationCoT` step model
be widened to `Union[str, List[str], dict]`, or should a prompt change be made to force a string?
This is a Phase 6 behaviour-fix concern, not a refactor concern.

---

## Q1 — `chapter_findings.py` missing from project directory
**Raised by:** STEP 1
**Files that import it:** `rag_llm.py` (line 2: `from chapter_findings import ...`) and `main_2.py`
**Impact:** Both files will fail at runtime with `ModuleNotFoundError`. The file is not in the project directory
and does not appear under any subdirectory (confirmed by glob `**/*.py`).
STEP 2 also references it: "Replace the separate Groq client in chapter_findings.py the same way."
**Question for owner:** Where is `chapter_findings.py`? Should it be restored from `../clinical-ai-baseline/`,
or is it intentionally absent (and those import lines removed)?

---

## Q3 — Azure embedding API returns 401 (auth error)
**Raised by:** Azure-embeddings task — first live run of `3_new_indexing.py`
**Error:** `openai.AuthenticationError: Error code: 401 - {'error': {'code': 'Unauthorized',`
`'message': 'Access denied due to invalid subscription key or wrong API endpoint.'}}`
**What happened:** The script passed `require_env()` (all three vars present), connected to Weaviate,
deleted and recreated the collection, loaded the PDF, chunked it (14 428 docs), then failed on the
first `embedder.embed_documents()` call with a 401.
**Possible causes (in order of likelihood):**
1. `AZURE_EMBEDDING_DEPLOYMENT` may be set to an LLM deployment name rather than a dedicated text-embedding
   deployment. Azure AI Foundry serves embeddings from a separate deployment (e.g. `text-embedding-3-large`).
2. `AZURE_FOUNDRY_ENDPOINT` may point to a chat-specific URL that does not expose the embeddings path.
   The endpoint passed as `base_url` to `OpenAIEmbeddings` must resolve to `<base>/embeddings` for the
   embeddings to work.
3. The Azure subscription or deployment may not yet be provisioned / the key may lack the embeddings scope.
**State left:** Collection `ClinicalRAG` was recreated with `Configure.Vectors.self_provided()` and has
0 objects. The code changes in `3_new_indexing.py` and `filter_by_rag_2.py` are complete. Once auth is
fixed (correct deployment name and endpoint), re-running the script will index from scratch.
**Question for owner:** Can you confirm:
  a) The exact deployment name for the embedding model in Azure AI Foundry?
  b) The endpoint URL format — should it be the same `AZURE_FOUNDRY_ENDPOINT` used for LLM calls,
     or is there a separate embeddings endpoint?
  c) Is a separate `AZURE_EMBEDDING_DEPLOYMENT` value needed in `.env` and not yet added?

---

## Q2 — `cohere` dry-run did not complete
**Raised by:** STEP 1 acceptance check
**What happened:** `pip install -r requirements.txt --dry-run` stalled on `cohere` — pip backtracked through
dozens of cohere versions (5.16.1 → 5.13.x) without resolving. The run was aborted to avoid an indefinite wait.
The 9 *pinned* packages all passed the dry-run cleanly (already satisfied, no conflicts).
The remaining 10 unversioned packages (including `cohere`) could not be confirmed conflict-free.
**Likely cause:** `cohere` requires `requests>=2.32.5`; the environment has `requests==2.32.4`. Pip was hunting
for an older cohere that accepts 2.32.4 but kept hitting other transitive conflicts.
`cohere` is optional in the code (`filter_by_rag_2.py` wraps its import in `try/except ImportError`).
**Question for owner:** Should `cohere` be pinned to a specific version that is known to work with
`requests==2.32.4`, or should `requests` be upgraded (which may break other pinned packages)?
Alternatively, should `cohere` be moved to a separate `requirements-optional.txt` so the main
dry-run can pass without it?
