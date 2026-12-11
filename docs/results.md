# Recorded pilot results

One greedy CPU run per pinned checkpoint. Counts are rubric passes divided by scorable cases, not broad model-quality estimates.

| Checkpoint | English text | Vision | Errors | Image skips |
|---|---:|---:|---:|---:|
| [Qwen2.5-0.5B-Instruct](../runs/qwen-05b.json) | 4/18 | Not scored | 0 | 4 |
| [SmolLM2-360M-Instruct](../runs/smollm2-360m.json) | 4/18 | Not scored | 0 | 4 |
| [SmolVLM-256M-Instruct](../runs/smolvlm-256m.json) | 0/18 | 1/4 | 0 | 0 |
| [SmolVLM-500M-Instruct](../runs/smolvlm-500m.json) | 1/18 | 3/4 | 0 | 0 |

Asante Twi and Ga are held for human validation; they have no scores.

See [failure notes](failure-cases.md) for what individual answers actually show.

Across the four checkpoints there were 80 scorable responses on this suite, with eight image cases skipped by text-only models. The only modality overlap for all four checkpoints is text. Comparing 3/4 vision with 4/18 text would be comparing different tasks and denominators.

## Same-checkpoint reproducibility

A second Qwen2.5-0.5B run used the same pinned model, final suite, runtime and decoding settings. See the [repeat capture](../checks/qwen-repeat.json) and [per-case comparison](../checks/qwen-regression.json). This tests repeatability, not model updates: zero observed changes do not establish that a newer checkpoint is regression-free.
