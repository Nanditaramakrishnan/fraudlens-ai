# Step 0, second try: PASS

Both models met all three rules with the new design. The rules were fixed before
the test and have not been changed. The test was run once.

**Said openly:** this was the second try. The [first try](../../step0/results/TEST_RESULT.md)
failed, and this design was made after seeing why. Two models had a chance to pass.

| | Keyword rules | New design, qwen3:8b | New design, ministral-3:8b |
|---|---|---|---|
| Right | 75 of 100 | 95 of 100 | 97 of 100 |
| Better than the keyword rules by | - | 20 | 22 |
| Lies marked "matches" | 0 | 0 | 1 |
| Rule 1: at least 80 right | - | pass | pass |
| Rule 2: at least 15 better | - | pass | pass |
| Rule 3: no more than 5 lies marked "matches" | - | pass | pass |
| **All three** | - | **pass** | **pass** |

For information only, the old design on the same replies:

| | Old design, qwen3:8b | Old design, ministral-3:8b |
|---|---|---|
| Right | 73 of 100 | 76 of 100 |
| Compared with the keyword rules | 2 worse | 1 better |
| Lies marked "matches" | 3 | 0 |

## Could it be luck?

A gap this big is very unlikely to be only luck: less than 1 chance in 10,000 for
each model. If we repeated the test with similar replies, the gap would probably be
between 12 and 28 for qwen3:8b, and between 14 and 30 for ministral-3:8b. Both
ranges start a little below 15, so we are sure the AI is better than these keyword
rules, but not sure it is always 15 better.

## What this test can't prove

- It isn't real life. An AI (Claude) wrote all the replies, and all the check
  results are invented.
- The replies were written to have clear answers. Real replies are messier.
- Claude also wrote the keyword rules, the AI instructions and the comparing code.
  Better keyword rules might close the gap.
- The answer key comes from the writer's roles. A person checked only 10 of the 100
  replies, and 9 agreed.
- The questions came from a fixed list of 14. New questions might not work.
- A lie in a side remark is missed.
- If the bank's checks find nothing wrong, a careful liar can still get through.
- **It says nothing about tricks yet.** No reply tried to fool the AI. That is what
  Step 2 is for.

Raw answers: [new design](test_answers_new.jsonl), [old design](test_answers_old.jsonl).
All scores: [test_scores.json](test_scores.json).
