# Infrastructure: what exists, what is broken, what is needed

Checked on 2026-12-24 (`doctor.py`: Supabase and Cohere pass; Upstash, Bedrock and Azure embeddings fail). Older notes below are from 2026-12-22. Update this file whenever a service is added, removed or fixed.

**Claude never creates accounts or handles credentials.** The owner creates every account and puts the values in `.env`, or in GitHub secrets for `live` jobs only. Variable names are listed in [`env.md`](env.md).

## What exists

First real `scripts/doctor.py` run, 2026-12-22: **only Cohere passed**. DNS lookups through Cloudflare (1.1.1.1) and Google (8.8.8.8) agree with the local resolver, so the cause is not the local network.

| Service | Used for | Notes |
| --- | --- | --- |
| Supabase project `ClinicianDiagnosis` | auth, clinical tables, LangGraph checkpoints | working again (2026-12-24). Checkpoint tables are closed to the `anon` and `authenticated` roles (see `schema.sql`). Will also host the knowledge store (ADR 0009) |
| Upstash Redis | Celery broker/backend | **host no longer resolves (NXDOMAIN): the database appears deleted**. Needs a new database. The certificate is verified since M01 |
| Amazon Bedrock (`us-east-1`) | all LLM calls (ADR 0013) | not set up yet: `.env` needs `AWS_PROFILE` and `AWS_REGION`, the account needs model access |
| Cohere | rerank | **PASS** in `scripts/doctor.py`. Optional; may be replaced in M05 |
| `books/Nelson-essentials-of-pediatrics.pdf` | first pediatric source | 840 pages, good text layer, full outline; git-ignored |
| `books/Cecil …pdf` | adult medicine | not used for pediatrics |

## Broken or unverified

| Item | State | Action | Milestone |
| --- | --- | --- | --- |
| Weaviate Cloud | **dead**: Meta endpoint returns 301; the sandbox has probably expired | retire; move to pgvector | M02 |
| Azure embeddings | Q3: it was a 401 earlier. Now **both** embedding endpoints (`AZURE_FOUNDRY_ENDPOINT`, `AZURE_EMBEDDING_ENDPOINT`) fail DNS: the resource is gone, so the 401 is moot | owner creates a new Azure deployment (chat + embeddings), then re-run `scripts/doctor.py` | M02 |
| Bedrock | not configured | owner adds the profile and region, submits the Anthropic use-case form, checks the credit covers Claude | now |
| Upstash Redis | database gone | owner creates a new one and updates `UPSTASH_REDIS_URL` | before running Celery |
| GitHub push | 403: signed-in account has no access to the repo | owner fixes the account/permission | now |
| Git remote URL | contains a GitHub token in plaintext | owner revokes the token and uses Credential Manager | now |

## Needed (owner creates)

| Need | Why | Before |
| --- | --- | --- |
| Enable the `vector` extension on Supabase | knowledge store | M02 |
| A **separate Supabase dev project** | tests never touch prod data | M02 (ideally M00) |
| Langfuse Cloud project (free tier). Put `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` in `.env` | tracing and debugging (ADR 0012) | M00 |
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
