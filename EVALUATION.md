# ClaimCheck evaluation | First held-out run

ClaimCheck classified **4 of 6** replies correctly. Exact matching classified **3 of 6**. The one extra correct verdict was an explicit negation. Both methods approved only the museum example. Neither approved an unjustified claim, and both missed a valid paraphrase.

## Held-out scorecard

| Metric | Exact match | ClaimCheck |
|---|---:|---:|
| False approvals | 0/4 (0.0%) | 0/4 (0.0%) |
| Support precision | 1/1 (100.0%) | 1/1 (100.0%) |
| Support recall | 1/2 (50.0%) | 1/2 (50.0%) |
| Verdict accuracy | 3/6 (50.0%) | 4/6 (66.7%) |
| Evidence agreement | 2/6 (33.3%) | 6/6 (100.0%) |
| Extraction | N/A | 6/6 (100.0%) |
| Full replies | N/A | 4/6 (66.7%) |

Each reply contains one claim. Extraction here does not test compound sentences. Evidence agreement includes the correct absence of evidence for H04. The baseline returned the expected evidence only for H02 and H04.

## Case review

| Case | Expected | Exact match | ClaimCheck |
|---|---|---|---|
| H01 · Helmet included in rental | Supported | Unsupported | Unsupported |
| H02 · Museum opens at noon | Supported | Supported | Supported |
| H03 · Weekday discount extended to every day | Unsupported | Unsupported | Unsupported |
| H04 · Free parking unrelated to wheelchair access | Unsupported | Unsupported | Unsupported |
| H05 · Locker price confused with towel price | Contradicted | Unsupported | Unsupported |
| H06 · Gallery pet restriction reversed | Contradicted | Unsupported | Contradicted |

**H01 — missed support.** The checker retrieved “A bicycle rental includes a helmet.” The reply said “A helmet is included with a bicycle rental.” Changing active to passive voice preserved meaning but broke normalized equality. The fallback reason described uncertainty without explaining the paraphrase. Test active/passive equivalence alongside reversed subject and object roles before expanding support rules.

**H05 — missed contradiction.** The reply said “Locker hire costs 3 euros.” The selected evidence said “Locker hire costs 8 euros.” The 3-euro towel was a distractor. The numerical rule handles fixed durations only, so the generic overlap explanation omitted an explicit price conflict. Prioritize fixed-price comparisons with matching item, currency and conditions. Include controls for ranges, discounts and different currencies.

**Reason review.** H03 correctly withheld approval but the explanation could identify the missing weekend coverage. H02, H04 and H06 gave appropriate reasons. Neither failed verdict resulted from extraction or evidence selection.

### Held-out confusion matrices

Rows are expected labels. Columns count predictions.

| Method | Expected | Supported | Unsupported | Contradicted |
|---|---|---:|---:|---:|
| Exact match | Supported | 1 | 1 | 0 |
| Exact match | Unsupported | 0 | 2 | 0 |
| Exact match | Contradicted | 0 | 2 | 0 |
| ClaimCheck | Supported | 1 | 1 | 0 |
| ClaimCheck | Unsupported | 0 | 2 | 0 |
| ClaimCheck | Contradicted | 0 | 1 | 1 |

## Run record and limitations

Python 3.9.6, clean revision `e8d6399cd6644c8d4257117761c1fa9a0278582d`. All frozen checksums and 25 tests passed before scoring. The development-only CLI hardcodes its dataset name, so the command used the same scorer directly and corrected only the output label. The first run exited 0 with empty stderr. [Predictions](evaluation/heldout-first.json) · [Cases](evaluation/heldout.json) · [Protocol](evaluation/PROTOCOL.md)

```sh
shasum -a 256 -c evaluation/SHA256SUMS
python3 -B -m unittest discover -s tests
set -C
python3 -B -c 'import json,evaluate; r=evaluate.evaluate(json.load(open("evaluation/heldout.json"))); r["dataset"]="heldout"; print(json.dumps(r,indent=2,ensure_ascii=False))' > evaluation/heldout-first.json 2> evaluation/heldout-first.stderr
```

The overwrite guard protects existing artifacts. Use a new filename for regression runs. The same assistant authored these six examples and designed the rules. This was a small, non-blinded holdout. One case moves accuracy by 16.7 percentage points. Precision rests on one approval. Use fresh cases for any future generalization estimate.

# Development set

**ClaimCheck identified both contradictions that exact matching missed.** Both methods approved the same five claims and rejected the same six. The improvement was in explaining why a claim failed and citing the relevant policy.

## Results

| Metric | Exact match | ClaimCheck |
|---|---:|---:|
| False approvals | 0/6 (0.0%) | 0/6 (0.0%) |
| Support precision | 5/5 (100.0%) | 5/5 (100.0%) |
| Support recall | 5/5 (100.0%) | 5/5 (100.0%) |
| Verdict accuracy | 9/11 (81.8%) | 11/11 (100.0%) |
| Evidence agreement | 8/11 (72.7%) | 11/11 (100.0%) |
| Extraction | N/A | 7/7 (100.0%) |
| Full replies | N/A | 7/7 (100.0%) |

### Confusion matrices

Rows give expected labels. Columns give predicted counts.

| Method | Expected | Supported | Unsupported | Contradicted |
|---|---|---:|---:|---:|
| Exact match | Supported | 5 | 0 | 0 |
| Exact match | Unsupported | 0 | 4 | 0 |
| Exact match | Contradicted | 0 | 2 | 0 |
| ClaimCheck | Supported | 5 | 0 | 0 |
| ClaimCheck | Unsupported | 0 | 4 | 0 |
| ClaimCheck | Contradicted | 0 | 0 | 2 |

## Where the methods differed

| Claim | Exact match | ClaimCheck |
|---|---|---|
| Refund processing takes 2 business days. | Unsupported, no evidence | Contradicted by the fixed 5-business-day duration. |
| Gift cards are refundable. | Unsupported, no evidence | Contradicted by explicit negation. |
| All items are eligible for a refund. | Unsupported, no evidence | Unsupported, citing eligibility for unused items. The policy leaves other items unspecified. |

Manual review of the engine reasons found no factual errors in these examples. The missing-condition explanation is generic. It could identify “unused” as the condition that “all items” omits.

## How to reproduce

Run from the repository root with Python 3.9.6. The engine corresponds to commit ec8915a. The evaluator was added in the working tree after that revision.

```sh
python3 evaluate.py
python3 evaluate.py --json > development.json
python3 -B -m unittest discover -s tests -p test_evaluate.py
```

The [frozen protocol](evaluation/PROTOCOL.md) defines the denominators. Both classifiers receive the same 11 isolated claim occurrences from [seven development replies](examples.json). The control returns supported on normalized sentence equality and otherwise unsupported. It cannot predict contradiction. Evidence agreement includes correctly returning no excerpt. A second pass gives the engine the original replies, requiring ordered spans, labels, evidence and nonblank reasons. See the [development predictions](evaluation/development.json).

## Limits and next improvement

These cases guided development. Some claims repeat, and all supported occurrences match normalized policy wording. An 18.2 percentage point accuracy difference here represents just two claims. This comparison cannot show how reliably either method handles paraphrases or unfamiliar policies.

See the [engine log](ENGINE.md) for development failures and fixes. The next improvement to investigate is a specific explanation for missing conditions, verified against separate examples before adoption.

## V2 regression review

The first held-out results above remain V1 results. V2 was designed after inspecting those cases. These are regression measurements on the same labels. No fresh estimate of generalization was made.

| Measure | Exact match | V1 first run | V2 regression |
|---|---:|---:|---:|
| False approvals | 0/4 (0.0%) | 0/4 (0.0%) | 0/4 (0.0%) |
| Support precision | 1/1 (100.0%) | 1/1 (100.0%) | 1/1 (100.0%) |
| Support recall | 1/2 (50.0%) | 1/2 (50.0%) | 1/2 (50.0%) |
| Verdict accuracy | 3/6 (50.0%) | 4/6 (66.7%) | 5/6 (83.3%) |
| Evidence agreement | 2/6 (33.3%) | 6/6 (100.0%) | 6/6 (100.0%) |
| Extraction | N/A | 6/6 (100.0%) | 6/6 (100.0%) |
| Full replies | N/A | 4/6 (66.7%) | 5/6 (83.3%) |

H05 was the only changed verdict. The checker now cites locker hire at 8 euros and contradicts the claim of 3 euros. H03 now identifies the missing weekend coverage. H01 remains unsupported despite correct evidence. Support recall did not improve.

| V2 expected / predicted | Supported | Unsupported | Contradicted |
|---|---:|---:|---:|
| Supported | 1 | 1 | 0 |
| Unsupported | 0 | 2 | 0 |
| Contradicted | 0 | 0 | 2 |

Development scores remained unchanged across all seven measures, including 11/11 verdicts and 7/7 full replies. [Development predictions](evaluation/v2-development.json) · [Former holdout regression](evaluation/v2-heldout-regression.json)

Reproduce without overwriting any saved results from the repository root.

```sh
python3 -B -m unittest discover -s tests
python3 -B evaluate.py
python3 -B -c 'import json,evaluate; r=evaluate.evaluate(json.load(open("evaluation/heldout.json"))); print(r["engine"])'
```
