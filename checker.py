"""Conservative policy checks for short English support replies."""
import re
from decimal import Decimal


def normalize(text):
    return " ".join(text.casefold().split()).rstrip(".!?")


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def check_answer(reference: str, answer: str) -> list[dict]:
    for name, value in (("reference", reference), ("answer", answer)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be nonempty text")

    policy = extract_claims(reference)
    return [assess_claim(claim, policy) for claim in extract_claims(answer)]


# Split only when both sides look like independent statements.
PREDICATE = re.compile(r"\S+\s+(?:is|are|can|must|will|takes?|costs?|contains?|includes?|weighs?|holds?|has|have|offers?|allows?|requires?)\b", re.I)
SCOPE = re.compile(r"\b(if|unless|when|provided|except|only|either|neither)\b", re.I)


def extract_claims(text):
    claims = []
    for sentence in sentences(text):
        parts = re.split(r",?\s+and\s+|;\s+", sentence, flags=re.I)
        if not SCOPE.search(sentence) and all(PREDICATE.search(p) for p in parts):
            claims.extend(p.strip() for p in parts)
        else:
            claims.append(sentence)
    return claims


# Ignore generic words only for ranking. Comparison retains all qualifiers.
GENERIC = set("a an the is are of for to in on at and or not all it be can will "
              "within business day days week weeks hour hours".split())


def topics(text):
    return set(re.findall(r"[^\W\d_]+", text)) - GENERIC


# One fixed amount with the same surrounding property can be compared directly.
AMOUNT = re.compile(
    r"(?P<property>.+? (?:takes?|lasts?|is|are|costs?|includes?|contains?|weighs?|holds?)) "
    r"(?:exactly )?(?P<amount>(?P<symbol>[€$£₹])?\s*(?P<number>\d+(?:\.\d+)?)"
    r"(?: (?P<unit>(?:business )?[a-z]+))?)"
)
QUALIFIER = re.compile(
    r"\b(?:usually|typically|normally|may|might|can|sometimes|often|not|average|"
    r"estimated|approximately|about|between|from|within|up to|at least|at most|"
    r"minimum|maximum|under|over|less than|more than|starting|around|roughly)\b"
)
CURRENCIES = {'€': 'eur', 'euro': 'eur', 'euros': 'eur', 'eur': 'eur',
              '£': 'gbp', 'gbp': 'gbp', '₹': 'inr', 'inr': 'inr', '$': '$'}
NEGATION = re.compile(r"(.+ (?:is|are|can|will|must)) not (.+)")


def fixed_amount(text):
    if SCOPE.search(text) or QUALIFIER.search(text):
        return None
    match = AMOUNT.fullmatch(text)
    if not match or bool(match['symbol']) == bool(match['unit']):
        return None
    unit = match['symbol'] or match['unit']
    # Avoid treating unrelated words as plurals, especially short unit codes.
    unit = CURRENCIES.get(unit, unit)
    unit = re.sub(r'\b(day|week|hour|minute|month|year|bottle|token|item|ticket|'
                  r'pen|piece|unit|seat|bag|dollar|rupee|kilogram|gram|liter)s$', r'\1', unit)
    return (match['property'], unit), Decimal(match['number']), match['amount']


def opposite(left, right):
    if SCOPE.search(left) or SCOPE.search(right):
        return None
    for negative, positive in ((left, right), (right, left)):
        match = NEGATION.fullmatch(negative)
        if match and " ".join(match.groups()) == positive:
            return f'The policy says “{right}”, reversing the claim’s meaning.'
    return None


def explain_gap(target, text):
    left, right = fixed_amount(target), fixed_amount(text)
    if left and right and left[0][0] == right[0][0] and left[0][1] != right[0][1]:
        return f'The policy gives {right[2]}. The checker cannot equate its unit with {left[2]}.'
    if QUALIFIER.search(text) or QUALIFIER.search(target):
        return f'The policy states “{text}”. Its limits do not establish “{target}”.'
    if 'weekdays' in text.split() and 'every day' in target:
        return 'The policy covers weekdays. It does not establish weekend coverage.'
    if target.startswith('all ') and not text.startswith('all '):
        return f'The policy states “{text}”. It does not establish the claim for all cases.'
    return 'The wording overlaps, but the checker could not verify the full claim.'


def assess_claim(claim, policy):
    def result(verdict, evidence, reason):
        return dict(claim=claim, verdict=verdict, evidence=evidence, reason=reason)

    target = normalize(claim)
    keywords = topics(target)
    amount = fixed_amount(target)
    candidates = []
    for excerpt in policy:
        text = normalize(excerpt)
        overlap = len(keywords & topics(text))
        # A single shared word in two multi-topic statements is weak evidence.
        other = fixed_amount(text) if amount else None
        comparable = bool(other and amount[0] == other[0])
        if comparable or text == target or overlap >= 2 or (overlap and len(keywords) == 1):
            candidates.append((overlap, excerpt, text, other if comparable else None))
    if not candidates:
        return result("unsupported", None, "No sufficiently close policy wording was found.")

    candidates.sort(key=lambda item: item[0], reverse=True)
    matches, conflicts = [], []
    for _, excerpt, text, other in candidates:
        if text == target:
            matches.append((excerpt, "The full claim matches the policy wording."))
        elif other:
            reason = f"The claim gives {amount[2]} and the policy gives {other[2]} for the same property."
            if amount[1] == other[1]:
                matches.append((excerpt, reason))
            else:
                conflicts.append((excerpt, reason))
        else:
            reason = opposite(target, text)
            if reason:
                conflicts.append((excerpt, reason))

    # Equivalent price spellings are one policy fact, even in separate excerpts.
    opposing_facts = set()
    for excerpt, _ in conflicts:
        text = normalize(excerpt)
        fact = fixed_amount(text)
        opposing_facts.add(fact[:2] if fact else text)
    if len(opposing_facts) > 1:
        return result("unsupported", conflicts[0][0],
                      "Several different policy statements oppose this claim. Check their consistency.")
    if matches and conflicts:
        return result("unsupported", matches[0][0],
                      f'The policy also states “{conflicts[0][0]}”. The statements conflict.')
    if matches:
        return result("supported", *matches[0])
    if conflicts:
        return result("contradicted", *conflicts[0])
    return result("unsupported", candidates[0][1],
                  explain_gap(target, candidates[0][2]))
