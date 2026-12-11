"""Print a language- and modality-separated table from audited runs."""

import json
from collections import Counter
from pathlib import Path

from eval_lab.audit import audit


def summary_table(directory):
    lines = [
        '| Checkpoint | Language | Modality | Pass / scored | Skipped | Pending | Errors |',
        '|---|---|---|---:|---:|---:|---:|',
    ]
    for file in sorted(directory.glob('*.json')):
        run = json.loads(file.read_text(encoding='utf-8'))
        name = run['metadata']['model_id']
        counts = Counter((row['language'], row['modality'], row['status']) for row in run['results'])
        for language, modality in sorted({(lang, mode) for lang, mode, _ in counts}):
            part = {status: n for (lang, mode, status), n in counts.items()
                    if (lang, mode) == (language, modality)}
            passed = part.get('pass', 0)
            scored = passed + part.get('fail', 0)
            score = f'{passed}/{scored}' if scored else 'Not scored'
            lines.append(f"| {name} | {language} | {modality} | {score} | "
                         f"{part.get('skip', 0)} | {part.get('pending', 0)} | {part.get('error', 0)} |")
    return '\n'.join(lines)


if __name__ == '__main__':
    root = Path.cwd()
    directory = root / 'runs'
    audit(directory, root)
    print(summary_table(directory))
