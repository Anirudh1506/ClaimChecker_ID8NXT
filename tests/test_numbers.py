import unittest

from checker import check_answer


class NumericalTests(unittest.TestCase):
    def test_comparable_values(self):
        for policy, claim, verdict in [
            ('Shipping costs €8.50.', 'Shipping costs 8.5 euros.', 'supported'),
            ('A ticket costs £1.', 'A ticket costs £2.', 'contradicted'),
            ('Delivery takes 1 hour.', 'Delivery takes 2 hours.', 'contradicted'),
            ('Each box contains 1 bottle.', 'Each box contains 3 bottles.', 'contradicted'),
            ('Each pack includes 4 tokens.', 'Each pack includes 6 tokens.', 'contradicted'),
            ('A bag weighs 5 kg.', 'A bag weighs 6 kg.', 'contradicted'),
        ]:
            with self.subTest(claim=claim):
                row, = check_answer(policy, claim)
                self.assertEqual(row['verdict'], verdict)
                self.assertEqual(row['evidence'], policy)
                self.assertIn('policy', row['reason'].lower())

    def test_incompatible_contexts(self):
        for policy, claim in [
            ('A ticket costs 5 euros.', 'A ticket costs 8 dollars.'),
            ('A ticket costs up to $10.', 'A ticket costs $5.'),
            ('Delivery takes at least 3 days.', 'Delivery takes 5 days.'),
            ('Delivery takes 3 business days.', 'Delivery takes 5 days.'),
            ('Shipping costs 5 to 8 euros.', 'Shipping costs 6 euros.'),
            ('A box contains 4 pencils.', 'A box contains 2 pens.'),
            ('A box contains 4 pens.', 'A box contains 2 blue pens.'),
            ('Returns take 2 days.', 'Shipping takes 4 days.'),
            ('Delivery usually takes 3 days.', 'Delivery usually takes 5 days.'),
            ('Shipping costs $8 for members.', 'Shipping costs $3.'),
        ]:
            with self.subTest(policy=policy):
                row, = check_answer(policy, claim)
                self.assertEqual(row['verdict'], 'unsupported')

    def test_price_distractor(self):
        for policy in ('A pass costs 5 euros. A ticket costs 8 euros.',
                       'A ticket costs 8 euros. A pass costs 5 euros.'):
            row, = check_answer(policy, 'A ticket costs 5 euros.')
            self.assertEqual(row['evidence'], 'A ticket costs 8 euros.')
            for word in ('5', '8', 'euros'):
                self.assertIn(word, row['reason'])

    def test_conflicting_prices(self):
        row, = check_answer('A pass costs €8. A pass costs €6.', 'A pass costs €8.')
        self.assertEqual(row['verdict'], 'unsupported')

    def test_explanations(self):
        for policy, claim, detail in [
            ('Unused items qualify.', 'All items qualify.', 'unused'),
            ('Members save on weekdays.', 'Members save every day.', 'weekdays'),
            ('Refunds arrive within 5 days.', 'Refunds arrive within 2 days.', 'within'),
        ]:
            with self.subTest(claim=claim):
                row, = check_answer(policy, claim)
                self.assertEqual(row['verdict'], 'unsupported')
                self.assertIn(detail, row['reason'].lower())

    def test_equivalent_evidence_is_not_a_conflict(self):
        row, = check_answer('A pass costs €8. A pass costs 8 euros.', 'A pass costs €5.')
        self.assertEqual(row['verdict'], 'contradicted')

    def test_unrelated_units_and_amounts(self):
        for claim in ['A pass costs 8 dollars.', 'A pass costs 8 euros for members.']:
            row, = check_answer('A pass costs €8.', claim)
            self.assertEqual(row['verdict'], 'unsupported')
