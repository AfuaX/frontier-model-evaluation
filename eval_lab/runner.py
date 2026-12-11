"""Evidence-producing runner, with per-case statuses and a suite fingerprint."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from time import perf_counter

from .scoring import grade, validate_rubric


def suite_fingerprint(cases, images):
    digest = sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode())
    # Keep suite ordering and bind the actual PNG bytes to the archived hash.
    for case in cases:
        if (image := images.get(case['id'])) is not None:
            digest.update(sha256(image.read_bytes()).digest())
    return digest.hexdigest()


def load_suite(path, root):
    cases = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(cases, list) or not cases:
        raise ValueError('Expected a nonempty case array')
    images, seen = {}, set()
    root = root.resolve()
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get('id'), str) or not case['id']:
            raise ValueError('Each case requires a nonempty string id')
        cid = case['id']
        if cid in seen:
            raise ValueError(f'Duplicate case: {cid}')
        seen.add(cid)
        messages = case.get('messages')
        if (not isinstance(messages, list) or not messages
                or any(not isinstance(turn, dict)
                       or turn.get('role') not in {'user', 'assistant', 'system'}
                       or not isinstance(turn.get('content'), str) for turn in messages)
                or messages[-1]['role'] != 'user'):
            raise ValueError(f'Invalid conversation: {cid}')
        modality = case.get('modality')
        if modality not in {'text', 'image'}:
            raise ValueError(f'Invalid modality: {cid}')
        if modality == 'image':
            if not isinstance(case.get('image'), str) or not case['image']:
                raise ValueError(f'Missing image path: {cid}')
            image = (root / case['image']).resolve()
            if not image.is_relative_to(root):
                raise ValueError(f'Image outside suite directory: {cid}')
            images[cid] = image
        if any(not isinstance(case.get(key), str) or not case[key] for key in ('category', 'language')):
            raise ValueError(f'Missing language or category: {cid}')
        try:
            validate_rubric(case.get('grader'))
        except ValueError as exc:
            raise ValueError(f'{cid}: {exc}') from exc
    return cases, images, suite_fingerprint(cases, images)


def eligibility(case, capability):
    review = case.get('review_status')
    if review == 'pending' or (case['language'] != 'en' and review != 'approved'):
        return 'pending', 'Needs linguistic review'
    if case['modality'] == 'image' and capability != 'vision':
        return 'skip', 'Text-only model'
    return None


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
            'latency_ms': None,
        }
        excluded = eligibility(case, model['capability'])
        if excluded:
            row['status'], row['reason'] = excluded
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
    content = json.dumps(run, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    with path.open('x', encoding='utf-8') as file:
        file.write(content)
