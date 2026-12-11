# Provenance

## Project and inputs

Nancy Forson ([@AfuaX](https://github.com/AfuaX)) maintains the project. AI assistance was used for implementation and drafting, including the initial diagnostic prompts. The [case file](../cases/suite.json) and [geometric images](../cases/images/) are project-authored test inputs. The [image generator](../cases/generate_images.py) uses Pillow and does not fetch external assets. The separate localization worksheet is not an inference input.

## Checkpoints and outputs

The [registry](../models/registry.json) records model cards and immutable checkpoint revisions. No weights are distributed here.

| Checkpoint | Model card | Capture |
|---|---|---|
| Qwen2.5-0.5B-Instruct | [Qwen](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) | [JSON](../runs/qwen-05b.json) |
| SmolLM2-360M-Instruct | [Hugging Face TB](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct) | [JSON](../runs/smollm2-360m.json) |
| SmolVLM-256M-Instruct | [Hugging Face TB](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct) | [JSON](../runs/smolvlm-256m.json) |
| SmolVLM-500M-Instruct | [Hugging Face TB](https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct) | [JSON](../runs/smolvlm-500m.json) |

The pilot was captured on December 11, 2026, using Transformers 4.57.3 and PyTorch 2.8.0 on x86-64 CPU. Records retain raw completions, settings, case status, and run metadata. The dashboard reads these records instead of inferring scores from examples.

During preflight, three output-format cases changed from normalized full-answer matching to literal matching. The [finalization script](../scripts/finalize_preflight.py) regraded the existing Qwen, SmolLM2, and SmolVLM-256M completions and recorded both suite fingerprints in those run files. Prompts, images, and raw completions were not replaced. SmolVLM-500M and the [Qwen repeat](../checks/qwen-repeat.json) were captured on the final suite. The regrade is a protocol change, not a model change.
