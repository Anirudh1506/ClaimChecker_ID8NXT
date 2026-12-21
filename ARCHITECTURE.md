# ClaimCheck design and decision log

**Status** Proposed before implementation. No code or test results yet.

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
