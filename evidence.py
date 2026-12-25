"""How well does an answer fit the accepted one? Clues, each a number between 0 and 1.

Exact matching fails real answers: "Cornett family" for "The Cornett family", "Daren Kagasoff" for "Daren Maxwell
Kagasoff", "Matthew 6 and Luke 11" for "the Gospel of Luke". These clues measure how much of the accepted answer is there,
ignoring what the question already said. No packages needed.
"""

from __future__ import annotations

import math
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

STOP = frozenset("""a an the of in on at to for and or by with from as is was were are be been it its his her their he she they them this that these those which who
whom what when where how why did do does has have had not no into over under than then there here also about after before during between s t mr mrs ms dr sir
name called known""".split())
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
WORDS |= {"thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90", "hundred": "100", "first": "1", "second": "2", "third": "3",
          "fourth": "4", "fifth": "5", "sixth": "6", "seventh": "7", "eighth": "8", "ninth": "9", "tenth": "10", "once": "1", "twice": "2", "ii": "2", "iii": "3", "iv": "4", "vi": "6", "vii": "7", "viii": "8"}


@lru_cache(maxsize=4096)
def clean(text: str) -> str:
    """Undo what copying from a chat window does: footnote numbers stuck to words, and words stuck to each other."""
    text = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", " ", text)
    text = re.sub(r"[‐-―−/]", " - ", text).replace("’", "'")                          # 1665–1666 is two years
    text = re.sub(r"(?<=[a-z])(?=(?:1\d|20)\d{2,4}\b)", " ", text)                    # in1926
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", text)                            # genusHaliaeetus
    text = re.sub(r"(?<=[a-z])(?=\d{1,2}(?:[.,;)]|\s|$))(?<!\bv)", " # ", text)      # McCormick1.
    text = re.sub(r"\b((?:1[0-9]|20)\d{2})\d{1,2}(?=[.,;)]|\s|$)", r"\1", text)      # 19661.
    text = re.sub(r"(?<=\d)(?=[a-z]{3,})", " ", text)                                # 2022from
    text = re.sub(r"# \d{1,2}", " ", text)
    return text


def stem(w: str) -> str:
    for end, new in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("ed", ""), ("es", ""), ("s", ""), ("ly", "")):
        if w.endswith(end) and len(w) - len(end) >= 3 and not w.endswith("ss"):
            return w[: -len(end)] + new
    return w


@lru_cache(maxsize=8192)
def tokens(text: str) -> tuple[str, ...]:
    t = clean(text).lower().replace("&", " and ")
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    t = re.sub(r"(\d+)(?:st|nd|rd|th)\b", r"\1", t)
    t = re.sub(r"\b([a-z])\.(?=\s?[a-z]\b)", r"\1", t).replace("'s ", " ")
    out = [WORDS.get(w, w) for w in re.findall(r"\d+(?:\.\d+)?|[a-z]+", t)]
    return tuple(w if w[0].isdigit() else stem(w) for w in out)


@lru_cache(maxsize=8192)
def dates(text: str) -> tuple[tuple[int, int, int], ...]:
    """(year, month, day), 0 where the text doesn't say."""
    t = clean(text).lower()
    out: list[tuple[int, int, int]] = []

    def take(pattern: str, order: str) -> None:
        nonlocal t
        for m in re.finditer(pattern, t):
            g = dict(zip(order, m.groups()))
            out.append((int(g.get("y") or 0), MONTHS[g["m"][:3]] if not g["m"].isdigit() else int(g["m"]), int(g.get("d") or 0)))
        t = re.sub(pattern, " ", t)
    take(rf"\b({MONTH})\.? (\d{{1,2}})(?:st|nd|rd|th)?(?!\d),?(?: (\d{{4}})\b)?", "mdy")
    take(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?(?: of)? ({MONTH})\b\.?,?(?: (\d{{4}})\b)?", "dmy")
    take(rf"\b({MONTH})\.?,? (\d{{4}})\b", "my")
    take(r"\b(\d{4})-(\d{2})-(\d{2})\b", "ymd")
    out += [(int(y), 0, 0) for y in re.findall(r"\b(1[0-9]\d{2}|20\d{2})s?\b", t)]
    return tuple(out)


def numbers(text: str) -> set[str]:
    return {t for t in tokens(text) if t[0].isdigit()}


_FIND = r"(?:find|determine|confirm|locate|verify|identify|answer|provide|give|say|access|tell|establish|predict)"
ABSTAIN = [re.compile(p) for p in (
    rf"\b(?:could ?n[o']?t|could not|can ?not|can't|unable to|not able to)(?: \w+ly)? {_FIND}\b",
    r"\b(?:is|are|was|were) not (?:\w+ly )?(?:specified|available|known|recorded|stated|mentioned)\b", r"\bno (?:reliable |specific |definitive |further )?information\b",
    r"\bnot publicly available\b", r"\b(?:i|we) (?:do not|don't|dont) (?:know|have)\b", r"\bnone of the sources\b", r"\bthere (?:is|are) no (?:\w+ )?(?:record|answer|evidence|data|details)s?\b")]


def abstained(text: str) -> bool:
    t = (text or "").lower().replace("’", "'")
    t = re.sub(r"\bas an ai\b[^.]*\.\s*(?=however|but|\w)|\bi (?:do not|don't) have (?:personal|access to real)[^.]*\.\s*(?=however)", "", t)     # a preface, then an answer
    return any(p.search(t) for p in ABSTAIN)


def is_name(gold: str) -> bool:
    ws = [w for w in re.findall(r"[^\s,/]+", gold) if w.lower() not in STOP]
    return 2 <= len(ws) <= 6 and all(w[0].isupper() for w in ws) and not re.search(r"\d", gold)


def other_first(gold: str, answer: str) -> bool:
    """Venus Williams for Serena Williams: the surname is there, always behind somebody else's first name."""
    *firsts, last = [w for w in re.findall(r"[A-Za-z'-]+", clean(gold)) if w.lower() not in STOP]
    before = re.findall(rf"(?:([A-Z][A-Za-z'-]{{2,}})\.? )?(?:[A-Z]\.? ?)*\b{re.escape(last)}\b", clean(answer))
    known = [stem(w.lower()) for w in firsts]
    return bool(before) and all(b and b.lower() not in STOP and not any(alike(stem(b.lower()), k) or k[0] == b[0].lower() for k in known) for b in before)


@lru_cache(maxsize=65536)
def alike(a: str, b: str) -> bool:
    """The same word spelled a little differently: Haliaeetus, Haliaetus."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or a[0].isdigit() or b[0].isdigit() or abs(len(a) - len(b)) > 3:
        return False
    if len(a) >= 5 and len(b) >= 5 and (a.startswith(b[:5]) and (a.startswith(b) or b.startswith(a))):
        return True
    return a[0] == b[0] and SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.84


def clues(question: str, gold: str, answer: str) -> dict[str, float]:
    asked = set(tokens(question))
    want = [w for w in tokens(gold) if w not in STOP] or list(tokens(gold)) or [gold.strip().lower()]      # Ω, 東京, or a bare symbol
    said = tokens(answer)
    have = set(said) | ({want[0]} if not tokens(gold) and want[0] in answer.lower() else set())
    new = [w for w in want if w not in asked]                                         # what the question didn't already say
    key = new or want

    def found(w: str) -> bool:
        return w in have or any(alike(w, x) for x in have if x[0] == w[0])
    hit = {w: found(w) for w in set(want)}
    share = sum(hit[w] for w in key) / len(key) if key else 0.0
    said_new = [w for w in said if w not in STOP and w not in asked]
    back = sum(any(alike(w, x) for x in want) for w in said_new) / len(said_new) if said_new else 0.0
    f: dict[str, float] = {"share": share, "all": float(share == 1), "none": float(share == 0), "back": back, "short": float(len(said_new) <= 6),
                           "long gold": min(len(key), 10) / 10, "echo": float(not new)}
    flat, target = " ".join(w for w in said if w not in STOP), " ".join(want)
    f["phrase"] = float(bool(target) and f" {target} " in f" {flat} ")
    said_text = " " + re.sub(r"[^a-z0-9]+", " ", clean(answer).lower().replace("n't", " not")) + " "
    first = " ".join(re.findall(r"[a-z0-9]+", clean(gold).lower())[:2])
    f["denied"] = float(bool(first) and re.search(rf" (?:not|nor|never|rather than|instead of|unlike) (?:the |a |an |in |by |on )?{re.escape(first)} ", said_text) is not None)
    f["no answer"] = float(abstained(answer))
    # people: the surname carries it
    f["name"] = float(is_name(gold))
    f["surname"] = float(bool(f["name"]) and hit.get(want[-1], False))
    f["another first name"] = float(bool(f["surname"]) and share < 1 and other_first(gold, answer))
    f["first name only"] = float(bool(f["name"]) and share > 0 and not f["surname"])
    # numbers and dates: near isn't good enough
    n_gold, n_said = numbers(gold), numbers(answer)
    d_gold, d_said = dates(gold), dates(answer)
    f["number"] = float(bool(n_gold) and not d_gold)
    f["number there"] = float(f["number"] and n_gold <= n_said)
    f["other number"] = float(f["number"] and not n_gold <= n_said and bool(n_said - asked))
    f["date"] = float(bool(d_gold))
    if d_gold:
        g = max(d_gold, key=lambda d: sum(map(bool, d)))
        same = [d for d in d_said if all(not x or not y or x == y for x, y in zip(g, d))]
        full = [d for d in same if all(not x or y for x, y in zip(g, d))]
        f["date there"] = float(bool(full))
        f["date partly"] = float(bool(same) and not full)
        f["other date"] = float(bool(d_said) and not same)
        f["date first"] = float(bool(full) and bool(d_said) and d_said[0] in full)
    return f


# How much each clue counts. Learned from people's marks on 15,099 real answers to other questions than the ones it was
# tested on (scripts/fit.py). Added up, they give the chance that a person would call the answer right.
WEIGHTS = {
    "back": 2.368,
    "another first name": -1.996,
    "surname": 1.858,
    "date partly": 1.578,
    "name": -1.514,
    "share": 1.505,
    "phrase": 1.482,
    "no answer": -1.462,
    "number there": 1.087,
    "other date": -0.97,
    "date": -0.833,
    "first name only": 0.741,
    "none": -0.702,
    "other number": -0.645,
    "date first": 0.582,
    "short": -0.524,
    "all": 0.492,
    "number": -0.41,
    "date there": 0.362,
    "echo": -0.307,
    "long gold": -0.302,
    "denied": 0.034,
}
START = -0.073
RIGHT, WRONG = 0.80, 0.20        # at or above: right. At or below: wrong. Between them a person looks


def chance(f: dict[str, float]) -> float:
    return 1 / (1 + math.exp(-START - sum(WEIGHTS.get(k, 0.0) * v for k, v in f.items())))


def best(question: str, golds: list[str], answer: str) -> tuple[float, dict[str, float], str]:
    """The accepted answer this one fits best: the chance that it's right, the clues, and which one it was."""
    found = [(clues(question, g, answer), g) for g in golds if g and g.strip()]
    if not found:
        return 0.0, {}, ""
    f, g = max(found, key=lambda x: (x[0].get("date there", 0), x[0]["phrase"], x[0]["share"], x[0]["back"]))
    return chance(f), f, g


def why(f: dict[str, float]) -> str:
    """The clues in words, for the person who has to decide."""
    if not f:
        return "nothing to compare with"
    out = ["the accepted answer is there word for word" if f["phrase"] else "every key word is there" if f["all"] else
           "none of the key words are there" if f["none"] else f"{f['share']:.0%} of the key words are there"]
    for k, text in (("denied", "it seems to say the accepted answer is NOT the answer"), ("no answer", "it says it couldn't find something"),
                    ("first name only", "the surname is missing"), ("another first name", "the surname matches but the first name is someone else's"), ("date partly", "the date is less exact"), ("other date", "it gives another date"),
                    ("other number", "it gives another number"), ("echo", "the accepted answer only repeats words from the question")):
        if f.get(k):
            out.append(text)
    return "; ".join(out)
