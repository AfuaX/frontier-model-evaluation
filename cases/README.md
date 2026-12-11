# Test fixtures

[`suite.json`](suite.json) is the scored English suite: 18 text cases and four images. Prompts and geometric figures are original test inputs. Fixed assistant turns give every checkpoint the same context. Model completions live in [`runs/`](../runs/), not in these fixtures.

The suite has three main controls: questions with and without a supported answer under a fixed reference, a fixed calculation with different user claims, and a fixed spatial prompt with swapped images. See [methodology](../docs/methodology.md) for interpretation.

Regenerate the 384 × 288 images into a separate directory using the pinned Pillow version:

```sh
python cases/generate_images.py --out-dir /tmp/eval-fixtures
```

Run this from the repository root and choose a new output directory when repeating it. Image bytes are part of the suite fingerprint. A text-only model skips image cases.

[`localization-review.json`](localization-review.json) contains draft Asante Twi items and pending Ga items. It is not a runnable suite or a set of validated answer keys. See the [localization protocol](../docs/linguistic-review.md).
