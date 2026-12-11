"""Verify archived run provenance and reapply graders to recorded answers."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .runner import eligibility, load_suite
from .scoring import grade


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_run(run, cases, fingerprint, registry):
    meta = run['metadata']
    _require(meta['suite_sha256'] == fingerprint, 'suite fingerprint mismatch')
    model = registry.get((meta['model_id'], meta['revision']))
    _require(model is not None, 'model checkpoint not in registry')
    for field in ('capability', 'source'):
        _require(meta[field] == model[field], f'model {field} mismatch')

    by_id = {case['id']: case for case in cases}
    ids = [row['case_id'] for row in run['results']]
    _require(len(ids) == len(by_id) and set(ids) == by_id.keys(), 'result coverage mismatch')
    for row in run['results']:
        cid = row['case_id']
        case = by_id[cid]
        for field in ('messages', 'modality', 'language', 'category', 'grader',
                      'image', 'pair_id', 'condition', 'evidence'):
            _require(field in row and row[field] == case.get(field), f'{cid}: {field} mismatch')
        _require(row['expected'] == case['grader']['expected'], f'{cid}: expected answer mismatch')

        status = row['status']
        excluded = eligibility(case, model['capability'])
        if excluded:
            _require(status == excluded[0], f'{cid}: eligibility mismatch')
            _require(all(row[key] is None for key in ('response', 'completion_tokens', 'latency_ms')),
                     f'{cid}: excluded case has inference data')
        else:
            _require(status in {'pass', 'fail', 'error'}, f'{cid}: invalid status for an eligible case')
            _require(type(row['latency_ms']) is int and row['latency_ms'] >= 0,
                     f'{cid}: invalid latency')
            if status != 'error':
                _require(isinstance(row['response'], str), f'{cid}: missing raw response')
                _require(type(row['completion_tokens']) is int
                         and 0 <= row['completion_tokens'] <= meta['settings']['max_new_tokens'],
                         f'{cid}: invalid completion token count')
                passed, _ = grade(row['response'], case['grader'])
                _require(status == ('pass' if passed else 'fail'), f'{cid}: grade mismatch')
    return Counter((row['modality'], row['status']) for row in run['results'])


def audit(directory: Path, root: Path):
    cases, _, fingerprint = load_suite(root / 'cases/suite.json', root)
    registry = {
        (model['model_id'], model['revision']): model
        for model in json.loads((root / 'models/registry.json').read_text(encoding='utf-8')).values()
    }
    files = sorted(directory.glob('*.json'))
    _require(files, f'No run records in {directory}')
    checked = []
    for file in files:
        try:
            run = json.loads(file.read_text(encoding='utf-8'))
            counts = verify_run(run, cases, fingerprint, registry)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'{file}: {exc}') from exc
        summary = ', '.join(f'{mode} {status} {n}' for (mode, status), n in sorted(counts.items()))
        checked.append(f'{file.name}: {summary}')
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=Path, default=Path('runs'))
    args = parser.parse_args()
    try:
        for summary in audit(args.runs, Path.cwd()):
            print(summary)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
