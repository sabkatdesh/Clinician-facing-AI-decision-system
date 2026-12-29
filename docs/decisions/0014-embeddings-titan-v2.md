# 0014: Embeddings are Amazon Titan Text Embeddings V2, 1024 dimensions

- **Status:** accepted
- **Date:** 2026-12-25
- **Deciders:** Sabkat Desh

## Context
The Azure embedding resource is gone. The dimension is fixed in the table column (ADR 0009), so a model has to be chosen before the first ingestion.

## Decision
Use `amazon.titan-embed-text-v2:0` on Amazon Bedrock with 1024 dimensions and normalised vectors. The model name and dimension come from config, and every chunk stores the model that embedded it, so vectors from different models are never compared.

## Alternatives considered
- Cohere embed-v4.0, direct API: works today, about six times the price, and the trial key may not be used in production.
- Cohere embed-v4.0 on Bedrock: same price as direct, no gain over Titan here.

**Update 2026-12-29 (M05):** retrieval v2's card index was benchmarked against Cohere embed-v4 and stays on Titan
(ADR 0018). Section chunks were not benchmarked.

## Consequences
- 0.02 USD per 1M tokens (AWS launch post). The data stays in AWS.
- Titan is English-optimised; Bengali is only listed as supported. M05 did not switch (ADR 0018); benchmark again past 60 carded diseases.
- Switching to another 1024-dimension model needs a re-embed, not a schema change.
- One text per request, so bulk ingestion (M03) needs its own concurrency.
