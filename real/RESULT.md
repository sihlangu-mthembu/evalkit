# Result: does the scorer mark real answers the way people do

Run on the held-back side on 25 December 2026, with the code committed first (`16fd943`). The plan and its marks are in [PLAN.md](PLAN.md). An AI wrote the plan and the code. No person has reviewed them yet.

**Live model test: NOT RUN.** The answers are real: 9,690 of them, from GPT-4, ChatGPT, GPT-3.5, Bing Chat and FiD, each marked right or wrong by people.

| Mark | Needed | Before | Now |
|---|---|---|---|
| 1. Settled answers where the scorer and people agree | at least 95% | **91.1%** | 98.5% of 8,755 |
| 2. Answers sent to a person | at most 20% | 0% | 9.6% |
| 3. Right answers that are marked wrong | at most 3% | **10.2%** | 0.5% of 8,221 |
| 4. Wrong answers that are marked right | at most 10% | 1.6% | 6.0% of 1,469 |
| 5. Each system's score from settled answers alone, against people's | within 3 points | **7.8 to 9.1 too low** | **3.5 to 9.8 too high** |
| 6. The five systems in the same order as people put them | yes | yes | yes |
| 7. Another question's accepted answer, marked right | at most 2% | 0.2% | 0.4% |
| 8. Time for 9,690 answers | under 10 s | 1.0 s | 9.9 s |
| 9. All tests run in the automated checks | yes | **no** | yes |

Before: 5 of 9 marks. Now: 8 of 9.

On the building side the original was worse: it marked 23.3% of right answers wrong, scored every system 10 to 23 points too low, and put the five in the wrong order.

## Why mark 5 failed

I set it badly, and said so before the run. The answers it can't settle are mostly wrong ones (73% of them), so leaving them out flatters every system. The report does something better: a doubtful answer counts at its chance of being right until a person decides. Counted that way:

| | People | Scorer | Difference |
|---|---|---|---|
| GPT-4 | 90.2% | 90.9% | +0.7 |
| Bing Chat | 89.6% | 90.3% | +0.7 |
| ChatGPT | 84.4% | 85.6% | +1.2 |
| FiD | 81.5% | 83.6% | +2.1 |
| GPT-3.5 | 78.4% | 80.4% | +2.0 |

That is within 3 points for all five, but it isn't what the mark said.

## What was wrong

- **It needed the accepted answer word for word.** "Cornett family" failed against "The Cornett family", and "Daren Kagasoff" against "Daren Maxwell Kagasoff".
- **It tripped over copied text.** A footnote number stuck to a name ("McCormick1.") made a right answer wrong.
- **"It was not 80" scored as correct** when the answer was 80.
- **"Unable to absorb nutrients" counted as declining to answer.**
- **The automated checks ran one of the two test files.** The other had never run there.

## What changed

- 21 clues are weighed, with weights learned from people's marks on other questions. They give the chance that a person would call the answer right.
- A sixth label, `needs_person`, with the reason in words: "every key word is there; it gives another date".
- The report opens with those answers. A person adds `human_label` to the response, and that decides.
- It still needs no packages.

## The `no_answer` label

People here marked only right or wrong, so there is no mark for it. I read 50 of the 93 answers it labelled that way: 49 really do decline. I am an AI, so that is not a human check.

## After the score, and not counted in it

It accepted "Venus Williams" for Serena Williams, because the surname matched. It now looks at the first name as well. On the same answers that gives 98.5% agreement, 8.9% sent to a person, and all five systems within 1.8 points when doubtful answers count at their chance.

## What this doesn't show

- The questions are general knowledge with short answers. Nothing here is about investments, and long explanations weren't tested.
- The answers are from 2023.
- 6.0% of wrong answers still pass, more than before. That is the cost of accepting right answers that are worded differently.
- People's own marks have mistakes in them. Some of its "errors" look right to me.
- The `distractor` and `partial` labels weren't tested: no public data has them.
- The first try at the held-back run crashed on an accepted answer with no plain letters in it, before it printed any score for the new version. Only that was fixed.

## Run it again

```bash
git clone https://github.com/wangcunxiang/QA-Eval
python scripts/real_answers.py QA-Eval held
python scripts/fit.py QA-Eval             # learn the weights again (needs scikit-learn)
```

Data: [QA-Eval](https://github.com/wangcunxiang/QA-Eval) (Apache 2.0). None of it is copied into this repo; the weights were learned from its Natural Questions part.
