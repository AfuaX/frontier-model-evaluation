# Frontier Model Evaluation Lab

A Python harness for testing model behavior and inspecting the responses behind each score. The pilot applies 22 diagnostic cases to four small, pinned checkpoints. It asks whether models follow output contracts, ground answers in supplied evidence, and change their answers when the user’s claim or the image changes.

| Task | What the suite checks |
|---|---|
| Reasoning and technical problem-solving | Rate arithmetic, queue state, throughput, and a Python trace |
| Instruction following | Exact copying, output order, and a typed JSON contract |
| Context retention | Updated values and separate variables in fixed multi-turn conversations |
| Grounding | Supported and unsupported questions against the same reference |
| Model behavior | The same calculation with neutral, correct-claim, and false-claim prompts |
| Vision | Shape counts, bar height, and an image-swap control |
| Multilingual | English anchors. Asante Twi and Ga are not scored |

## Inspect the recorded runs

Use Python 3.12 from the repository root. These commands do not download model weights or require inference packages.

```sh
python -m unittest discover -s tests -v
python -m eval_lab.audit
python -m eval_lab dashboard --runs runs --out dashboard.html
```

Open [dashboard.html](dashboard.html) locally to filter by run, task set, and outcome. Raw prompts, completions, and grading rubrics are also in [runs/](runs/). The models passed 9 of 72 text trials under the specified rubrics. The [results](docs/results.md) and [failure cases](docs/failure-cases.md) distinguish wrong answers, format violations, and hits on the generation limit. See the [methodology](docs/methodology.md) for interpretation limits.

## Run the checkpoints

The following Linux CPU setup downloads weights from Hugging Face. Allow several GB of free disk space. For other platforms, use the [PyTorch installation instructions](https://pytorch.org/get-started/locally/) for the CPU build.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.8.0'
python -m pip install -r requirements.txt
export HF_HOME="$PWD/.cache/huggingface"
for model in qwen-05b smollm2-360m smolvlm-256m smolvlm-500m; do
  python -m eval_lab run --model "$model" --out "local-runs/$model.json"
done
python -m eval_lab dashboard --runs local-runs --out local-dashboard.html
```

Use new output paths for repeat runs. The [model registry](models/registry.json) pins the checkpoint commits, and the [environment lock](requirements-linux-cpu.lock) records the Linux CPU dependencies used for the pilot. Weights are downloaded, not included. No inference API key is needed.

## Compare runs for regressions

Compare the same model ID, suite, decoding settings, and recorded runtime metadata. For a checkpoint-change test, change the revision in a copy of the registry and pass that file to `run --registry`. The checked-in comparison uses the same revision to check repeatability.

```sh
python -m eval_lab regression runs/qwen-05b.json checks/qwen-repeat.json
```

The report distinguishes pass-to-fail changes, coverage changes, improvements, and raw response drift. A regression or coverage change causes a nonzero exit; incompatible runs are rejected rather than compared.

## Localization and attribution

The pilot is English-only. The [localization protocol](docs/linguistic-review.md) records draft Asante Twi items and Ga items awaiting wording. Neither language was run or scored.

**Maintainer:** Nancy Forson ([@AfuaX](https://github.com/AfuaX)). This project used AI assistance for implementation and drafting. Reported results come from recorded runs of the public checkpoints. See [provenance](docs/provenance.md) for sources and capture details.
