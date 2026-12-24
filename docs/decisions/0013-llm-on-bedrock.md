# 0013: The LLM is Claude Sonnet 4.6 on Amazon Bedrock

- **Status:** accepted
- **Date:** 2026-12-24
- **Deciders:** Sabkat Desh

## Context
The Azure AI Foundry credits are used up and the Azure resource no longer resolves in DNS, so no LLM call works. The only LLM budget left is about $22 of AWS credit.

## Decision
All pipeline LLM calls go to `us.anthropic.claude-sonnet-4-6` (US cross-region inference profile, called from `us-east-1`) through `ChatBedrockConverse` in `app/llm/clients.py`.

- The old names (`GPT_OSS_120B`, `GPT_OSS_20B`, `LLAMA_3_70B`, `LLAMA_4_SCOUT`, `CRAG_LLM`) stay as aliases of that one client, so chains and nodes keep their shape.
- Credentials come from the AWS profile (`AWS_PROFILE`, `AWS_REGION`). No access keys in `.env` or code.
- Structured replies are parsed and repaired in `app/llm/structured.py`. Bedrock's native structured output is not used: on this model it allows 12 optional and 16 nullable fields, and our schemas have 24 to 184.
- `BEDROCK_MODEL_ID` can replace the model id without a code change.

## Alternatives considered
- `global.anthropic.claude-sonnet-4-6`: about 10% cheaper, but a request may be processed in any region. The owner chose `us.`.
- A newer Sonnet: cheaper per token, but not the model the owner chose. Revisit before the end of life of 4.6 (not before 2027-02-17).
- Native structured output: needs smaller clinical schemas and new prompts (M06 material).

## Consequences
- The whole project now spends from a small fixed budget, so live runs need a cost estimate first. Token counts are logged (`LLM_USAGE_LOG`).
- Model output differs from the old model, and no quality claim carries over. Quality is judged by evals (M05, M08).
- Bedrock is a new external service: synthetic cases only until de-identification and residency are handled (known-issue P10).
- Embeddings are not covered; M02 chooses them.
