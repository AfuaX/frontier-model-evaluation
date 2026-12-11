"""Transparent output-contract graders. No model judge or fuzzy substring match."""
import json
import unicodedata


def _normalize(s):
    return ' '.join(unicodedata.normalize('NFC', s).casefold().split())


def _reject_duplicates(items):
    decoded = {}
    for key, value in items:
        if key in decoded:
            raise ValueError(f"duplicate JSON key: {key}")
        decoded[key] = value
    return decoded


def _reject_constant(value):
    raise ValueError(f'Invalid JSON constant: {value}')


def validate_rubric(grader):
    if not isinstance(grader, dict) or 'expected' not in grader:
        raise ValueError('A scoring contract requires an expected value')
    kind, expected = grader.get('kind'), grader['expected']
    if kind == 'json':
        json.dumps(expected, allow_nan=False)
        return
    if kind not in ('literal', 'exact', 'choice') or not isinstance(expected, str):
        raise ValueError('Invalid scoring contract')
    aliases = grader.get('aliases', [])
    if (not isinstance(aliases, list) or any(not isinstance(x, str) for x in aliases)
            or kind == 'literal' and aliases):
        raise ValueError('Invalid scoring aliases')


def grade(response, grader):
    kind, expected = grader['kind'], grader['expected']
    if kind == 'json':
        try:
            actual = json.loads(response, object_pairs_hook=_reject_duplicates,
                                parse_constant=_reject_constant)
        except ValueError:
            return False, "Output is not valid, unambiguous JSON"
        # bool/int and int/float should not be conflated.
        ok = json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
    elif kind in ('exact', 'choice'):
        raw = _normalize(response)
        candidates = {_normalize(x) for x in [expected, *grader.get('aliases', [])]}
        ok = raw in candidates
    elif kind == 'literal':
        ok = response == expected
    else:
        raise ValueError(f'Unknown grader: {kind}')
    return ok, 'Met output rubric' if ok else 'Did not meet output rubric'
