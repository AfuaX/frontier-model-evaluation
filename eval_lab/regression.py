"""Paired comparison on identical run contracts; no cross-model ranking."""
from collections import Counter


def compare(base, candidate):
    bm, cm = base['metadata'], candidate['metadata']
    for key in ('model_id', 'backend', 'capability', 'suite_sha256', 'settings', 'runtime'):
        if key not in bm or key not in cm:
            raise ValueError(f'Runs are not comparable: missing {key}')
        if bm[key] != cm[key]:
            raise ValueError(f'Runs are not comparable: {key} changed')
    b = {r['case_id']: r for r in base['results']}
    c = {r['case_id']: r for r in candidate['results']}
    if not b or len(b) != len(base['results']) or len(c) != len(candidate['results']) or b.keys() != c.keys():
        raise ValueError('Runs have duplicate or mismatched cases')
    states, changes = Counter(), []
    for case in sorted(b):
        old, new = b[case], c[case]
        for field in ('messages', 'grader', 'image', 'modality', 'language', 'category', 'pair_id', 'condition'):
            if old.get(field) != new.get(field):
                raise ValueError(f'Runs are not comparable: {case} {field} changed')
        a, z = old['status'], new['status']
        if a not in {'pass', 'fail', 'error', 'skip', 'pending'} or z not in {'pass', 'fail', 'error', 'skip', 'pending'}:
            raise ValueError(f'Invalid status: {case}')
        if a == 'pass' and z == 'fail':
            change = 'regression'
        elif a == 'fail' and z == 'pass':
            change = 'improvement'
        elif a != z:
            change = 'coverage_change'
        elif a in ('pass', 'fail') and old.get('response') != new.get('response'):
            change = 'response_drift'
        else:
            change = 'unchanged'
        states[change] += 1
        if change != 'unchanged':
            changes.append(dict(case_id=case, before=a, after=z, change=change))
    return {'counts': dict(states), 'changes': changes,
            'base_revision': bm['revision'], 'candidate_revision': cm['revision']}
