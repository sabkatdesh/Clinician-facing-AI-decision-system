# 0008: Copyright rule for knowledge content

- **Status:** accepted
- **Date:** 2026-12-22
- **Deciders:** Sabkat Desh

## Context
Medical facts are not copyrightable. Their expression is: the wording, the arrangement of tables, and the figures. The textbooks (Nelson, Cecil, Davidson, …) are commercially copyrighted. The planned three-layer knowledge design (ADR 0003) keeps a section store of verbatim book text. Shipping that text in a commercial product is the main copyright risk. Even "open" guidelines may carry non-commercial licenses; many WHO publications are CC BY-NC-SA.

## Decision
- **The product shows only our own disease cards:**
  - written in our own words and structure;
  - built from several sources;
  - every fact cited by name (book, chapter, page).
- **Verbatim book text (the layer-3 section store) is internal only.** It is used to author and check cards. It is never shown to users or sent in production prompts.
- **The production fallback**, for questions a card doesn't cover, may use only licensed sources, or sources whose license allows commercial use.
- **LLM-drafted cards get an automated overlap check** against the source text (n-gram / near-duplicate). If the overlap is too high, the card is rewritten. Every card is reviewed by a pediatrician before use.
- **Tables are rebuilt** in our own format. **Figures are never copied.** Flowcharts become decision logic written in our own words.
- **Every source document is logged** with its license in a source registry. Non-commercial-licensed sources need permission before commercial use.
- **Book copies must be lawfully obtained.**
- **Before commercial launch:** legal review. If needed, license content from the publisher.

## Alternatives considered
- Ship retrieved book chunks: highest quality per token, but a direct copyright violation in a commercial product.
- License all content up front: removes the risk, but costs money before product–market fit. Kept as an option for later.

## Consequences
- We need a source registry (title, edition, license, commercial-use allowed?).
- We need an overlap-check step in the card pipeline.
- Research and paper use carries lower risk, but follows the same rules.
