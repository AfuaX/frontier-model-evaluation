"""Produce a modality-separated summary from the captured evidence."""
from collections import Counter
import json
from pathlib import Path

from eval_lab.audit import audit

ROOT = Path.cwd()


def main():
    checked = audit(ROOT / 'runs', ROOT)
    if not checked:
        raise SystemExit('No recorded runs; no summary generated')
    lines = [
        '# Recorded pilot results',
        '',
        'One greedy CPU run per pinned checkpoint. Counts are rubric passes divided by scorable cases, not broad model-quality estimates.',
        '',
        '| Checkpoint | English text | Vision | Errors | Image skips |',
        '|---|---:|---:|---:|---:|',
    ]
    for file in sorted((ROOT / 'runs').glob('*.json')):
        run = json.loads(file.read_text())
        name = run['metadata']['model_id'].split('/')[-1]
        c = Counter((r['modality'], r['status']) for r in run['results'])
        def measure(mode):
            n = c[mode, 'pass'] + c[mode, 'fail']
            return f'{c[mode, "pass"]}/{n}' if n else 'Not scored'
        lines.append(f'| [{name}](../runs/{file.name}) | {measure("text")} | {measure("image")} | {c["text","error"]+c["image","error"]} | {c["image","skip"]} |')
    lines += ['', 'Asante Twi and Ga are held for human validation; they have no scores.',
              '', 'See [failure notes](failure-cases.md) for what individual answers actually show.', '']
    (ROOT / 'docs/results.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    main()
