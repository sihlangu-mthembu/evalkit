"""Compare the scorer with people's marks on real answers. See real/PLAN.md. No model is called.

python scripts/real_answers.py QA-EVAL build|held [SHOW]      GATE_PATH=<folder of another version> scores that one
QA-EVAL is a clone of wangcunxiang/QA-Eval. SHOW prints that many random disagreements of each kind.
"""

import json
import os
import pathlib
import random
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.environ.get("GATE_PATH") or str(pathlib.Path(__file__).resolve().parents[1]))
from score import score_response  # noqa: E402

SYSTEMS = ("fid", "gpt35", "chatgpt", "gpt4", "newbing")


def pct(a: int, b: int) -> str:
    return f"{a / b:.1%} of {b:,}" if b else "none"


def verdict(q: dict, golden: str, answer: str) -> tuple[str, str, float]:
    first, *rest = golden.split("/")
    r = score_response({"question": q["question"], "answer": first, "accept": rest}, answer)
    label = r["label"]
    return ("right" if label == "correct" else "person" if label == "needs_person" else "wrong"), label + " " + " ".join(r["flags"]), r["points"]


def main(data: str, side: str, show: int = 0) -> None:
    rows = json.loads(pathlib.Path(data, "EVOUNA", "NQ.json" if side == "build" else "TQ.json").read_text(encoding="utf-8"))
    qs = [q for q in rows if not q["improper"]]
    c: Counter = Counter()
    by: dict[str, Counter] = defaultdict(Counter)
    ex: dict[tuple[str, str], list] = defaultdict(list)
    labels: Counter = Counter()
    start = time.perf_counter()
    got = [(q, s, *verdict(q, q["golden_answer"], q[f"answer_{s}"] or "")) for q in qs for s in SYSTEMS if q[f"judge_{s}"] is not None]
    spent = time.perf_counter() - start
    points = defaultdict(list)
    for q, s, v, why, pts in got:
        points[s].append(pts)
        people = "right" if q[f"judge_{s}"] else "wrong"
        c[people, v] += 1
        by[s][people, v] += 1
        labels[why.split()[0]] += 1
        if v != people:
            ex[people, v].append((q["question"], q["golden_answer"], q[f"answer_{s}"], why))
        if why.startswith("no_answer"):
            ex["no_answer", ""].append((q["question"], q["golden_answer"], q[f"answer_{s}"], people))
    n = sum(c.values())
    settled = n - c["right", "person"] - c["wrong", "person"]
    print(f"{side}: {len(qs):,} questions, {n:,} answers, {dict(labels)}")
    print("1. settled, and people agree:", pct(c["right", "right"] + c["wrong", "wrong"], settled))
    print("2. sent to a person:", pct(n - settled, n))
    print("3. right, but marked wrong:", pct(c["right", "wrong"], sum(v for (p, _), v in c.items() if p == "right")))
    print("4. wrong, but marked right:", pct(c["wrong", "right"], sum(v for (p, _), v in c.items() if p == "wrong")))
    score = {}
    for s in SYSTEMS:
        b = by[s]
        score[s] = ((b["right", "right"] + b["wrong", "right"]) / (sum(b.values()) - b["right", "person"] - b["wrong", "person"]),
                    sum(v for (p, _), v in b.items() if p == "right") / sum(b.values()))
    print("5. scorer against people:", ", ".join(f"{s} {a:.1%}/{p:.1%} ({(a - p) * 100:+.1f})" for s, (a, p) in score.items()))
    print("   counting doubtful answers at their chance of being right:", ", ".join(f"{s} {sum(points[s]) / len(points[s]):.1%} ({(sum(points[s]) / len(points[s]) - score[s][1]) * 100:+.1f})" for s in SYSTEMS))
    order = [sorted(SYSTEMS, key=lambda s: -score[s][k]) for k in (0, 1)]
    print("6. same order:", "yes" if order[0] == order[1] else "NO", order[0], order[1])
    rnd = random.Random(7)
    other = Counter(verdict(q, rnd.choice(qs)["golden_answer"], q[f"answer_{s}"] or "")[0] for q in qs for s in SYSTEMS)
    print("7. another question's answer, marked right:", pct(other["right"], other.total()), "| sent to a person", pct(other["person"], other.total()))
    print(f"8. time: {spent:.1f} s")
    for k in ex if show else ():
        print(f"\n-- people say {k[0]}, scorer says {k[1]} ({len(ex[k])})" if k[1] else f"\n-- labelled no_answer ({len(ex[k])})")
        for e in random.Random(5).sample(ex[k], min(show, len(ex[k]))):
            print("  ", e[0][:90], "| WANT:", e[1][:90], "| SAID:", " ".join((e[2] or "").split())[:260], "|", e[3][:60])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
