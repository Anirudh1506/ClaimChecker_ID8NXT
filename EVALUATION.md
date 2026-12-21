# ClaimCheck evaluation | Development set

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

These cases guided development. Some claims repeat, and all supported occurrences match normalized policy wording. An 18.2 percentage point accuracy difference here represents just two claims. This comparison cannot show how reliably either method handles paraphrases or unfamiliar policies. The held-out evaluation remains deferred.

See the [engine log](ENGINE.md) for development failures and fixes. The next improvement to investigate is a specific explanation for missing conditions, verified against separate examples before adoption.
