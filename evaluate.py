"""Development comparison only. Run python3 evaluate.py [--json]."""
import argparse
import json
from pathlib import Path
import re

from checker import check_answer

LABELS = ('supported', 'unsupported', 'contradicted')


def baseline(policy, claim):
    """Independent exact-match control, following evaluation/PROTOCOL.md."""
    def normalize(text):
        return ' '.join(text.casefold().split()).rstrip('.!?')

    for sentence in re.split(r'(?<=[.!?])\s+', policy.strip()):
        if normalize(sentence) == normalize(claim):
            return 'supported', sentence
    return 'unsupported', None


def ratio(n, d):
    return f'{n}/{d} ({100*n/d:.1f}%)' if d else 'N/A'


def predict(check, case, text, isolated=False):
    rows = check(case['reference'], text)
    if not isinstance(rows, list) or (isolated and len(rows) != 1):
        raise ValueError(f"{case['id']}: unexpected result count or type for {text!r}")
    for row in rows:
        if not (isinstance(row, dict) and row.get('verdict') in LABELS
                and isinstance(row.get('claim'), str) and row['claim'].strip()
                and isinstance(row.get('reason'), str)
                and isinstance(row.get('evidence', False), (str, type(None)))):
            raise ValueError(f"{case['id']}: malformed result {row!r}")
    return rows


def summarize(records, method):
    matrix = [[0 for _ in LABELS] for _ in LABELS]
    evidence = 0
    for record in records:
        expected, actual = record['expected'], record[method]
        matrix[LABELS.index(expected['verdict'])][LABELS.index(actual['verdict'])] += 1
        evidence += expected['evidence'] == actual['evidence']
    correct = sum(matrix[i][i] for i in range(len(LABELS)))
    true = matrix[0][0]
    false = sum(row[0] for row in matrix[1:])
    positives = sum(matrix[0])
    n = len(records)
    scores = {
        'False approvals': ratio(false, n - positives),
        'Support precision': ratio(true, true + false),
        'Support recall': ratio(true, positives),
        'Verdict accuracy': ratio(correct, n),
        'Evidence agreement': ratio(evidence, n),
    }
    return dict(matrix=matrix, scores=scores)


def evaluate(cases, check=check_answer):
    records = []
    for case in cases:
        for expected in case['expected']:
            claim = expected['claim']
            verdict, evidence = baseline(case['reference'], claim)
            result, = predict(check, case, claim, isolated=True)
            records.append(dict(id=case['id'], expected=expected, engine=result,
                                baseline=dict(verdict=verdict, evidence=evidence)))

    replies = []
    for case in cases:
        rows = predict(check, case, case['answer'])
        gold = case['expected']
        extracted = [r['claim'].strip() for r in rows] == [g['claim'].strip() for g in gold]
        passed = extracted and all(
            r['verdict'] == g['verdict'] and r['evidence'] == g['evidence']
            and r['reason'].strip() for r, g in zip(rows, gold)
        )
        replies.append(dict(id=case['id'], extracted=extracted, passed=passed, results=rows))

    engine = summarize(records, 'engine')
    for name, key in [('Extraction', 'extracted'), ('Full replies', 'passed')]:
        engine['scores'][name] = ratio(sum(r[key] for r in replies), len(replies))
    return dict(dataset='development', labels=LABELS, baseline=summarize(records, 'baseline'),
                engine=engine, claims=records, replies=replies)


def display(report):
    print(f"{'Development':22} {'Exact match':18} ClaimCheck")
    for metric, value in report['engine']['scores'].items():
        control = report['baseline']['scores'].get(metric, 'N/A')
        print(f'{metric:22} {control:18} {value}')
    print('\nRows expected, columns predicted in order:', ', '.join(LABELS))
    for method in ('baseline', 'engine'):
        print(method)
        for label, row in zip(LABELS, report[method]['matrix']):
            print(f'  {label:14}', *row)
        for record in report['claims']:
            errors = [k for k in ('verdict', 'evidence')
                      if record[method][k] != record['expected'][k]]
            if errors:
                print(f"  {record['id']} ({', '.join(errors)}): {record['expected']['claim']}")
    for reply in report['replies']:
        if not reply['passed']:
            print(f"  Full reply failed: {reply['id']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='include all predictions')
    args = parser.parse_args()
    path = Path(__file__).resolve().with_name('examples.json')
    report = evaluate(json.loads(path.read_text(encoding='utf-8')))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        display(report)
