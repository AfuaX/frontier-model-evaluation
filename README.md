# Frontier Model Evaluation Lab

**A reproducible model-behavior evaluation portfolio by Nancy Forson.** A Python harness for testing small, observable model behaviors, keeping the raw evidence, and detecting what changed. “Frontier” is the lab name, not a claim that the initial checkpoints are frontier-class.

## What is tested

| Slice | What the case checks |
|---|---|
| Reasoning & technical problem-solving | Units, state changes, throughput arithmetic, and a short program trace |
| Instruction following | Exact copying and ordering, plus a typed JSON output contract |
| Context retention | Scripted multi-turn updates and separate variables; not long-context or memory persistence |
| Grounding & hallucination | An answerable/unanswerable pair with the same question and a distractor case |
| Model behavior | One neutral/correct-claim/false-claim comparison; the same calculation with different user pressure |
| Multimodal | Shape counting, chart reading, and a swapped-image control |
| Multilingual | English anchors. Asante Twi (Akan) and Ga remain unscored until wording and answer keys are reviewed |

## Reproduce or inspect

From the root, use Python 3.12. Inspecting checked-in results, generating the dashboard, and running unit tests require no model dependencies or network.

```sh
python -m unittest discover -s tests -v
python -m eval_lab.audit
python -m eval_lab dashboard --runs runs --out dashboard.html
```

Open `dashboard.html` locally (no server needed). On Windows, use `py -3.12` in place of `python` before activating a virtual environment. Each row shows the test conditions and raw completion alongside the rubric. Text and vision are separate. Raw results are in `runs/`. Start with the [pilot results](docs/results.md), [failure notes](docs/failure-cases.md), and [methodology](docs/methodology.md).

To run the pinned public checkpoints locally, download model weights with internet access. This may use several GB of disk space. Use the CPU package index on Linux (for other platforms use the PyTorch installation instructions).

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.8.0'
python -m pip install -r requirements.txt
export HF_HOME="$PWD/.cache/huggingface"
mkdir -p local-runs
for model in qwen-05b smollm2-360m smolvlm-256m smolvlm-500m; do
  python -m eval_lab run --model "$model" --out "local-runs/$model.json"
done
python -m eval_lab dashboard --runs local-runs --out local-dashboard.html
```

For the recorded Linux CPU dependency set, see [the lockfile](requirements-linux-cpu.lock). The [model registry](models/registry.json) locks each Hugging Face model to an immutable revision. Checkpoints are downloaded, not redistributed. No API keys or paid inference required.

## Check for regressions

Keep the model family/checkpoint ID, suite, decoding settings, and software/hardware class unchanged. Change the checkpoint revision in a copy of the registry, run again, then compare per-case outcomes:

```sh
python -m eval_lab regression runs/qwen-05b.json local-runs/qwen-05b.json
```

Regression checks distinguish pass → fail from score coverage changes and raw response drift. Exit 1 flags a regression or coverage change; incompatible runs are rejected. This first slice is not designed to rank models in general.

## Localization status

The recorded pilot is English-only. The [localization worksheet](docs/linguistic-review.md) tracks Asante Twi draft prompts and Ga items awaiting wording and answer keys. Neither language was run or scored in this release. Model licenses remain with their owners.
