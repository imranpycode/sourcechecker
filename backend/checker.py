"""Conservative, deterministic reference checking. No network or storage access."""
import re
from collections import Counter
from decimal import Decimal, InvalidOperation

VERSION = "rules-v1"
VERDICTS = ("supported", "partially_supported", "not_supported", "contradicted")
STOP_WORDS = set("a an the is are was were be been being to of for in on at and or but it its this that with as by from has have had does do did not no can will would should could there their they you your we our i am".split())
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def without_not(text):
    return re.sub(r"\s+", " ", re.sub(r"\bnot\b", "", text)).strip()


class ReferenceIndex:
    """Prepare source sentences once instead of rescanning them for every claim."""
    def __init__(self, source_sentences):
        self.exact = {}
        self.numeric = {}
        self.negation = {}
        self.words = set()
        for original in source_sentences:
            normalized = normalize(original)
            if normalized in self.exact:
                continue
            self.exact[normalized] = original
            self.numeric.setdefault(NUMBER.sub("#", normalized), []).append(normalized)
            self.negation.setdefault(without_not(normalized), []).append(normalized)
            self.words.update(content_words(original))

    def conflicts_for(self, normalized):
        candidates = dict.fromkeys(self.numeric.get(NUMBER.sub("#", normalized), []) + self.negation.get(without_not(normalized), []))
        return [(self.exact[candidate], reason) for candidate in candidates
                if (reason := contradiction(normalized, candidate))]


def normalize(text):
    text = text.casefold().replace("’", "'")
    text = re.sub(r"\bcan't\b", "cannot", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"n't\b", " not", text)
    return re.sub(r"\s+", " ", text).strip().rstrip(".!? ")


def sentences(text):
    """Split at newlines/ending punctuation; keep common abbreviations and decimals."""
    protected = re.sub(r"\b(?:Mr|Mrs|Ms|Dr|Prof|St|e\.g|i\.e)\.",
                       lambda m: m[0].replace(".", "\uE000"), text, flags=re.I)
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\uE000", protected)
    parts = re.split(r"(?<=[.!?])\s+|\n+", protected)
    return [part.replace("\uE000", ".").strip() for part in parts if re.search(r"\w", part)]


def content_words(text):
    return set(re.findall(r"\b[\w]+\b", normalize(text))) - STOP_WORDS


def validate_text(text, field, maximum):
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{field} must contain text.")
    if len(text) > maximum:
        raise ValueError(f"{field} must be at most {maximum:,} characters.")
    if not sentences(text):
        raise ValueError(f"{field} must contain at least one word or number.")


def validate_facts(facts):
    if facts is None:
        return []
    if not isinstance(facts, list) or len(facts) > 20:
        raise ValueError("Provide at most 20 required facts as a list.")
    unique = []
    seen = set()
    for fact in facts:
        validate_text(fact, "Each required fact", 500)
        if normalize(fact) not in seen:
            unique.append(fact.strip())
            seen.add(normalize(fact))
    return unique


def contradiction(left, right):
    """Only flag narrow same-wording conflicts, not arbitrary semantic differences."""
    if left == right:
        return None
    # Exactly one inserted 'not', with otherwise identical wording.
    if without_not(left) == without_not(right) and (bool(re.search(r"\bnot\b", left)) != bool(re.search(r"\bnot\b", right))):
        return "The same statement appears with opposite negation."
    # A scalar comparison only: lower/upper bounds can both be true.
    if re.search(r"\b(at least|at most|over|under|more|less|up to|about|around|between)\b", left + " " + right):
        return None
    nums_left, nums_right = NUMBER.findall(left), NUMBER.findall(right)
    if nums_left and nums_right and NUMBER.sub("#", left) == NUMBER.sub("#", right):
        try:
            different = [Decimal(n.replace(",", "")) for n in nums_left] != [Decimal(n.replace(",", "")) for n in nums_right]
        except InvalidOperation:
            return None
        if different:
            return "The same statement gives different numbers. Review the conflicting values."
    return None


def evaluate(claim, reference_sentences):
    normalized = normalize(claim)
    index = reference_sentences if isinstance(reference_sentences, ReferenceIndex) else ReferenceIndex(reference_sentences)
    matches = [index.exact[normalized]] if normalized in index.exact else []
    conflicts = index.conflicts_for(normalized)
    if matches and conflicts:
        return {"verdict": "not_supported", "evidence_text": "\n".join([matches[0], conflicts[0][0]]),
                "reason": "The reference contains both matching and conflicting statements; human review is needed.", "off_topic": False}
    if matches:
        return {"verdict": "supported", "evidence_text": matches[0],
                "reason": "This sentence directly matches the reference after capitalization and spacing are normalized.", "off_topic": False}
    if conflicts:
        return {"verdict": "contradicted", "evidence_text": conflicts[0][0],
                "reason": conflicts[0][1], "off_topic": False}
    # A narrow prefix rule, not generic token overlap or arbitrary 'and' splitting.
    for conjunction in re.finditer(r" and ", normalized):
        prefix = normalized[:conjunction.start()]
        if prefix in index.exact and not index.conflicts_for(prefix):
            original = index.exact[prefix]
            extra = normalized[conjunction.end():]
            return {"verdict": "partially_supported", "evidence_text": original,
                    "reason": f'The opening statement matches the reference. The addition “{extra}” is not verified by this rule.', "off_topic": False}
    words = content_words(claim)
    off_topic = bool(words) and not bool(words & index.words)
    return {"verdict": "not_supported", "evidence_text": None, "off_topic": off_topic,
            "reason": ("No meaningful words overlap with the reference. This may be off topic; the topic flag is only a heuristic."
                       if off_topic else "No direct support was established by the rules. Similar wording or a paraphrase may need human review.")}


def summarize(claims):
    counts = Counter(claim["verdict"] for claim in claims)
    return {"total": len(claims), **{verdict: counts[verdict] for verdict in VERDICTS},
            "off_topic": sum(bool(claim.get("off_topic")) for claim in claims)}


def check_answer(reference_text, answer_text, required_facts=None):
    validate_text(reference_text, "Reference", 50_000)
    validate_text(answer_text, "Answer", 10_000)
    facts = validate_facts(required_facts)
    source = ReferenceIndex(sentences(reference_text))
    answer = sentences(answer_text)
    answer_index = ReferenceIndex(answer)
    claims = [{"claim_order": i, "claim_text": claim, **evaluate(claim, source)}
              for i, claim in enumerate(answer, 1)]
    coverage = []
    for fact in facts:
        in_reference = evaluate(fact, source)
        in_answer = evaluate(fact, answer_index)
        if in_reference["verdict"] != "supported":
            status, reason = "uncertain", "This required fact is not directly established by the reference. Check its wording or the source."
        elif in_answer["verdict"] == "supported":
            status, reason = "covered", "The required fact appears as a matching sentence in the answer."
        elif in_answer["verdict"] == "contradicted":
            status, reason = "missing", "The answer gives a conflicting statement instead of this required fact."
        elif not (content_words(fact) & answer_index.words):
            status, reason = "missing", "No matching statement or meaningful vocabulary for this fact was found in the answer."
        else:
            status, reason = "uncertain", "Related wording exists, but the rules cannot confirm coverage. Review it manually."
        coverage.append({"fact_text": fact, "status": status, "reason": reason})
    return {"checker_version": VERSION, "summary": summarize(claims), "claims": claims, "fact_checks": coverage}
