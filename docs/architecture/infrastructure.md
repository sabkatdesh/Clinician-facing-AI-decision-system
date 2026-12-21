# Infrastructure: what exists, what is broken, what is needed

Checked on 2026-12-22. Update this file whenever a service is added, removed or fixed.

**Claude never creates accounts or handles credentials.** The owner creates every account and puts the values in `.env`, or in GitHub secrets for `live` jobs only. Variable names are listed in [`env.md`](env.md).

## Exists and working (as far as known)

| Service | Used for | Notes |
| --- | --- | --- |
| Supabase (one project today) | auth, clinical tables, LangGraph checkpoints | will also host the knowledge store (ADR 0009) |
| Upstash Redis | Celery broker/backend | TLS certificate verification is off (E4) |
| Azure AI Foundry | all LLM calls (one client) | add `timeout`/`max_retries` in M01 |
| Cohere | rerank | optional; may be replaced in M05 |
| `books/Nelson-essentials-of-pediatrics.pdf` | first pediatric source | 840 pages, good text layer, full outline; git-ignored |
| `books/Cecil …pdf` | adult medicine | not used for pediatrics |

## Broken or unverified

| Item | State | Action | Milestone |
| --- | --- | --- | --- |
| Weaviate Cloud | **dead**: Meta endpoint returns 301; the sandbox has probably expired | retire; move to pgvector | M02 |
| Azure embeddings | Q3: 401 earlier, not re-verified | verify via `scripts/doctor.py` | M00 |
| GitHub push | 403: signed-in account has no access to the repo | owner fixes the account/permission | now |
| Git remote URL | contains a GitHub token in plaintext | owner revokes the token and uses Credential Manager | now |

## Needed (owner creates)

| Need | Why | Before |
| --- | --- | --- |
| Enable the `vector` extension on Supabase | knowledge store | M02 |
| A **separate Supabase dev project** | tests never touch prod data | M02 (ideally M00) |
| Langfuse Cloud project (free tier) | tracing and debugging | M00 |
| A working Azure **embedding** deployment | chunk and card embeddings | M02 |
| An Azure **vision-capable** model deployment | figure descriptions, lab-report photos | M03 (M07) |
| GitHub Actions enabled | CI for lint + offline tests (no secrets) | M00 |
| Optional: a Mistral OCR API key, and/or a GPU notebook (Colab/RunPod) | parser bake-off (PaddleOCR-VL needs a GPU; no local big models) | M03 |
| Lawfully obtained WHO Pocket Book of Hospital Care for Children + BD national IMCI guideline, with their licenses recorded | card sources (ADR 0008) | M04 |
| Pediatrician time: 10-disease list, must-have facts, 50 gold cases, card reviews | evaluation and sign-off | M04, M05, M08 |

## Not needed now

- **A local GPU or locally hosted large models.** Everything runs hosted.
- **A separate graph database.** Symptom↔disease links live in Postgres tables (ADR 0010).
- **A FHIR server (HAPI/Medplum).** It comes after M08.
