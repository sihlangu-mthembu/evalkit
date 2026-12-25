"""Learn the weights in evidence.py from people's marks on real answers.

python scripts/fit.py QA-EVAL        needs: pip install scikit-learn
Uses only the Natural Questions part. The TriviaQA part is kept for testing (real/PLAN.md).
"""

import json
import pathlib
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import evidence  # noqa: E402

SYSTEMS = ("fid", "gpt35", "chatgpt", "gpt4", "newbing")


def main(data: str) -> None:
    rows = json.loads(pathlib.Path(data, "EVOUNA", "NQ.json").read_text(encoding="utf-8"))
    x, y, which = [], [], []
    for k, q in enumerate(q for q in rows if not q["improper"]):
        for s in SYSTEMS:
            if q[f"judge_{s}"] is not None:
                x.append(evidence.best(q["question"], q["golden_answer"].split("/"), q[f"answer_{s}"] or "")[1])
                y.append(q[f"judge_{s}"])
                which.append(k)
    names = sorted({k for f in x for k in f})
    a, b, g = np.array([[f.get(n, 0.0) for n in names] for f in x]), np.array(y).astype(int), np.array(which)
    p = cross_val_predict(LogisticRegression(max_iter=5000), a, b, groups=g, cv=GroupKFold(5), method="predict_proba")[:, 1]
    right, wrong = p >= evidence.RIGHT, p <= evidence.WRONG
    settled = right | wrong
    print(f"{len(b):,} answers. On questions it hadn't seen: settled {settled.mean():.1%}, people agree with {(right == (b == 1))[settled].mean():.1%} of those")
    m = LogisticRegression(max_iter=5000).fit(a, b)
    print("WEIGHTS =", {n: round(float(c), 3) for n, c in zip(names, m.coef_[0])})
    print("START =", round(float(m.intercept_[0]), 3))


if __name__ == "__main__":
    main(sys.argv[1])
