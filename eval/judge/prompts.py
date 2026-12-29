"""The judge's own prompts (no ragas). Bump PROMPT_VERSION on any change: results are not comparable across it."""

PROMPT_VERSION = "judge-1"

GENERATE = (
    "You help a pediatrician in Bangladesh. Answer the question using only the CONTEXT. "
    "Write short factual sentences, at most 8. If the context does not say, say so."
)

ANSWER = (
    "You check an answer against its CONTEXT. Split the ANSWER into its factual statements. A statement is "
    "supported only if the context says it, including every number, unit and condition. Also say whether the "
    'answer addresses the QUESTION. Reply with JSON only: {"statements": [{"text": "...", "supported": true}], '
    '"answers_question": true}'
)

CONTEXT = (
    "You check retrieved CONTEXT ITEMS for a QUESTION. For each item, in order, say whether it helps answer the "
    "question. For each reference FACT, in order, say whether the context items state it. Reply with JSON only: "
    '{"relevant_items": [true], "facts_in_context": [true]}'
)
