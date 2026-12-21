# ClaimCheck design and decision log

**Status** Engine and CLI implemented. See the CLI checkpoint for test results.

## Reviewer guide

ClaimCheck answers one question for each claim in a support reply. Does the supplied policy justify it? The checker only uses the text provided. An unsupported claim may still be true.

For a quick review, read the worked example and verdict rules. The application structure maps each step to its owner. The decision log records the trade-offs and how to check them.

## Worked example

Policy — “The return window is 30 days. Refunds take 5 business days.”

Reply — “The return window is 30 days. Refunds take 2 business days. Return shipping is free.”

| Claim | Expected verdict | Policy evidence | Reason |
|---|---|---|---|
| The return window is 30 days. | Supported | The return window is 30 days. | The term and duration match. |
| Refunds take 2 business days. | Contradicted | Refunds take 5 business days. | The same processing time has a different value. |
| Return shipping is free. | Unsupported | None | The policy gives no shipping price. |

These are expected results. Tests will establish actual behavior.

## Application structure

Keep one reusable Python module and a thin command-line interface. Each row below describes a responsibility, not a separate service.

| File | Responsibility |
|---|---|
| README.md | Give the reviewer run commands, sample output, limitations and a link to this document. |
| cli.py | Read UTF-8 files or demo cases, call the checker, format results and report input errors. |
| checker.py | Own the public function and the decision rules. Keep file access and printing outside this module. |
| examples.json | Store original policies, replies and manually assigned expected verdicts in claim order. |
| tests/test_checker.py | Check examples, difficult cases and the CLI using unittest. |
| ARCHITECTURE.md | Record the design, changes, evidence and open limitations. |

### Public contract

`check_answer(reference: str, answer: str) -> list[dict]` returns one result per extracted claim, in reply order. Each result contains the original claim, a lowercase verdict, a verbatim policy excerpt or null, and a short reason. A contradiction requires evidence. Unsupported results may quote a relevant clause if the reason explains what remains unverified.

```json
{
  "claim": "Refunds take 2 business days.",
  "verdict": "contradicted",
  "evidence": "Refunds take 5 business days.",
  "reason": "The policy specifies 5 business days. The reply says 2."
}
```

Blank input raises ValueError. The CLI should report invalid inputs or unreadable files with a nonzero exit code. A completed check succeeds even when the verdict is contradicted.

### Planned commands

```sh
python3 cli.py --demo
python3 cli.py --reference policy.txt --answer answer.txt --json
python3 -m unittest discover -s tests
```

The demo must calculate verdicts from the input texts. Only the tests read expected verdicts for comparison.

## How a claim moves through the checker

| Step | Proposed helper in checker.py | What happens and why |
|---|---|---|
| 1 | validate_inputs | Reject blank text so a missing policy cannot silently produce a list of unsupported claims. |
| 2 | extract_claims | Split sentences and simple independent clauses. Keep conditions attached to their claims. Preserve the original wording for review. |
| 3 | normalize | Standardize case, spacing and punctuation for comparison. Preserve numbers, units, negation and restrictions such as “only” and “within”. |
| 4 | find_candidates | Use shared topic terms to locate potentially relevant policy sentences. Keep multiple candidates so a shared number alone cannot decide the outcome. |
| 5 | assess_claim | Compare the subject, action, conditions and values using the rules below. Treat unresolved ambiguity as unsupported. |
| 6 | check_answer | Assemble results in input order. Return the same data to the CLI and tests. |

### Verdict rules

1. **Unsupported** if no comparable policy statement exists, relevant evidence conflicts, or a condition cannot be resolved.
2. **Contradicted** if the same subject, action and conditions have explicitly incompatible facts. Compare numbers only when they describe the same property with comparable units and qualifiers. “Within 5 days” and “within 2 days” alone do not prove a contradiction.
3. **Supported** if the wording matches after normalization or an explicitly tested equivalent rule accounts for every material detail. Extra promises require evidence.
4. **Unsupported** for any remaining uncertainty. Explain the missing evidence.

A mixed reply gets separate verdicts. If a sentence cannot be split safely, assess it conservatively as a whole and document the limitation.

## Decision log

All entries start as proposed. Mark a decision adopted when implemented and link its tests or review evidence. When a decision changes, keep the original entry and link its replacement.

| ID | Decision and reason | Alternative and cost | Verification planned |
|---|---|---|---|
| D01 | Use standard-library Python so reviewers can run it offline with one command. | A local model may handle more paraphrases but adds setup and evaluation work. | Run the demo in a clean Python environment. |
| D02 | Separate the function from the CLI so tests and other programs can reuse it. | A single script mixes file handling with verdict logic. | Compare CLI JSON with direct function results. |
| D03 | Return three verdicts per claim so missing evidence stays distinct from conflicting evidence. | A binary label hides why a claim failed. | Check all three verdicts in the worked example. |
| D04 | Split only clear independent clauses to preserve policy conditions. | Splitting every “and” breaks phrases such as “unused and sealed”. | Test a compound reply and a joined condition. |
| D05 | Use word overlap to find evidence and explicit rules to decide support. | A similarity threshold can accept a changed number or reversed meaning. Conservative rules will miss some paraphrases. | Change one number or one negation in an otherwise identical claim. |
| D06 | Preserve verbatim evidence and give a reason so reviewers can audit each result. | Labels alone are shorter but hard to diagnose. | Assert each quoted excerpt occurs in the original policy. |
| D07 | Define expected results before coding and keep them independent of the checker. | Generating expectations from actual output can hide regressions. | Review the fixture labels manually and run automated comparisons. |
| D08 | Defer omission detection until required facts are specified. | Treating every policy sentence as mandatory penalizes focused answers. | Revisit if a customer question or required-facts list becomes available. |

## Build and review sequence

1. Write supported, unsupported and mixed fixtures. Record the exact claims, evidence and verdicts expected before implementing matching.
2. Build the function in pipeline order. Test each decision with a positive example and a nearby failure case.
3. Add the CLI and verify that demo and file inputs follow the same path.
4. Challenge the checker with a changed unit, negation, unrelated number, added promise, omitted condition and paraphrase. Record actual failures, including any left unresolved.
5. Run the documented commands from a clean checkout. Add observed results, one improvement and a factual account of Codex use to the README. Check the public file list for private data before publication.

### How to record future changes

For each new design choice, implementation rule or bug fix, append a short entry in the same change as the code. Group routine edits under the decision they implement. Link the relevant function and test by name.

| Field | What to record |
|---|---|
| ID, date and status | Proposed, adopted, revised, deferred or superseded |
| Trigger | The requirement or example that prompted the choice |
| Choice and alternative | What changed, why, and the trade-off accepted |
| Evidence | Test name, command and observed result, or clearly mark unverified |
| Remaining limitation | What still fails or would prompt a different approach |

Keep the README short. This file holds the reasoning and history so a reviewer can trace a change without reading the development chat.

## CLI v1 design

The first milestone is a local command that runs from the repository root. The proposed acceptance cases live in [examples.json](examples.json). They define expectations before implementation. All seven now pass the engine tests.

| Invocation | Expected behavior |
|---|---|
| `python3 cli.py --demo` | Run all bundled examples and print case names followed by numbered claims, verdicts, evidence and reasons. |
| `python3 cli.py --reference policy.txt --answer reply.txt` | Read two UTF-8 files and show the same report for one reply. |
| Add `--json` to either mode | Write only a JSON array of reports to stdout. Each report has a string `id` and a `results` array using the public contract above. Use `input` as the file-mode ID. |
| `python3 cli.py --help` | Show usage and examples without checking any text. |

Require exactly one mode. Resolve user paths from the current working directory and the demo fixture relative to cli.py. Exit 0 for a completed evaluation or help, 2 for invalid arguments and 1 for unreadable, invalid UTF-8 or blank input. Send errors to stderr with the affected input and a corrective hint. No partial JSON on failure.

### Acceptance criteria

- For each fixture, compare the ordered list of original claims, verdicts and evidence with `expected`. Require a nonempty reason but allow wording changes. Null means no relevant evidence was found.
- Re-run the mixed reply with a changed policy value. The verdict must follow the supplied policy. Never pass expected results to the evaluator.
- Match explicit fixed durations only when the property, units and conditions agree. A changed deadline or a missing qualifier alone is insufficient to prove the opposite. Return unsupported when uncertain.
- Check file and demo modes with and without JSON. Parse stdout and check exit codes and stderr separately. Test one missing path, a blank answer and conflicting modes.

### Additional decisions

| ID | Choice and reason | Alternative and trade-off | How to verify |
|---|---|---|---|
| D09 | Use one report array for both CLI modes so a consumer needs one parser. Keep the Python function returning individual results. | A single object for file mode saves one wrapper but changes the format between modes. | Parse both modes with the same test helper. |
| D10 | Separate command errors from claim verdicts so automation can distinguish a failed run from a policy mismatch. | A failure code for unsupported claims would suit a build gate but complicates demos. | Test unsupported input and missing files separately. |
| D11 | Keep the public link independent of the CLI. The [GitHub repository](https://github.com/Anirudh1506/ClaimChecker_ID8NXT) is the submission candidate once anonymous access is confirmed. | A hosted demo adds deployment work. If the form requires a runnable URL, add a small web interface calling the same Python function after CLI verification. | Open the repository signed out and check the exact form wording before submitting. |

D09 and D10 are implemented. D11 remains a separate submission decision. No deployment or repository visibility change is part of this design step.

## Test-first checkpoint

See the [engine design](ENGINE.md), [frozen scoring protocol](evaluation/PROTOCOL.md) and [report](EVALUATION.md).

| ID | Adopted decision | Reason and limitation | Verification |
|---|---|---|---|
| D18 | Freeze labels and scoring rules with SHA-256 checksums. | Prevent accidental edits after observing results. Intentional revisions need a new version. | Run the fixture tests below. |
| D19 | Keep six balanced challenge cases outside the demo and engine tests. | Avoid tuning through repeated test feedback. The author knows the cases, so this is a limited holdout. | Only fixture validation reads challenge data during development. |
| D20 | Separate isolated claims, full replies and CLI contracts. | Locate failures without mixing interface problems into classifier scores. Extra regression cases do not change metric denominators. | See tests/test_checker.py. |

Initial run on Python 3.9.6 before implementation

- `python3 -B -m unittest discover -s tests -p 'test_fixtures.py' -v` checks hashes, counts, spans and evidence. Both tests passed.
- `python3 -B -m unittest discover -s tests -v` also loads five checker tests and two CLI tests. Both application classes stopped at setup because checker.py and cli.py do not exist yet. No predictions were scored.

## Engine checkpoint

The Python function is implemented. See the [engine log](ENGINE.md#implementation-log--checkerpy-v1) for D21–D24, failed checks and limitations. The engine uses extract_claims for both inputs. Candidate selection is inside assess_claim and opposite checks explicit incompatibility. At this checkpoint the CLI was pending.

## CLI checkpoint

Run `python3 cli.py --demo` from the repository root. For custom files use `python3 cli.py --reference policy.txt --answer reply.txt`. Add `--json` for structured output or run `python3 cli.py --help` for examples.

| Decision | Why | Verification in tests/test_checker.py |
|---|---|---|
| D25 · Adopted | Validate the mode before opening files. This keeps a missing argument (exit 2) distinct from an unreadable file (exit 1). An unsupported verdict is a successful evaluation (exit 0). | test_help_and_incomplete_modes, test_errors, test_modes |
| D26 · Adopted | Resolve examples beside cli.py and user paths from the caller’s directory. Accept UTF-8 with or without a byte order mark so the first word compares correctly. | test_modes runs outside the repository. test_utf8_and_evidence checks the original currency symbol. |
| D27 · Adopted | Build all reports before printing. This uses memory proportional to the batch but prevents partial JSON for invalid input. Both renderers consume the same engine results. Demo cases require only id, reference and answer. | test_demo_ignores_labels_and_rejects_partial_data uses a temporary copy and a malformed second case. |

Before implementation, ten tests passed and CLI setup stopped with FileNotFoundError because cli.py was missing. The first implementation passed the existing CLI tests. Three additional methods passed in staging. Run `python3 -B -m unittest discover -s tests -v` for the full suite. CLI and fixture checks do not contribute to evaluation scores.

Full repository run after installation passed all 15 methods (8 engine, 5 CLI, 2 fixture integrity). No challenge predictions were generated.

## Development evaluation checkpoint

D17 is now implemented. See [results](EVALUATION.md) and the [frozen protocol](evaluation/PROTOCOL.md).

| Decision | Reason | Check |
|---|---|---|
| D28 · Adopted | Pin the runner to examples.json. Keep the control independent of checker.py normalization to prevent later engine changes from changing the baseline. | test_baseline checks sentence boundaries and first-match evidence. |
| D29 · Adopted | Score the same pre-segmented claims first, then evaluate whole replies separately. Count a merged reply as an extraction failure. Stop on malformed isolated predictions. | test_false_approval_and_bad_split and test_invalid_prediction_stops_run |
| D30 · Adopted | Derive rates from the confusion matrix, display undefined rates as N/A and retain predictions in JSON for review. | test_zero_denominator and manual comparison with the JSON output |

The first test run stopped with ModuleNotFoundError before evaluate.py existed. All four evaluator tests passed after implementation. The first development comparison completed without scoring errors. The baseline missed two verdicts and three evidence selections. No challenge cases were loaded by the runner.

## Batch text files

Run `python3 cli.py --batch --reference samples/policies.txt --answer samples/replies.txt`. Append `--json` for an array in answer order. Each report carries the answer ID.

- D31. Reserve lines beginning with `@@` after optional indentation. Start each answer with `@@ order-1` on its own line. IDs are case-sensitive and accept letters, digits, dots, underscores and hyphens. Blank lines and multiple sentences belong to the same record. Guessing boundaries from blank lines could split paragraphs. Ordinary unmarked files still count as one document each in single mode.
- D32. An unmarked reference is shared across answers. Marked references must match the answer IDs exactly. Pair by ID so reordering cannot leak evidence. Reject duplicate, missing, malformed and empty records before producing output. Single mode rejects marked files to prevent accidental pooling.
- D33. Keep batch orchestration in cli.py. Each pair gets its own check_answer call. The engine and scoring protocol stay unchanged.

Before implementation test_batch_id_isolation failed with exit 2 because --batch was unknown. After implementation all 16 engine and CLI tests passed, including reversed record order, shared policy and malformed input. The samples deliberately reverse order. The same claim should be contradicted for order-2 and supported for order-1.

## Local web interface

Run `python3 web.py` in the repository root and open http://127.0.0.1:8765. Stop with Ctrl+C. The mixed example runs on load. Paste text or select UTF-8 files, choose Batch mode for @@ headers, then check claims and download JSON.

- D34. Use a standard-library WSGI server and a single HTML page to preserve zero-install startup. Streamlit was unavailable. The server binds to loopback for local review. Public hosting needs a production WSGI server and separate deployment.
- D35. Both interfaces call cli.text_reports so record validation, IDs and verdicts stay consistent. The examples endpoint omits labels. See tests/test_web.py.
- D36. Read files in the browser, send text to the local server and keep results in memory. Limit the combined JSON request to 24,000 bytes for small demos. Edits invalidate results and stale responses. The first sandbox launch blocked the local port, so testing required local server permission.

## First visit

D37. A three-step native dialog introduces inputs, verdicts and batch mode. Store only the value `seen` under `claimcheck.tour.v1` in localStorage when the tour first opens. This keeps reloads, Skip and Escape from reopening it. Quick tour replays without changing inputs. The flag is per browser origin. Clearing site data or blocking storage can make the tour appear again.

## Public demo

[Open ClaimCheck](https://claimcheck-id8nxt.faithfulibis32.chatgpt.site/)

D38. The public Sites deployment uses Pyodide 314.0.8 from jsDelivr to run the same checker.py and cli.text_reports in the browser. The first load downloads Python. Inputs stay in the browser during evaluation. The static build includes the seven demonstration inputs without expected labels. Local web.py remains available without external packages.

D39. Run `python3 build_demo.py .` from the repository root to generate dist/index.html for static hosting. The deployed copy is a snapshot. Rebuild and republish after changes. Verified the public opening tour and mixed case with one verdict of each type.

## D40 · Preserve first held-out results

The first challenge run used the frozen evaluate.evaluate function directly. Keep evaluate.py scoped to development by default. The saved predictions, two classification failures and follow-up tests are described in [the evaluation report](EVALUATION.md). Changes motivated by H01 or H05 turn those cases into regression checks. Keep the original scores separate.

## V2 checkpoint

D41–D43 are recorded in [the engine log](ENGINE.md). V1 is preserved at ad484cd. The public function and report schema are unchanged. The [V2 comparison](EVALUATION.md#v2-regression-review) uses the former holdout for regression only. Static deployments require rebuilding to include the new engine.
