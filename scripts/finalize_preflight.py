"""Reproduce the archived regrade without overwriting a capture."""

import argparse
import copy
import json
from datetime import datetime, timezone
from pathlib import Path

from eval_lab.runner import load_suite, save_run, suite_fingerprint
from eval_lab.scoring import grade

STRICT = {'instruction-copy', 'instruction-order', 'context-update'}


def finalize(root: Path, run: dict) -> dict:
    cases, images, final_digest = load_suite(root / 'cases/suite.json', root)
    original = copy.deepcopy(cases)
    changed = set()
    for case in original:
        if case['id'] in STRICT:
            if case['grader']['kind'] != 'literal':
                raise ValueError(f"Unexpected final rubric: {case['id']}")
            case['grader']['kind'] = 'exact'
            changed.add(case['id'])
    if changed != STRICT:
        raise ValueError('Required historical cases are missing')
    original_digest = suite_fingerprint(original, images)
    if run['metadata']['suite_sha256'] != original_digest:
        raise ValueError('Input is not the original preflight suite')
    if [row['case_id'] for row in run['results']] != [case['id'] for case in cases]:
        raise ValueError('Preflight case order or coverage mismatch')

    updated = copy.deepcopy(run)
    for case, before, row in zip(cases, original, updated['results'], strict=True):
        if any(row.get(field) != case.get(field) for field in ('messages', 'image')):
            raise ValueError(f"Preflight stimulus mismatch: {case['id']}")
        if row['grader'] != before['grader']:
            raise ValueError(f"Preflight rubric mismatch: {case['id']}")
        row['grader'] = case['grader']
        row['evidence'] = case.get('evidence')
        if row['status'] in ('pass', 'fail'):
            ok, reason = grade(row['response'], row['grader'])
            row.update(status='pass' if ok else 'fail', reason=reason)

    updated['metadata'].update(
        suite_sha256=final_digest, captured_suite_sha256=original_digest,
        rescored_at=datetime.now(timezone.utc).isoformat(),
        rescore_note='Regraded stored raw outputs only. Three exact graders tightened to literal; inputs and raw completions unchanged.',
    )
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        run = json.loads(args.capture.read_text(encoding='utf-8'))
        save_run(args.output, finalize(Path.cwd(), run))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
