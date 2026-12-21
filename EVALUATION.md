# ClaimCheck evaluation report

**Development checkpoint.** Baseline and challenge results remain pending.

## Question

How often does the checker approve a claim the policy does not justify, and how much genuine support does it recognize?

## Data and method

The [development examples](examples.json) contain 7 replies and 11 claim occurrences. Five are supported, four unsupported and two contradicted. Some claims recur. Always predicting supported would score 5/11 on these labels while approving all 6 unjustified claims.

The [frozen protocol](evaluation/PROTOCOL.md) defines v1. Six additional single-claim replies are reserved for the first challenge run, balanced across the three labels. The same assistant designed the rules and authored these cases, so this is a small exploratory evaluation without independent blinding.

Record the Git revision, Python version, commands and fixture versions. Compare with a baseline that marks a claim supported only on normalized full-sentence equality and otherwise returns unsupported. Use identical pre-segmented claims for both classifiers. Then run the full engine on raw replies.

## Results to fill after execution

Report counts alongside percentages. Repeat this table separately for each dataset. Use N/A for zero denominators.

| Metric | Definition | Baseline | Engine |
|---|---|---|---|
| False approvals | Unsupported or contradicted claims called supported / all actually unsupported or contradicted claims | Pending | Pending |
| Support precision | Correct approvals / all approvals | Pending | Pending |
| Support recall | Correct approvals / all actually supported claims | Pending | Pending |
| Verdict accuracy | Correct labels / all pre-segmented claims | Pending | Pending |
| Evidence agreement | Correct excerpt or expected null / all pre-segmented claims | Pending | Pending |
| Extraction exact match | Replies with every ordered claim span correct / all replies | N/A | Pending |
| Full reply pass | Replies with all ordered spans, verdicts and evidence correct and reasons present / all replies | N/A | Pending |

For extraction, trim surrounding whitespace only. Extra, missing or merged claims fail the reply. For evidence, accept only pre-labelled excerpts or null as specified. Read the reasons manually for factual errors. Record any misleading explanation even if the automated test passes.

### Verdict confusion matrix

Fill with counts for pre-segmented claims. Rows are expected labels and columns are engine predictions.

| Expected | Supported | Unsupported | Contradicted |
|---|---:|---:|---:|
| Supported | — | — | — |
| Unsupported | — | — | — |
| Contradicted | — | — | — |

## Interpretation and follow-up

Development target — zero false approvals out of six, all five supported occurrences recognized and seven complete replies passing. These are acceptance targets. The challenge set is descriptive. Neither sample establishes production reliability.

For each failure, record the original text, expected and observed verdicts, evidence, first failing stage and proposed fix. Preserve the first run when reporting a rerun. Explain one real error in detail and choose the next improvement based on the observed failures.

## Development checkpoint | checker.py v1

Eight engine test methods passed. The isolated-claim assertions verified every expected verdict and excerpt. The full-reply assertions also checked ordered spans and nonblank reasons. Regression tests are excluded from the score denominators.

| Measure | Development result |
|---|---|
| False approvals | 0/6 (0.0%) |
| Support precision | 5/5 (100.0%) |
| Support recall | 5/5 (100.0%) |
| Verdict accuracy | 11/11 (100.0%) |
| Evidence agreement | 11/11 (100.0%) |
| Extraction exact match | 7/7 (100.0%) |
| Full reply pass | 7/7 (100.0%) |

All five supported occurrences match policy wording after normalization. This set cannot establish paraphrase recall. The evidence filter was adjusted using these cases. See [implementation log](ENGINE.md) for failures and fixes. The comparison table and challenge evaluation remain open.
