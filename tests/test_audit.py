import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eval_lab.audit import audit, verify_run
from eval_lab.runner import load_suite, suite_fingerprint
from scripts.finalize_preflight import STRICT, finalize

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.images, cls.fingerprint = load_suite(ROOT / 'cases/suite.json', ROOT)
        cls.registry = {(m['model_id'], m['revision']): m for m in read('models/registry.json').values()}

    def setUp(self):
        self.run_record = read('runs/qwen-05b.json')

    def verify(self):
        return verify_run(self.run_record, self.cases, self.fingerprint, self.registry)

    def test_archived_counts_and_repeat(self):
        counts = self.verify()
        self.assertEqual(counts, {('text', 'pass'): 4, ('text', 'fail'): 14, ('image', 'skip'): 4})
        self.run_record = read('checks/qwen-repeat.json')
        self.assertEqual(self.verify(), counts)

    def test_reject_swapped_fixture(self):
        row = next(r for r in self.run_record['results'] if r['image'])
        row['image'] = 'cases/images/different.png'
        with self.assertRaisesRegex(ValueError, 'image mismatch'):
            self.verify()

    def test_reject_incorrect_grade_and_fake_skip(self):
        row = self.run_record['results'][0]
        row['status'] = 'pass'
        with self.assertRaisesRegex(ValueError, 'grade mismatch'):
            self.verify()
        row['status'] = 'skip'
        with self.assertRaisesRegex(ValueError, 'eligible case'):
            self.verify()

    def test_reject_excluded_case_with_response(self):
        row = next(r for r in self.run_record['results'] if r['status'] == 'skip')
        row['response'] = 'not actually skipped'
        with self.assertRaisesRegex(ValueError, 'excluded case'):
            self.verify()

    def test_empty_run_bundle_is_not_a_passing_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, 'No run records'):
                audit(Path(temp), ROOT)

    def test_cli_rejects_tampered_run_in_optimized_mode(self):
        self.run_record['metadata']['suite_sha256'] = 'fake'
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / 'bad.json').write_text(json.dumps(self.run_record), encoding='utf-8')
            run = subprocess.run(
                [sys.executable, '-O', '-m', 'eval_lab.audit', '--runs', temp],
                cwd=ROOT, capture_output=True, text=True, env={**os.environ, 'PYTHONUTF8': '1'},
            )
            self.assertEqual(run.returncode, 2)
            self.assertIn('fingerprint mismatch', run.stderr)

    def test_regrade_preserves_capture(self):
        original = copy.deepcopy(self.cases)
        for case in original:
            if case['id'] in STRICT:
                case['grader']['kind'] = 'exact'
        self.run_record['metadata']['suite_sha256'] = suite_fingerprint(original, self.images)
        for row, case in zip(self.run_record['results'], original, strict=True):
            row['grader'] = case['grader']
        unmodified = copy.deepcopy(self.run_record)
        finalized = finalize(ROOT, self.run_record)
        verify_run(finalized, self.cases, self.fingerprint, self.registry)
        self.assertEqual(self.run_record, unmodified)
        self.assertEqual(finalized['metadata']['captured_suite_sha256'],
                         unmodified['metadata']['suite_sha256'])
        preserved = ('messages', 'response', 'completion_tokens', 'latency_ms')
        for old, new in zip(unmodified['results'], finalized['results'], strict=True):
            self.assertEqual([old[key] for key in preserved], [new[key] for key in preserved])

    def test_regrade_rejects_final_suite(self):
        with self.assertRaisesRegex(ValueError, 'not the original preflight suite'):
            finalize(ROOT, self.run_record)


if __name__ == '__main__':
    unittest.main()
