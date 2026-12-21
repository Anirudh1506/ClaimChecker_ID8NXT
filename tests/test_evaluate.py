import unittest

from evaluate import baseline, evaluate, ratio


class EvaluationTests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(baseline('A!  Free   returns! Free returns.', 'FREE returns.'),
                         ('supported', 'Free   returns!'))
        self.assertEqual(baseline('A\nB.', 'A'), ('unsupported', None))

    def test_zero_denominator(self):
        self.assertEqual(ratio(0, 0), 'N/A')
        self.assertEqual(ratio(1, 3), '1/3 (33.3%)')

    def test_false_approval_and_bad_split(self):
        cases = [dict(id='probe', reference='A.', answer='A. B.', expected=[
            dict(claim='A.', verdict='supported', evidence='A.'),
            dict(claim='B.', verdict='unsupported', evidence=None)])]

        def approve(policy, claim):
            return [dict(claim=claim, verdict='supported', evidence=policy, reason='probe')]

        report = evaluate(cases, approve)
        self.assertEqual(report['engine']['matrix'], [[1, 0, 0], [1, 0, 0], [0, 0, 0]])
        scores = report['engine']['scores']
        self.assertEqual(scores['False approvals'], '1/1 (100.0%)')
        self.assertEqual(scores['Support precision'], '1/2 (50.0%)')
        self.assertEqual(scores['Extraction'], '0/1 (0.0%)')
        self.assertEqual(scores['Full replies'], '0/1 (0.0%)')

    def test_invalid_prediction_stops_run(self):
        case = dict(id='probe', reference='A.', answer='A.', expected=[
            dict(claim='A.', verdict='supported', evidence='A.')])
        for rows in ([], [{}], [None], [{}, {}]):
            with self.assertRaisesRegex(ValueError, 'probe'):
                evaluate([case], lambda *_: rows)
