# How ClaimCheck will evaluate a reply

Engine v1 implemented. See the implementation log below. See [architecture](ARCHITECTURE.md) for the CLI contract and [evaluation report](EVALUATION.md) for the scoring plan.

## Follow one claim

Policy — “Returns take 2 business days. Refund processing takes 5 business days.”

Reply — “Refund processing takes 2 business days and return shipping is free.”

1. Separate the two assertions because each side has its own subject and predicate. Preserve their original spans.
2. For the first claim, retrieve the refund sentence using “refund processing”. The number 2 in the returns sentence describes another process.
3. Compare fixed durations for the same process. Both use business days. The policy says 5 and the reply says 2. Return **contradicted** and quote the refund sentence.
4. The second assertion concerns a shipping fee. Neither sentence addresses it. Return **unsupported** with null evidence and explain that the fee is unspecified.

Change the refund sentence to 2 business days and only the first verdict should change. This checks whether evidence drives the result.

## Decision record

Original design decisions. The implementation log records verification status.

| ID | Choice and reason | Cost or alternative | Check |
|---|---|---|---|
| D12 | Split on sentence boundaries and joiners only when both sides contain independent assertions. Preserve decimals and attached conditions. | Some shared-subject clauses stay together. Splitting every “and” loses restrictions. | Compare “unused and sealed” with the compound example. |
| D13 | Keep raw text for quotations. Compare case-folded words with normalized whitespace and terminal punctuation. Retain negation, quantities, units, scope and modality. | Fewer paraphrases match than with aggressive word removal. | “May” and “will” must remain distinct. |
| D14 | Inspect every policy sentence for short documents. Use shared topic words to prioritize review, exclude numbers and units as sole anchors, and require matching subject and property for a decisive verdict. | More comparisons than taking the top match. Avoids overlooking conflicting clauses. | Reverse policy order and add an unrelated matching number. |
| D15 | Start with complete normalized matches and narrow patterns for fixed durations and explicit polarity. Compare all remaining terms after isolating the value or negation. | Low recall on unfamiliar phrasing. Broad synonyms can erase distinctions. | Compare exact durations, bounds, units and gift-card eligibility. |
| D16 | Treat unresolved scope, extra promises and conflicting policy statements as unsupported. Give a specific reason. | This label includes both absent evidence and uncertainty. Track these reasons separately in error analysis. | Add “only”, remove a condition, or introduce conflicting clauses. |
| D17 | Use a normalized exact-match baseline and score extraction and classification separately. | Requires a second evaluation pass but exposes errors hidden by a single accuracy score. | Verify an unsplit compound reply fails the full-reply check even if isolated claims pass. |

## Decision order for one claim

| First applicable condition | Verdict | Evidence |
|---|---|---|
| No relevant policy property | Unsupported | Null |
| Applicable clauses disagree or their scope cannot be reconciled | Unsupported | Quote a relevant clause and mention the conflict in the reason. The single-excerpt format is a limitation. |
| A full normalized match or explicitly recognized equivalent covers the entire assertion | Supported | Matching policy sentence |
| Same subject, property, conditions and units with incompatible fixed values, or a directly opposite assertion | Contradicted | Opposing sentence |
| Anything else | Unsupported | Closest relevant excerpt if available, otherwise null |

Use document order only to break ties between equally valid excerpts. No numerical confidence score. A word-overlap percentage has no demonstrated relationship to the probability that a claim is true.

## Boundary examples

| Policy | Reply | Expected judgment |
|---|---|---|
| Refunds take 5 days. | Refunds take 2 days. | Contradicted under the fixed-duration convention. |
| Refunds arrive within 5 days. | Refunds arrive within 2 days. | Unsupported. The stronger guarantee is unproven. |
| Unused items qualify. | All items qualify. | Unsupported. The policy leaves other items unspecified. |
| Only unused items qualify. | Used items qualify. | Contradicted. This requires recognizing exclusion and opposite conditions. Record a miss if v1 cannot do so. |
| Returns are free. Returns are not free. | Returns are free. | Unsupported. Resolve the conflict before accepting an exact match. |

These examples are development material. Keep them out of the unseen challenge set.

## Implementation log | checker.py v1

Run from the repository root with `python3 -B -m unittest discover -s tests -p test_checker.py -k CheckerTests -v`. This selects engine tests only. The challenge set is excluded.

| Stage | Observation | Change and verification |
|---|---|---|
| Before code | Setup failed with ModuleNotFoundError. | Added the public function with input validation and normalized sentence equality. |
| Exact matching | Eight subtest failures across five methods. The first exact match hid an opposing statement. Compound extraction, contradiction and partial evidence also failed. | D21. Split simple independent clauses and collect all comparable statements before deciding. Preserve restricted clauses. Check negation by removing one explicit “not” after an auxiliary and requiring equality. Compare fixed durations only with identical surrounding wording and units. |
| First comparison pass | Two failures for the same shipping claim, once alone and once in a reply. The verdict was correct but “return” retrieved a return window. | D22. Require two shared non-generic words for multi-keyword claims, or the single keyword for a one-keyword claim. Exact matches bypass the filter. This development heuristic may discard useful evidence for short paraphrases. See test_unrelated_evidence. |
| Additional probe | A policy said both 3 and 4 days. The engine contradicted a claim of 2 days using the first excerpt. | D23. Abstain when distinct opposing excerpts compete, or support and opposition coexist. Test both orders in test_conflicting_durations_in_either_order. |
| Final development run | Eight engine test methods passed. | D24. Keep three new regression methods outside the frozen score denominators. They cover conflicting durations, unrelated evidence, joined conditions and units. |

D12–D16 are implemented as narrow heuristics. D17 still needs the formal baseline comparison. No synonym inference, unit conversion or general logical entailment is implemented. Scope markers block some valid comparisons. Evidence ranking can miss paraphrases and the engine cannot reliably resolve conflicting meanings expressed in different words.

## V2 | Fixed numerical facts

D41. A single fixed amount is represented as a property phrase, unit key, Decimal value and original normalized amount for the explanation. Match the complete phrase including the subject and verb. For example, “locker hire costs” and “a towel costs” are separate properties even when amounts match. An exact property and unit match also qualifies a candidate when generic keyword overlap is low.

D42. Compare like units only. Recognize selected singular/plural forms and currency aliases such as € and euros. Keep $ distinct from USD because the symbol alone is ambiguous. No conversions, exchange rates or multi-price range inference. Common qualifiers such as “usually” or “within” block fixed-value comparisons. Exact normalized wording can still support a qualified statement. Count statements such as “a pack includes 4 tokens” are treated as fixed totals, which can be too strong for non-exhaustive lists.

D43. When the subject, property and unit agree, equal values support the claim and unequal values contradict it. Group opposing values by normalized property, unit and value before deciding whether the policy itself is inconsistent. Verbatim evidence remains separate from the normalized explanation. Explain changed units, weekday scope, universal claims and direct negation where recognized.

### Failure log

- Before implementation, five new test methods exposed 12 V1 failures including unsupported price changes, singular/plural mismatches and an incorrect contradiction for “usually takes”. This count includes subtests and explanation assertions.
- The first V2 pass passed 30 tests, but an additional probe found that €8 and 8 euros produced a false policy conflict against €5. D43 fixes this. See test_equivalent_evidence_is_not_a_conflict. Added a separate test for incomparable currencies and membership conditions.
- Final suite passed 32 methods. H01 still fails because word order and grammatical voice change. The parser requires a narrow verb pattern and one trailing unit or leading currency symbol. Unrecognized qualifiers and ambiguous units can still mislead it. This is not general semantic inference.
