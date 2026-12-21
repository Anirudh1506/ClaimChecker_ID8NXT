# Evaluation v1 · frozen before implementation

The unit of classification is one labelled claim occurrence. Report development (7 replies, 11 occurrences) separately from challenge (6 new single-claim replies, 2 per class). Repetitions count. Additional regression and CLI checks are outside both scores.

## Fixed scorecard

Run both classifiers on the same isolated claims. Each call must return exactly one result. Record crashes or malformed responses as failed runs and preserve the error before fixing and rerunning. Never drop cases.

| Metric | Numerator | Denominator |
|---|---|---|
| False approval rate ↓ | Incorrect supported predictions | Actual unsupported plus contradicted |
| Support precision ↑ | Correct supported predictions | All supported predictions |
| Support recall ↑ | Correct supported predictions | Actual supported |
| Verdict accuracy ↑ | Correct three-way labels | Claims |
| Evidence agreement ↑ | Exact expected excerpt or expected null | Claims |

Then run the engine on original replies. Extraction accuracy counts replies with exactly the ordered expected spans after trimming outer whitespace only. Full success additionally requires exact verdicts, exact evidence and a nonblank string reason for each claim. Divide each by reply count. Review reason quality manually and disclose errors separately.

Report raw fractions and percentages to one decimal, N/A for zero denominators. Show a three-class confusion matrix with actual rows and predicted columns. Baseline splits policy sentences at terminal punctuation followed by whitespace or end, case-folds, collapses whitespace and strips trailing .!? for equality. Return supported with the first matching original sentence, otherwise unsupported with null. No baseline extraction score.

Development targets are 0/6 false approvals, 5/5 supported recovered, 11/11 correct verdicts and evidence, 7/7 complete replies. No pass threshold for challenge results.

## Challenge release

The challenge set is pre-labelled by the same assistant designing the checker. It is held out of rule development, not independently blinded. Do not inspect its contents during implementation. Routine tests validate data and checksums only. A checksum detects accidental edits. It does not certify label quality.

1. Run development tests. Record the engine commit and Python version before opening the challenge set for scoring.
2. Score once with fixed rules and save the first predictions, commands and errors. Report both sets separately in EVALUATION.md.
3. If challenge results guide changes, label later runs as regression results. Use new cases for a new held-out estimate. Version any label or scoring corrections separately and retain v1.
