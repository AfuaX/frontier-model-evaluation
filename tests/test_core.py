import copy
import json
import tempfile
import unittest
from pathlib import Path

from eval_lab.regression import compare
from eval_lab.runner import load_suite, run_suite, save_run
from eval_lab.scoring import grade

ROOT = Path(__file__).resolve().parents[1]


class Scoring(unittest.TestCase):
    def test_choice_not_substring(self):
        rule = {"kind": "choice", "expected": "B"}
        self.assertTrue(grade(" b\n", rule)[0])
        self.assertFalse(grade("I choose B", rule)[0])

    def test_literal_and_unicode(self):
        self.assertFalse(grade("AB", {"kind": "literal", "expected": "aB"})[0])
        self.assertTrue(grade(" E\u0301 ", {"kind": "exact", "expected": "é"})[0])
        self.assertFalse(grade("e", {"kind": "exact", "expected": "é"})[0])

    def test_json_rejects_nonstandard_nonfinite_constants(self):
        self.assertFalse(grade('[NaN, Infinity]', {'kind': 'json', 'expected': [None, None]})[0])

    def test_structured_contract(self):
        rule = {"kind": "json", "expected": {"valid": True, "count": 1}}
        self.assertTrue(grade('{"count":1,"valid":true}', rule)[0])
        self.assertFalse(grade('{"count":1.0,"valid":1}', rule)[0])
        self.assertFalse(grade('{"count":1,"valid":true,"count":1}', rule)[0])


class Runner(unittest.TestCase):
    def test_suite_paths_and_fingerprint(self):
        cases, images, digest = load_suite(ROOT / 'cases/suite.json', ROOT)
        self.assertEqual(sum(case['language'] == 'en' for case in cases), 22)
        self.assertEqual(len(images), 4)
        self.assertEqual(digest, json.loads((ROOT / 'runs/qwen-05b.json').read_text())['metadata']['suite_sha256'])

    def test_reject_outside_image(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'suite.json'
            p.write_text(json.dumps([dict(id='escape', modality='image', image='../x',
                                          messages=[{'role':'user','content':'test'}])]))
            with self.assertRaisesRegex(ValueError, 'outside'):
                load_suite(p, Path(temp))

    def test_skip_pending_error_separation(self):
        class TestOnlyBackend:
            runtime = {'test_only': True}

            def answer(self, messages, image, n):
                if messages[0]['content'] == 'fail_call':
                    raise RuntimeError("test sentinel")
                return 'YES', 1

        model = dict(model_id='test only', revision='123', capability='text', source='')
        def case(cid, text, language='en', modality='text'):
            return dict(id=cid, category='reasoning', language=language, modality=modality,
                        messages=[{'role':'user','content':text}],
                        grader={'kind':'exact','expected':'YES'})
        cases = [case('pass', 'x'), case('blocked', 'x', 'gaa'), case('skip', 'x', modality='image'),
                 case('error','fail_call')]
        result = run_suite(cases, {}, 'hash', model, TestOnlyBackend(), 10, 1, lambda _: None)
        self.assertEqual([r['status'] for r in result['results']], ['pass','pending','skip','error'])
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'test.json'
            save_run(p, result)
            with self.assertRaises(FileExistsError):
                save_run(p, result)


class Regression(unittest.TestCase):
    def setUp(self):
        self.base = {'metadata': {'model_id':'test only','backend':'test','revision':'a','capability':'text',
                    'suite_sha256':'h','settings':{},'runtime':{}},
                    'results':[{'case_id':'001','status':'pass','response':'B'},
                               {'case_id':'002','status':'pass','response':'B'}]}

    def test_reports_changes(self):
        candidate = copy.deepcopy(self.base)
        candidate['metadata']['revision'] = 'b'
        candidate['results'][0].update(status='fail', response='A')
        candidate['results'][1].update(status='error', response=None)
        self.assertEqual(compare(self.base, candidate)['counts'],
                         {'regression':1,'coverage_change':1})

    def test_response_drift_without_score_change(self):
        candidate = copy.deepcopy(self.base)
        candidate['results'][0]['response'] = 'b'
        report = compare(self.base, candidate)
        self.assertEqual(report['counts'], {'response_drift': 1, 'unchanged': 1})
        self.assertEqual(report['changes'][0]['case_id'], '001')

    def test_input_difference_cannot_masquerade_as_model_drift(self):
        candidate = copy.deepcopy(self.base)
        candidate['results'][0]['image'] = 'changed.png'
        with self.assertRaisesRegex(ValueError, 'image changed'):
            compare(self.base, candidate)

    def test_suite_mismatch_is_not_regression(self):
        candidate = copy.deepcopy(self.base)
        candidate['metadata']['suite_sha256'] = 'other'
        with self.assertRaisesRegex(ValueError, 'suite_sha256'):
            compare(self.base, candidate)


if __name__ == '__main__':
    unittest.main()
