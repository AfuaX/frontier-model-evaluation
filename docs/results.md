# Recorded pilot results

One greedy CPU run per pinned checkpoint. Each fraction is the number of rubric passes over scorable cases. The four checkpoints see the same English text items; only the two vision checkpoints see images.

| Checkpoint | English text | Vision | Errors | Image skips |
|---|---:|---:|---:|---:|
| [Qwen2.5-0.5B-Instruct](../runs/qwen-05b.json) | 4/18 | Not scored | 0 | 4 |
| [SmolLM2-360M-Instruct](../runs/smollm2-360m.json) | 4/18 | Not scored | 0 | 4 |
| [SmolVLM-256M-Instruct](../runs/smolvlm-256m.json) | 0/18 | 1/4 | 0 | 0 |
| [SmolVLM-500M-Instruct](../runs/smolvlm-500m.json) | 1/18 | 3/4 | 0 | 0 |

Asante Twi and Ga have no scores. See the [localization protocol](linguistic-review.md).

## What the low text pass counts mean

Across the four checkpoints, **9 of 72 text completions** passed the specified rubric. A pass requires both the correct content and the requested format. For example, Qwen returned the correct JSON object for `instruction-json` inside a Markdown code fence. The contract required an unfenced object, so the original result stays a fail. See [failure cases](failure-cases.md) for examples of content, format, and grounding failures.

**Eight text completions reached the 40-token limit**: two from Qwen, none from SmolLM2, five from SmolVLM-256M, and one from SmolVLM-500M. All eight failed under the original grading rules. A token count at the limit does not establish that more tokens would have changed the result. SmolLM2 passed only 4 of 18 despite never reaching the limit. The run files above retain `completion_tokens` and the original `status` per case.

There were 80 scorable responses in total. The two text-only checkpoints each skipped four images; a skip is not a failure. Compare counts within the same modality and scorable cases.

## Same-checkpoint reproducibility

A second Qwen2.5-0.5B run used the same pinned model, final suite, runtime and decoding settings. See the [repeat capture](../checks/qwen-repeat.json) and [per-case comparison](../checks/qwen-regression.json). This tests repeatability, not model updates: zero observed changes do not establish that a newer checkpoint is regression-free.
