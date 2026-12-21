"""Development cases only. Run with python3 -m unittest discover -s tests -v."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / 'examples.json').read_text())


class CheckerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from checker import check_answer
        cls.check = staticmethod(check_answer)

    def test_complete_replies(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                rows = self.check(case['reference'], case['answer'])
                self.assertIsInstance(rows, list)
                self.assertEqual(len(rows), len(case['expected']))
                for row, expected in zip(rows, case['expected']):
                    self.assertEqual(row['claim'].strip(), expected['claim'])
                    self.assertEqual(row['verdict'], expected['verdict'])
                    self.assertEqual(row['evidence'], expected['evidence'])
                    self.assertIsInstance(row['reason'], str)
                    self.assertTrue(row['reason'].strip())

    def test_isolated_claims(self):
        for case in CASES:
            for expected in case['expected']:
                with self.subTest(case=case['id'], claim=expected['claim']):
                    result, = self.check(case['reference'], expected['claim'])
                    self.assertEqual(result['verdict'], expected['verdict'])
                    self.assertEqual(result['evidence'], expected['evidence'])

    def test_policy_change(self):
        case = next(c for c in CASES if c['id'] == 'mixed')
        policy = case['reference'].replace('5 business', '2 business')
        rows = self.check(policy, case['answer'])
        self.assertEqual([r['verdict'] for r in rows],
                         ['supported', 'supported', 'unsupported'])

    def test_bound_and_conflict(self):
        for policy, claim in [
            ('Refunds arrive within 5 days.', 'Refunds arrive within 2 days.'),
            ('Returns are free. Returns are not free.', 'Returns are free.'),
        ]:
            with self.subTest(policy=policy):
                row, = self.check(policy, claim)
                self.assertEqual(row['verdict'], 'unsupported')

    def test_conflicting_durations_in_either_order(self):
        statements = ["Refunds take 3 days.", "Refunds take 4 days."]
        for order in (statements, statements[::-1]):
            row, = self.check(" ".join(order), "Refunds take 2 days.")
            self.assertEqual(row["verdict"], "unsupported")

    def test_unrelated_evidence(self):
        row, = self.check("The delivery window is 2 days.", "Delivery tracking is free.")
        self.assertEqual(row["verdict"], "unsupported")
        self.assertIsNone(row["evidence"])

    def test_preserve_conditions_and_units(self):
        policy = "Products must be unused and sealed."
        row, = self.check(policy, policy.upper())
        self.assertEqual(row["evidence"], policy)
        self.assertEqual(row["verdict"], "supported")
        row, = self.check("Refunds take 2 weeks.", "Refunds take 3 days.")
        self.assertEqual(row["verdict"], "unsupported")

    def test_blank_input(self):
        for args in [(' ', 'Claim.'), ('Policy.', '\n')]:
            with self.assertRaises(ValueError):
                self.check(*args)


class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ROOT / 'cli.py').is_file():
            raise FileNotFoundError('cli.py has not been implemented')

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = Path(folder.name)
        self.files = ['--reference', 'policy.txt', '--answer', 'reply.txt']

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'cli.py'), *args],
                              cwd=self.cwd, capture_output=True, text=True, timeout=10)

    def test_modes(self):
        from checker import check_answer
        case = next(c for c in CASES if c['id'] == 'unsupported')
        (self.cwd / 'policy.txt').write_text(case['reference'])
        (self.cwd / 'reply.txt').write_text(case['answer'])
        for args, cases in [(['--demo'], CASES), (self.files, [dict(case, id='input')])]:
            with self.subTest(args=args):
                output = self.run_cli(*args, '--json')
                self.assertEqual(output.returncode, 0, output.stderr)
                expected = [dict(id=c['id'], results=check_answer(c['reference'], c['answer']))
                            for c in cases]
                self.assertEqual(json.loads(output.stdout), expected)
                plain = self.run_cli(*args)
                self.assertEqual(plain.returncode, 0, plain.stderr)
                for report in expected:
                    for row in report['results']:
                        self.assertIn(row['claim'], plain.stdout)
                        self.assertIn(row['verdict'], plain.stdout.lower())

    def test_errors(self):
        for args, code in [(['--demo', *self.files], 2), (self.files, 1)]:
            self.assert_error(args, code)
        (self.cwd / 'policy.txt').write_text('Policy.')
        for data in [b' ', b'\xff']:
            (self.cwd / 'reply.txt').write_bytes(data)
            self.assert_error(self.files, 1)

    def assert_error(self, args, code):
        result = self.run_cli(*args, '--json')
        self.assertEqual(result.returncode, code)
        self.assertTrue(result.stderr.strip())
        self.assertEqual(result.stdout, '')

    def test_help_and_incomplete_modes(self):
        help_text = self.run_cli('--help')
        self.assertEqual(help_text.returncode, 0)
        self.assertIn('python3 cli.py --demo', help_text.stdout)
        for args in ([], self.files[:2], self.files[2:], ['--demo', *self.files[:2]]):
            with self.subTest(args=args):
                self.assert_error(args, 2)

    def test_utf8_and_evidence(self):
        claim = 'Delivery costs ₹50.'
        (self.cwd / 'policy.txt').write_text(claim, encoding='utf-8-sig')
        (self.cwd / 'reply.txt').write_text(claim, encoding='utf-8')
        result = self.run_cli(*self.files)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('[SUPPORTED]', result.stdout)
        self.assertIn('Evidence: ' + claim, result.stdout)
        self.assertIn('Reason:', result.stdout)

    def test_demo_ignores_labels_and_rejects_partial_data(self):
        # Work on a temporary copy so the frozen fixture stays unchanged.
        import shutil
        for name in ('cli.py', 'checker.py'):
            shutil.copy(ROOT / name, self.cwd)
        fixture = self.cwd / 'examples.json'
        case = dict(id='sample', reference='Returns are free.', answer='Returns are free.')
        for cases, code in [([case], 0), ([case, {}], 1)]:
            fixture.write_text(json.dumps(cases))
            result = subprocess.run([sys.executable, 'cli.py', '--demo', '--json'],
                                    cwd=self.cwd, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
            if code:
                self.assertEqual(result.stdout, '')
                self.assertIn('case 2', result.stderr)
            else:
                self.assertEqual(json.loads(result.stdout)[0]['results'][0]['verdict'], 'supported')

    def test_batch_id_isolation(self):
        (self.cwd / 'policy.txt').write_text('@@ A\nReturns are free.\n@@ B\nReturns are not free.')
        (self.cwd / 'reply.txt').write_text('@@ B\nReturns are free.\n@@ A\nReturns are free.\n\nDelivery is free.')
        result = self.run_cli(*self.files, '--batch', '--json')
        self.assertEqual(result.returncode, 0, result.stderr)
        reports = json.loads(result.stdout)
        self.assertEqual([r['id'] for r in reports], ['B', 'A'])
        self.assertEqual([[row['verdict'] for row in r['results']] for r in reports],
                         [['contradicted'], ['supported', 'unsupported']])
        self.assert_error(self.files, 1)

    def test_batch_shared_policy(self):
        (self.cwd / 'policy.txt').write_text('Returns are free.')
        (self.cwd / 'reply.txt').write_text('@@ A\nReturns are free.\n@@ B\nReturns are not free.')
        result = self.run_cli(*self.files, '--batch')
        self.assertEqual(result.returncode, 0, result.stderr)
        for text in ('ClaimCheck | A', 'ClaimCheck | B', '[SUPPORTED]', '[CONTRADICTED]'):
            self.assertIn(text, result.stdout)

    def test_batch_errors(self):
        (self.cwd / 'policy.txt').write_text('@@ A\nPolicy.')
        for reply in ('Plain.', '@@ B\nReply.', '@@ A\n', '@@ A\nOne\n@@ A\nTwo',
                      'Extra\n@@ A\nReply.', '@@\nReply.', '@@ A\nOne\n@@ B\nTwo'):
            with self.subTest(reply=reply):
                (self.cwd / 'reply.txt').write_text(reply)
                self.assert_error([*self.files, '--batch'], 1)
        self.assert_error(['--demo', '--batch'], 2)
