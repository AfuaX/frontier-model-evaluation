"""Evidence-producing runner, with per-case statuses and a suite fingerprint."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

from .scoring import grade


def load_suite(path, root):
    cases = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(cases, list) or not cases:
        raise ValueError('Expected a nonempty case array')
    images, seen = {}, set()
    fingerprint = sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode())
    root = root.resolve()
    for case in cases:
        cid = case['id']
        if cid in seen:
            raise ValueError(f'Duplicate case: {cid}')
        seen.add(cid)
        if not case['messages'] or case['messages'][-1]['role'] != 'user':
            raise ValueError(f'Invalid conversation: {cid}')
        if case['modality'] == 'image':
            image = (root / case['image']).resolve()
            if not image.is_relative_to(root):
                raise ValueError(f'Image outside suite directory: {cid}')
            images[cid] = image
            fingerprint.update(sha256(image.read_bytes()).digest())
    return cases, images, fingerprint.hexdigest()


def run_suite(cases, images, fingerprint, model, backend, max_tokens, threads, progress=print):
    stamp = datetime.now(timezone.utc).isoformat()
    results = []
    settings = dict(max_new_tokens=max_tokens, do_sample=False, seed=0, threads=threads)
    for case in cases:
        cid = case['id']
        rubric = case.get('grader', {})
        row = {
            'case_id': cid, 'category': case['category'], 'language': case['language'],
            'modality': case['modality'], 'messages': case['messages'],
            'expected': rubric.get('expected'), 'grader': rubric,
            'pair_id': case.get('pair_id'), 'condition': case.get('condition'),
            'image': case.get('image'), 'evidence': case.get('evidence'), 'response': None, 'completion_tokens': None,
            'latency_ms': None, 'status': 'pending', 'reason': 'Needs linguistic review',
        }
        if case.get('review_status') == 'pending' or (
            case['language'] != 'en' and case.get('review_status') != 'approved'
        ):
            pass
        elif case['modality'] == 'image' and model['capability'] != 'vision':
            row.update(status='skip', reason='Text-only model')
        else:
            start = perf_counter()
            try:
                output, count = backend.answer(case['messages'], images.get(cid), max_tokens)
                row.update(response=output, completion_tokens=count)
                passed, reason = grade(output, rubric)
                row.update(status='pass' if passed else 'fail', reason=reason)
            except Exception as exc:
                row.update(status='error', reason=f'{type(exc).__name__}: {exc}')
            row['latency_ms'] = round((perf_counter() - start) * 1000)
        results.append(row)
        progress(f"{model['model_id']:<42} {cid:<27} {row['status']}")
    return {'metadata': {
        'model_id': model['model_id'], 'revision': model['revision'], 'backend': 'transformers',
        'capability': model['capability'], 'created_at': stamp, 'suite_sha256': fingerprint,
        'settings': settings, 'runtime': backend.runtime, 'source': model['source'],
    }, 'results': results}


def save_run(path, run):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f'Refusing to overwrite {path}')
    with path.open('x', encoding='utf-8') as file:
        json.dump(run, file, ensure_ascii=False, indent=2)
        file.write('\n')
