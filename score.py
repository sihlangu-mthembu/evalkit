"""Scoring logic for evalkit.

Compares one model response with a question's golden answer and returns a
label, a score and a list of flags. Pure Python, no dependencies.

Labels, checked in this order:
    correct    the golden answer (or an accepted alias) appears in the response
    no_answer  the model declined or said it could not find the answer
    distractor the model gave a known wrong answer listed for the question
    partial    a date question where only the correct year appears
    wrong      anything else
"""

import re
import unicodedata
from typing import Any

LABEL_POINTS = {"correct": 1.0, "partial": 0.5, "no_answer": 0.0, "distractor": 0.0, "wrong": 0.0}

MONTHS = {
    name: number
    for number, name in enumerate(
        ["january", "february", "march", "april", "may", "june", "july",
         "august", "september", "october", "november", "december"],
        start=1,
    )
}
MONTHS.update({
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
})
_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))

ABSTAIN_PATTERNS = [
    r"\bnot specified\b",
    r"\bcouldn'?t\b",
    r"\bcould not\b",
    r"\bunable to\b",
    r"\bno (?:reliable )?information\b",
    r"\bnot (?:publicly )?available\b",
    r"\bi don'?t know\b",
    r"\bnone of the sources\b",
    r"\bcannot (?:find|determine|confirm)\b",
]


def normalise(text: str) -> str:
    """Lower-case, fold accents, turn '&' into 'and' and strip punctuation."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_dates(text: str) -> set[tuple[int, int, int]]:
    """Return a set of (year, month, day) tuples found in the text.

    Handles '2 June 1943', 'June 2, 1943', '2nd June 1943' and '1943-06-02'.
    """
    lowered = text.lower()
    found = set()
    for day, month, year in re.findall(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_RE})\s*,?\s+(\d{{4}})\b", lowered
    ):
        found.add((int(year), MONTHS[month], int(day)))
    for month, day, year in re.findall(
        rf"\b({_MONTH_RE})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", lowered
    ):
        found.add((int(year), MONTHS[month], int(day)))
    for year, month, day in re.findall(r"\b(\d{4})-(\d{2})-(\d{2})\b", lowered):
        found.add((int(year), int(month), int(day)))
    return found


def extract_numbers(text: str) -> set[float]:
    """Return every number in the text as a float ('3,300' or '3 300' -> 3300.0, '-5.2' -> -5.2)."""
    numbers = set()
    for raw in re.findall(r"(?<![\w.])(?:-?(?:\d{1,3}(?:[ ,]\d{3})+|\d+)(?:\.\d+)?)", text):
        cleaned = raw.rstrip(", ").replace(",", "").replace(" ", "")
        try:
            numbers.add(float(cleaned))
        except ValueError:
            continue
    return numbers


def _parse_golden_date(value: str) -> tuple[int, int, int] | None:
    dates = extract_dates(value)
    return next(iter(dates)) if dates else None


def matches(response: str, target: str) -> bool:
    """True if `target` (a date, number or phrase) appears in `response`."""
    resp = response or ""
    tgt = target or ""
    target_date = _parse_golden_date(tgt)
    if target_date:
        return target_date in extract_dates(resp)
    plain = re.sub(r"^(?:ZAR|R|£|\$|€)\s*", "", tgt.strip(), flags=re.I).replace(",", "").replace(" ", "")
    if re.fullmatch(r"-?\d+(?:\.\d+)?", plain):
        return float(plain) in extract_numbers(resp)
    nt = normalise(tgt)
    if not nt:
        return False
    return f" {nt} " in f" {normalise(resp)} "


def abstained(response: str) -> bool:
    lowered = (response or "").lower()
    return any(re.search(pattern, lowered) for pattern in ABSTAIN_PATTERNS)


def score_response(question: dict[str, Any], response: str | None) -> dict[str, Any]:
    """Score one response. Returns {'label', 'points', 'flags'}."""
    resp = response or ""
    golden = [question["answer"], *question.get("accept", [])]
    distractors = question.get("distractors", [])

    flags = []
    hit_distractors = [d for d in distractors if matches(resp, d)]
    if hit_distractors:
        flags.append("mentions_distractor:" + "|".join(hit_distractors))
    if abstained(resp):
        flags.append("abstained")

    if any(matches(resp, g) for g in golden):
        label = "correct"
    elif "abstained" in flags:
        label = "no_answer"
    elif hit_distractors:
        label = "distractor"
    elif question.get("answer_type") == "date" and _year_only(question["answer"], resp):
        label = "partial"
    else:
        label = "wrong"
    return {"label": label, "points": LABEL_POINTS[label], "flags": flags}


def _year_only(golden_answer: str, response: str) -> bool:
    golden_date = _parse_golden_date(golden_answer)
    return golden_date is not None and float(golden_date[0]) in extract_numbers(response)
