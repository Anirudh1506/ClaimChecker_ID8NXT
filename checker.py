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
PREDICATE = re.compile(r"\S+\s+(?:is|are|can|must|will|takes?|costs?|has|have|offers?|allows?|requires?)\b", re.I)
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


DURATION = re.compile(
    r"(.+ (?:takes?|lasts?|is|are)) (\d+(?:\.\d+)?) ((?:business )?(?:days?|hours?|weeks?))"
)
NEGATION = re.compile(r"(.+ (?:is|are|can|will|must)) not (.+)")


def opposite(left, right):
    """Return an explanation only for directly comparable assertions."""
    if SCOPE.search(left) or SCOPE.search(right):
        return None
    for negative, positive in ((left, right), (right, left)):
        match = NEGATION.fullmatch(negative)
        if match and " ".join(match.groups()) == positive:
            return "The policy states the opposite of this claim."
    a, b = DURATION.fullmatch(left), DURATION.fullmatch(right)
    if a and b and a[1] == b[1] and a[3] == b[3]:
        if Decimal(a[2]) != Decimal(b[2]):
            return f"The claim says {a[2]} {a[3]}. The policy says {b[2]} {b[3]}."
    return None


def assess_claim(claim, policy):
    def result(verdict, evidence, reason):
        return dict(claim=claim, verdict=verdict, evidence=evidence, reason=reason)

    target = normalize(claim)
    keywords = topics(target)
    candidates = []
    for excerpt in policy:
        text = normalize(excerpt)
        overlap = len(keywords & topics(text))
        # A single shared word in two multi-topic statements is weak evidence.
        if text == target or overlap >= 2 or (overlap and len(keywords) == 1):
            candidates.append((overlap, excerpt, text))
    if not candidates:
        return result("unsupported", None, "No sufficiently close policy wording was found.")

    candidates.sort(key=lambda item: item[0], reverse=True)
    matches, conflicts = [], []
    for _, excerpt, text in candidates:
        if text == target:
            matches.append(excerpt)
        else:
            reason = opposite(target, text)
            if reason:
                conflicts.append((excerpt, reason))

    if len({normalize(item[0]) for item in conflicts}) > 1:
        return result("unsupported", conflicts[0][0],
                      "Several different policy statements oppose this claim. Check their consistency.")
    if matches and conflicts:
        return result("unsupported", matches[0],
                      f'The policy also states “{conflicts[0][0]}”. The statements conflict.')
    if matches:
        return result("supported", matches[0], "The full claim matches the policy wording.")
    if conflicts:
        return result("contradicted", *conflicts[0])
    return result("unsupported", candidates[0][1],
                  "The wording overlaps, but the full claim could not be verified.")
