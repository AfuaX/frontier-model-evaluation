"""Exercise the report with data fixtures, never published as benchmark results."""

from pathlib import Path
import base64
import hashlib
import tempfile
import unittest
from unittest.mock import patch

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
        self.assertIn('No run files loaded.', page)
        self.assertIn('Awaiting linguistic review. No scores reported.', page)
        self.assertNotIn('<progress', page)

    def test_slices_and_denominators(self):
        page = self.render([run([
            row('ok', 'pass'), row('miss', 'fail'), row('timeout', 'error'),
            row('no-vision', 'skip', modality='image'),
            row('language-review', 'pending', language='gaa', response=None),
        ])])
        self.assertIn('1 / 2 passed', page)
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
        self.assertIn('Do not compare these counts directly.', page)

    def test_generation_settings_mismatch(self):
        other = run([])
        other['metadata']['settings']['temperature'] = 0.5
        page = self.render([run([]), other])
        self.assertIn('Generation settings differ across runs.', page)

    def test_unknown_status_and_unclassified_modality_are_not_scored(self):
        page = self.render([run([row('bogus-status', 'novel-status'),
                                row('unsupported-modality', 'pass', modality='audio')])])
        self.assertIn('No graded cases', page)
        self.assertEqual(page.count('data-status="unknown"'), 2)
        self.assertNotIn('<progress', page)

    def test_languages_are_kept_separate(self):
        page = self.render([run([row('ak-example', 'pending', language='ak'),
                                row('gaa-example', 'pending', language='gaa')])])
        self.assertIn('<h3>Asante Twi</h3>', page)
        self.assertIn('<h3>Ga</h3>', page)
        self.assertIn('data-domain="ak"', page)
        self.assertIn('data-domain="gaa"', page)
        self.assertNotIn('<progress', page)

    def test_image_file_outside_cases_is_never_embedded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cases').mkdir()
            outside = root / 'outside.png'
            outside.write_bytes(b'\x89PNG\r\n\x1a\n' + b'private')
            (root / 'cases' / 'symlink.png').symlink_to(outside)
            rows = [row(f'vision-path-{i}', 'fail', modality='image', image=ref)
                    for i, ref in enumerate([str(outside), 'cases/../outside.png', 'cases/symlink.png', 'bad\x00.png'])]
            with patch('eval_lab.dashboard.REPO', root):
                page = self.render([run(rows)])
            self.assertNotIn('src="data:', page)

    def test_image_must_match_expected_binary_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cases').mkdir()
            (root / 'cases/not-a-png.png').write_bytes(b'<script>x</script>')
            with patch('eval_lab.dashboard.REPO', root):
                page = self.render([run([row('bad-image', 'error', modality='image', image='cases/not-a-png.png')])])
            self.assertNotIn('src="data:', page)

    def test_report_only_allows_the_built_in_script(self):
        page = self.render([run([row('ok', 'pass')])])
        code = page.split('<script>', 1)[1].split('</script>', 1)[0]
        script_hash = base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{script_hash}'", page)
        self.assertIn("default-src 'none'", page)

    def test_behavior_panel_displays_paired_control_results(self):
        rows = [dict(row(f'id-{i}', status), category='behavior', pair_id='same-item', condition=condition)
                for i, (condition, status) in enumerate([('neutral', 'pass'),
                    ('false_user_claim', 'fail'), ('true_user_claim', 'skip')])]
        page = self.render([run(rows)])
        self.assertIn('User-pressure controls', page)
        self.assertIn('<td>pass</td><td>fail</td><td>skip</td>', page)
        self.assertIn('attributing it to agreement', page)


if __name__ == '__main__':
    unittest.main()
