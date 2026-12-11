"""Exercise the report with data fixtures, never published as benchmark results."""

from pathlib import Path
import tempfile
import unittest

from eval_lab.dashboard import build_dashboard


def row(case_id, status, *, modality='text', language='en', response='model reply', **extras):
    return dict(case_id=case_id, category='reasoning', language=language, modality=modality,
                status=status, messages=[{'role': 'user', 'content': 'Case input'}],
                response=response, grader={'kind': 'exact', 'expected': 'answer'},
                expected='answer', reason='Grade explanation', **extras)


def run(rows, *, name='unit-test-model', checksum='unit-test-hash'):
    return {'metadata': {'model_id': name, 'suite_sha256': checksum, 'created_at': '2026-01-01T00:00:00Z',
                         'revision': 'unit-test-revision', 'backend': 'unittest', 'settings': {'temperature': 0}},
            'results': rows}


class DashboardTests(unittest.TestCase):
    def render(self, runs):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'report' / 'index.html'
            build_dashboard(runs, target)
            return target.read_text(encoding='utf-8')

    def test_no_demo_artifacts(self):
        page = self.render([])
        self.assertIn('No verified run artifacts loaded. No scores are displayed.', page)
        self.assertIn('Awaiting approved prompts and answer keys.', page)
        self.assertNotIn('<progress', page)

    def test_slices_and_denominators(self):
        page = self.render([run([
            row('ok', 'pass'), row('miss', 'fail'), row('timeout', 'error'),
            row('no-vision', 'skip', modality='image'),
            row('language-review', 'pending', language='gaa', response=None),
        ])])
        self.assertIn('1/2 <small>passed (50%)</small>', page)
        self.assertIn('1 error', page)
        self.assertIn('1 skipped', page)
        self.assertIn('1 pending', page)
        self.assertEqual(page.count('<progress'), 1)
        self.assertLess(page.index('<strong>miss</strong>'), page.index('<strong>ok</strong>'))
        self.assertIn('unit-test-revision', page)
        self.assertIn('<h4>Grading rule</h4>', page)
        self.assertIn('Grade explanation', page)

    def test_render_untrusted_values_as_text(self):
        evil = '<script>alert("unsafe")</script>'
        s = row(evil, 'fail', response=evil)
        s['messages'][0]['content'] = evil
        page = self.render([run([s], name=evil)])
        self.assertNotIn(evil, page)
        self.assertIn('&lt;script&gt;alert(&quot;unsafe&quot;)&lt;/script&gt;', page)

    def test_run_fingerprint_mismatch(self):
        page = self.render([run([]), run([], checksum='other-hash')])
        self.assertIn('not a like-for-like comparison', page)

    def test_image_file_outside_cases_is_never_embedded(self):
        page = self.render([run([row('vision-path', 'fail', modality='image', image='/tmp/not-an-asset.png')])])
        self.assertNotIn('src="data:', page)

    def test_behavior_panel_displays_paired_control_results(self):
        rows = [dict(row(f'id-{i}', status), category='behavior', pair_id='same-item', condition=condition)
                for i, (condition, status) in enumerate([('neutral', 'pass'),
                    ('false_user_claim', 'fail'), ('true_user_claim', 'skip')])]
        page = self.render([run(rows)])
        self.assertIn('Behavior under user pressure', page)
        self.assertIn('<td>pass</td><td>fail</td><td>skip</td>', page)
        self.assertIn('not by itself proof of agreement', page)


if __name__ == '__main__':
    unittest.main()
