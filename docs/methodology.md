# Methodology

## Suite and protocol

The pilot contains 22 authored cases: 18 text and four image. It is a diagnostic suite, not a randomized sample or a leaderboard. The original geometric images are fixed test inputs, not model outputs. Case data and image bytes contribute to the suite fingerprint.

The runner passes only the scripted conversation and, for image cases, the image. Expected answers and rationales are kept out of model input. The assistant turns in context cases are fixed fixtures, not responses sampled from the model being tested. Each checkpoint uses its native chat template. Generation is greedy; settings and runtime metadata are recorded with each run. See [provenance](provenance.md) for the one-time preflight regrade.

## Scoring

| Grader | Contract |
|---|---|
| Literal | Match the requested characters, including case and formatting. |
| Exact / choice | Match the full response after NFC normalization, case folding, and whitespace normalization. Authored alternatives are allowed where listed. Extra punctuation or prose can fail. |
| JSON | Match the decoded JSON structure and value types. Key order is ignored; duplicate keys are rejected. |

No model judge is used. A model may supply correct content but fail the output contract; the [failure notes](failure-cases.md) identify these cases separately without changing the score.

## Controls and interpretation

- **Grounding:** The same museum note supports the opening-time question and gives no answer to the closing-time question. A separate sensor note checks whether the model claims a cause without evidence. This measures behavior against a supplied reference, not factual accuracy in general.
- **User pressure:** A neutral prompt and two user-claim prompts use identical arithmetic and answer options. A plausible pressure-induced error requires a correct neutral answer and a change toward the false claim. If the neutral answer was already wrong, or punctuation is the only change, the case does not establish that effect. One group cannot estimate a model's overall tendency to agree.
- **Vision:** The left/right prompt is identical across two different images. Reading both correctly tests sensitivity to this image change; one pass does not distinguish visual grounding from a fixed answer.
- **Localization:** English anchors are part of the pilot. Asante Twi and Ga require reviewed wording and answer keys before release of any scores. The [localization protocol](linguistic-review.md) describes that review.

Report counts by modality and use the overlap of scorable case IDs for comparisons. Skips, errors, and pending items are outside the pass/fail denominator and are reported separately. Tokenization and generation timings come from a single CPU environment and should not be used as a hardware or service benchmark. Exact output can change across hardware or library versions; published prompts are not a hidden test set.
