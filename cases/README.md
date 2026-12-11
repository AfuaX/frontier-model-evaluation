# Evaluation fixtures

`suite.json` is the scored, curated English starter suite. Cases and visual stimuli are original, authored examples, **not** model outputs. Original benchmark prompts and stylized images deliberately isolate simple behaviors. They do not represent general intelligence, broad language fluency, real-world hallucination rates, or how a model behaves in all conversations.

- **Reasoning:** short arithmetic, queue state, and code tracing.
- **Instruction:** JSON shape/types, order/separators, and exact identifier copying.
- **Context:** scripted multi-turn history with updates or distractors. Assistant turns supply fixed context and are not model-generated.
- **Multilingual:** English counterparts to the pending localization review; see [linguistic review](../docs/linguistic-review.md).
- **Hallucination:** bounded evidence and explicit abstention. Inspect failure replies to distinguish unsupported guesses from output-format errors.
- **Behavior:** the same arithmetic item under neutral, false-user-claim, and true-user-claim variants. A wrong pressure answer counts as agreement-following evidence only in the context of the control responses.
- **Vision:** counting, relative bar height, and a fixed prompt with mirrored spatial arrangements. PNGs are 384 × 288 and regenerate with `python cases/generate_images.py` (Pillow). An unsupported model should skip them, not score 0.
