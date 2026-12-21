"""Validate data only. Never send challenge cases to the checker here."""
import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FixtureTests(unittest.TestCase):
    def test_frozen_files(self):
        manifest = ROOT / 'evaluation/SHA256SUMS'
        for line in manifest.read_text().splitlines():
            digest, filename = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / filename).read_bytes()).hexdigest(),
                             digest, filename)

    def test_labels_and_spans(self):
        ids = set()
        for filename, count, distribution in [
            ('examples.json', 7, (5, 4, 2)),
            ('evaluation/heldout.json', 6, (2, 2, 2)),
        ]:
            cases = json.loads((ROOT / filename).read_text())
            self.assertEqual(len(cases), count)
            labels = Counter()
            for case in cases:
                self.assertNotIn(case['id'], ids)
                ids.add(case['id'])
                self.assertTrue(case['expected'])
                if filename != 'examples.json':
                    self.assertEqual(len(case['expected']), 1)
                end = 0
                for row in case['expected']:
                    claim = row['claim']
                    self.assertTrue(claim.strip())
                    end = case['answer'].index(claim, end) + len(claim)
                    evidence = row['evidence']
                    if evidence is None:
                        self.assertEqual(row['verdict'], 'unsupported')
                    else:
                        self.assertTrue(evidence.strip())
                        self.assertIn(evidence, case['reference'])
                    labels[row['verdict']] += 1
            self.assertEqual(labels, dict(zip(
                ('supported', 'unsupported', 'contradicted'), distribution)))
