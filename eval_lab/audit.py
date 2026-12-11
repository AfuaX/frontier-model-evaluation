"""Recompute checked-in outcome scores and check the run refers to this suite."""
from collections import Counter
from pathlib import Path
import json

from .runner import load_suite
from .scoring import grade


def audit(directory: Path, root: Path):
    cases, _, fingerprint = load_suite(root / 'cases/suite.json', root)
    registry = json.loads((root / 'models/registry.json').read_text())
    by_id = {case['id']: case for case in cases}
    checked = []
    for file in sorted(directory.glob('*.json')):
        run = json.loads(file.read_text(encoding='utf-8'))
        meta = run['metadata']
        assert meta['suite_sha256'] == fingerprint, f'{file}: fingerprint mismatch'
        assert (meta['model_id'], meta['revision']) in {
            (x['model_id'], x['revision']) for x in registry.values()
        }, f'{file}: model checkpoint not in registry'
        ids = [x['case_id'] for x in run['results']]
        assert sorted(ids) == sorted(by_id), f'{file}: result coverage mismatch'
        counts = Counter()
        for row in run['results']:
            case = by_id[row['case_id']]
            for field in ('messages', 'modality', 'language', 'category'):
                assert row[field] == case[field], f'{file}: {case["id"]} {field} mismatch'
            assert row['grader'] == case['grader'], f'{file}: {case["id"]} rubric mismatch'
            if row['status'] in ('pass', 'fail'):
                assert ('pass' if grade(row['response'], case['grader'])[0] else 'fail') == row['status'], (
                    f'{file}: {case["id"]} grade mismatch'
                )
            else:
                assert row['status'] in ('error', 'skip', 'pending'), f'{file}: invalid status'
            counts[(row['modality'], row['status'])] += 1
        summary = ', '.join(f'{modality} {status} {n}' for (modality, status), n in sorted(counts.items()))
        checked.append(f'{file.name}: {summary}')
    return checked


if __name__ == '__main__':
    for result in audit(Path('runs'), Path.cwd()):
        print(result)
