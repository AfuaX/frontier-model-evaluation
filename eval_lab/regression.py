"""Paired comparison on identical run contracts; no cross-model ranking."""
from collections import Counter


def compare(base, candidate):
    bm, cm = base['metadata'], candidate['metadata']
    for key in ('model_id', 'backend', 'suite_sha256', 'settings', 'runtime'):
        if bm[key] != cm[key]:
            raise ValueError(f'Runs are not comparable: {key} changed')
    b = {r['case_id']: r for r in base['results']}
    c = {r['case_id']: r for r in candidate['results']}
    if len(b) != len(base['results']) or len(c) != len(candidate['results']) or b.keys() != c.keys():
        raise ValueError('Runs have duplicate or mismatched cases')
    states, changes = Counter(), []
    for case in sorted(b):
        old, new = b[case], c[case]
        a, z = old['status'], new['status']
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
