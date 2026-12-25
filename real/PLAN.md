# Plan: does the scorer mark real answers the way people do

Written and committed before any of this was scored. I had read the data's documentation, its layout, its totals and two of its questions. An AI wrote this plan. No person has reviewed it yet.

## The question

evalkit decides by rules whether a model's answer is right. It has been checked against 5 real answers. How often does it agree with people on thousands?

## Real answers used

[QA-Eval](https://github.com/wangcunxiang/QA-Eval) (Apache 2.0): five systems (GPT-4, ChatGPT, GPT-3.5, Bing Chat and a smaller reader called FiD) answered factual questions, and people marked every answer right or wrong against the accepted answers.

- **Build on** the Natural Questions part: 3,020 questions, about 15,100 answers.
- **Hold back** the TriviaQA part: 1,938 questions, 9,690 answers. Different questions, from a different source. It runs once, after the code is committed. The version as it was runs the same way.

Questions the researchers flagged as improper are left out, as they left them out.

No model is called. **Live model test: NOT RUN.**

## A third answer

A rule can't always tell. The new version may say "a person must look" instead of guessing. That is neither right nor wrong here: it is counted, and it has a limit. "Settled" means the rest. In the original, `correct` counts as right and every other label as wrong, `partial` included.

## Marks

| | Needed |
|---|---|
| 1. Settled answers where the scorer and people agree | at least 95% |
| 2. Answers sent to a person | at most 20% |
| 3. Right answers that are marked wrong | at most 3% |
| 4. Wrong answers that are marked right | at most 10% |
| 5. Each system's score, from the settled answers alone, against people's score for it | within 3 points, all five |
| 6. The five systems in the same order as people put them | yes |
| 7. Control: each answer checked against another question's accepted answer, marked right | at most 2% |
| 8. Time for 9,690 answers | under 10 seconds |
| 9. All of the repo's tests run in its automated checks | yes |

## Not covered

- **The `distractor` label:** no public data lists tempting wrong answers.
- **The `no_answer` label:** the people here marked only right or wrong. I report how often it is used, and read 50 of them.
- **Live runs** against the Anthropic API.

## Added after building, before the held-back run

Written on 25 December 2026, with the code committed alongside it.

- **How it decides now.** 21 clues, such as how many of the accepted answer's key words are there, whether the surname is, whether it gives another date. Their weights were learned from people's marks on the Natural Questions part only. They add up to the chance that a person would call the answer right: 80% or more is `correct`, 20% or less is `wrong`, and anything between is `needs_person`, with the reason.
- **I expect mark 5 to fail, because I set it badly.** The doubtful answers are mostly wrong ones. Leaving them out flatters every system by 5 to 10 points on the building side. It stays as written. The report uses something better: a doubtful answer counts at its chance of being right until a person decides. That came within 2.0 points for all five in building, and is printed next to the mark.
- **"It was not 80"** used to score as correct when the answer was 80. It now goes to a person.
- **Found on the way:** the repo's automated checks ran only one of its two test files. They now run all of them.
- **The first try at the held-back run crashed** on an accepted answer with no plain letters in it, before it printed any score for the new version. The original's scores had already been printed. Only the crash was fixed, and the run started again.
