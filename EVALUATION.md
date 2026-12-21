# ClaimCheck evaluation report

**Pre-run draft.** The fixture counts below describe expected labels. No engine results are available yet.

## Question

How often does the checker approve a claim the policy does not justify, and how much genuine support does it recognize?

## Data and method

The [development examples](examples.json) contain 7 replies and 11 claim occurrences. Five are supported, four unsupported and two contradicted. Some claims recur. Always predicting supported would score 5/11 on these labels while approving all 6 unjustified claims.

Before tuning, prepare six new single-claim challenge cases, two per verdict, with different wording and topics. Include a paraphrase, a changed condition and a distracting number. Label claims and acceptable evidence manually. Freeze the cases and keep them separate from development. Run once after freezing the rules. If any cases influence revisions, disclose that and stop calling them unseen.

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
