"""Preserve measured responses while tightening three literal-output graders."""
import copy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from eval_lab.runner import load_suite
from eval_lab.scoring import grade

STRICT = {'instruction-copy', 'instruction-order', 'context-update'}


def finalize(root: Path, run: dict) -> dict:
    cases, images, digest = load_suite(root / 'cases/suite.json', root)
    original = copy.deepcopy(cases)
    for case in original:
        if case['id'] in STRICT:
            assert case['grader']['kind'] == 'literal'
            case['grader']['kind'] = 'exact'
    original_digest = sha256(json.dumps(original, sort_keys=True, ensure_ascii=False).encode())
    for case in original:
        if case['id'] in images:
            original_digest.update(sha256(images[case['id']].read_bytes()).digest())
    old_digest = original_digest.hexdigest()
    if run['metadata']['suite_sha256'] == digest:
        return run
    assert run['metadata']['suite_sha256'] == old_digest, 'Unrecognized input suite'
    assert [x['case_id'] for x in run['results']] == [x['id'] for x in cases]
    for case, before, row in zip(cases, original, run['results'], strict=True):
        assert row['messages'] == case['messages'] and row.get('image') == case.get('image')
        assert row['grader'] == before['grader']
        row['grader'] = case['grader']
        row['evidence'] = case.get('evidence')
        if row['status'] in ('pass', 'fail'):
            ok, reason = grade(row['response'], row['grader'])
            row.update(status='pass' if ok else 'fail', reason=reason)
    run['metadata'].update(
        suite_sha256=digest, captured_suite_sha256=old_digest,
        rescored_at=datetime.now(timezone.utc).isoformat(),
        rescore_note='Regraded stored raw outputs only. Three exact graders tightened to literal; inputs, image bytes, raw completions and capture metadata unchanged.',
    )
    return run


if __name__ == '__main__':
    for file in sorted(Path('runs').glob('*.json')):
        before = json.loads(file.read_text(encoding='utf-8'))
        after = finalize(Path.cwd(), before)
        temp = file.with_suffix('.tmp')
        temp.write_text(json.dumps(after, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temp.replace(file)
