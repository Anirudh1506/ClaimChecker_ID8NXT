# ClaimCheck

[**Try the live demo**](https://claimcheck-id8nxt.faithfulibis32.chatgpt.site/) · [Evaluation report](EVALUATION.md) · [Sample text files](samples/START-HERE.txt)

ClaimCheck checks an AI support reply against a policy, one claim at a time. Each verdict includes a reason and the relevant policy excerpt when one is available. The checker uses deterministic rules and requires no API key.

## Run the demo

From the repository root, with Python 3.9 or newer and no packages to install, run

```sh
python3 cli.py --demo
```

The [seven examples](examples.json) include a supported reply, an invented shipping benefit and a mixed reply. The demo computes predictions from the policy and answer. Only the tests and evaluator use the expected labels.

### What the mixed example shows

> The return window is 30 days. Refund processing takes 5 business days.

| Claim in the AI reply | Verdict | Why |
|---|---|---|
| The return window is 30 days. | Supported | The policy confirms the duration. |
| Refund processing takes 2 business days. | Contradicted | The policy specifies 5 business days. |
| Return shipping is free. | Unsupported | The policy gives no shipping price. |

**Unsupported** means the checker could not verify a claim. The policy may be silent, or the checker may have missed a valid paraphrase.

## Check your own text

Replace the sample paths with UTF-8 text files. Add `--json` to any CLI mode for an array of reports.

```sh
python3 cli.py --reference samples/02-text-files/policy.txt --answer samples/02-text-files/reply.txt
python3 cli.py --batch --reference samples/policies.txt --answer samples/replies.txt --json
```

In batch mode, start each reply with a unique header such as `@@ order-1` on its own line. Use matching policy IDs in any order, or one unmarked policy shared by every reply. See the [batch guide](samples/03-multiple-responses/guide.txt).

To use the function directly, import `check_answer` from [checker.py](checker.py).

```python
from checker import check_answer

results = check_answer("A guided tour costs €12.", "A guided tour costs €5.")
print(results[0]["verdict"])  # contradicted
```

For a local web interface, run `python3 web.py` and open [localhost](http://127.0.0.1:8765/). The [public demo](https://claimcheck-id8nxt.faithfulibis32.chatgpt.site/) downloads Python through Pyodide on first load and checks text in the browser. Choose **price comparison** and press **Check claims** to see how V2 distinguishes a tour price from a day-pass price.

## How it works

1. Split clear independent assertions and preserve their original wording.
2. Use shared terms to find candidate evidence. Overlap alone never proves support.
3. Check normalized equality, explicit negation and fixed numerical facts. Compare values only when the property phrase and units agree. Withhold approval when evidence conflicts or the rules cannot resolve the claim.

The [engine log](ENGINE.md) covers failed attempts and fixes. The [architecture notes](ARCHITECTURE.md) explain the interfaces and trade-offs.

## Tests and evaluation

```sh
python3 -m unittest discover -s tests
python3 evaluate.py
```

The first command runs 32 tests. The second compares the current engine with normalized exact matching on development examples. Add `--json` for individual predictions. The [evaluation report](EVALUATION.md) includes the frozen protocol, confusion matrices and failure analysis.

| Verdict accuracy | Exact match | V1 | V2 |
|---|---:|---:|---:|
| Development, 11 claim occurrences | 9/11 | 11/11 | 11/11 |
| Six challenge cases | 3/6 | 4/6 first run | 5/6 regression |

V1 found the correct evidence in all six challenge cases but missed a price contradiction and a paraphrase. After reviewing those failures, V2 generalized fixed-value comparisons beyond durations. It caught the price error. **The V2 score reuses known cases** and does not measure performance on new data.

## What I would change next

“A bicycle rental includes a helmet” and “A helmet is included with a bicycle rental” express the same fact. ClaimCheck retrieves the right sentence but marks the second wording unsupported. I would test a paraphrase-aware comparison on fresh examples, including sentences that reverse who did what. I would track false approvals alongside recall before replacing any deterministic rules.

The checker also struggles with complex conditions, ranges and unit conversions. It does not flag omitted facts because the inputs do not specify what the reply must cover.

## Development notes

Codex helped plan the rules, implement the CLI and web interface, write tests and investigate failures. The [first challenge predictions](evaluation/heldout-first.json) are preserved separately from the [V2 regression](evaluation/v2-heldout-regression.json). The challenge set was authored during the same development process and was not independently blinded.

For maintainers, `python3 build_demo.py .` generates the static site in `dist/`. Publishing is separate from pushing to GitHub.
