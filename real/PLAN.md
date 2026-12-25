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
