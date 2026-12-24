# 0012: Observability: Langfuse tracing, metadata-only by default

- **Status:** accepted
- **Date:** 2026-12-22
- **Deciders:** Sabkat Desh

## Context
Pipeline failures (S1–S5) are hard to diagnose without seeing which node failed, how long it took, and what it called. But a trace is a copy of the data, and this system handles pediatric patient data. `CLAUDE.md` forbids sending identifiable patient data to new external services (and P10 says patient data already reaches cloud LLMs without de-identification, so we must not add a second copy).

## Decision
- Use **Langfuse Cloud** through its LangChain/LangGraph callback. The callback travels in the `config` of every `app.stream(...)` call (`_traced_config` in `app/pipeline/graph.py`), so no node is edited.
- **Metadata-only by default.** Langfuse's `mask` hook replaces every input, output and metadata payload with `{"redacted": true, "type": ..., "chars": n}`. What reaches Langfuse: span names (node and chain names), timings, model name, token usage, level, and the exception *type*.
- **Content capture is opt-in:** it needs `LANGFUSE_CAPTURE_CONTENT=true` **and** `APP_ENV` in `dev`/`development`/`local` (default `production`). It is for synthetic cases only.
- **Secrets are always scrubbed**, in both modes (`app/observability/redact.py`).
- **Error text never leaves the process.** Langfuse does not mask `status_message`, and it is built from `str(error)`. Pydantic parse errors contain LLM output and interrupt exceptions contain the HITL payload. A `CallbackHandler` subclass overrides `_get_error_level_and_status_message` to send the type name only.
- **Identifiers:** the Langfuse session id is the LangGraph thread UUID. No doctor id, patient id, name or email is sent.
- **Fail open:** any tracing problem is logged and the pipeline runs untraced. A trace must never break a clinical workflow.
- `scripts/trace_check.py` audits a real trace for credentials and unmasked payloads, so this is checked, not assumed.

## Alternatives considered
- **Full content tracing:** the best debugging experience, but copies patient text to a new external service. Rejected.
- **Self-hosted Langfuse (Docker):** keeps data local, but needs Docker and operations work on a solo project. Revisit with the data-residency work (P10).
- **LangSmith:** already installed as a LangChain dependency, but not chosen; Langfuse has a free tier and can be self-hosted later.
- **Custom timing logs only:** no trace tree, and no LLM call detail.

## Consequences
- Debugging a failure shows *where* (node, latency, error type) but not *what* text. For content, reproduce locally with a synthetic case and `LANGFUSE_CAPTURE_CONTENT=true` in a dev environment.
- Relies on one private Langfuse method (`_get_error_level_and_status_message`) and on the `mask` hook. Both are pinned by tests (`tests/observability/`); re-run `scripts/trace_check.py` after upgrading `langfuse`.
- Langfuse sees only that cases ran, how long they took and which node failed. Treat that as operational metadata, and revisit it when the real-hospital pilot starts.
