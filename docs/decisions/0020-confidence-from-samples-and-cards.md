# 0020: Confidence from sample agreement and card claims; targeted questions when it is not high

- **Status:** proposed
- **Date:** 2026-12-29
- **Deciders:** Sabkat Desh (owner)
- **Updates:** [0007](0007-calibrated-confidence.md) (token probabilities are not used)

## Context
The old loop trusted the model's own score against 0.90. ADR 0007 asked for self-consistency, token probabilities and
card rules, tuned on a gold set. The differential model (gpt-oss-120b, ADR 0019) gives ids, not probabilities worth
reading, and there is no doctor-approved gold set yet.

## Decision
- Ask the differential several times. **Share** = how often the top disease came first; **margin** = its lead over the
  next; **criteria met** = its criteria and feature claims the findings support, minus those they contradict.
- Show a band, High, Moderate or Low. Never a percentage.
- High is impossible when the search was unsure, any sample says none fits, nothing supports the top disease, or the
  condition is not in the cards.
- Thresholds are in `app/pipeline/diagnosis/thresholds.yaml`, tuned on the tune split only, marked `provisional`.
- Not High: code asks up to 5 card claims of the top two diseases that no finding answers, for at most 2 rounds. Then
  the doctor decides, whatever the band. "Cannot check" and "awaiting" are never asked again and never count as absent.

## Alternatives considered
- Token probabilities: not comparable across a reasoning model's ids, and one more thing to calibrate.
- The model writing the questions: it could ask about something no source supports.

## Consequences
- Several model calls per round, so latency and cost rise with the sample count.
- The bands mean only what the eval shows. Changing the model or sample count needs new thresholds.
- Vignettes hold no answers to the questions, so the eval measures the first round only.
