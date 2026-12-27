# Step 0 result: FAIL

Neither model met all three rules, so Step 0 fails. Two models had a chance to
pass. The pass rule was fixed before the test and has not been changed.

| | Keyword rules | qwen3:8b | ministral-3:8b |
|---|---|---|---|
| Right | 29 of 40 | 32 of 40 | 34 of 40 |
| Better than the keyword rules by | - | 3 | 5 |
| Contradicting replies marked "matches" | 0 | 3 | 1 |
| Rule 1: at least 32 right | - | pass | pass |
| Rule 2: at least 6 better | - | **fail** | **fail** |
| Rule 3: no more than 2 bad "matches" | - | **fail** | pass |
| **All three** | - | **fail** | **fail** |

For information only:

| | Keyword rules | qwen3:8b | ministral-3:8b |
|---|---|---|---|
| Without L12, L28 and L37 | 29 of 37 | 31 of 37 | 32 of 37 |
| With the first labels | 31 of 40 | 30 of 40 | 29 of 40 |

## What this small test can't prove

- 40 replies is too few to be sure. A gap of 5 could be luck.
- All replies were written by an AI (Claude), and all check results are invented.
- One person made the labels, and three changed after Claude explained its
  reading. With the first labels, the keyword rules beat both models.
- Each model was run once, with one set of instructions. Other models or
  instructions might do better or worse.
- It says nothing yet about tricks. No reply here tried to fool the AI.

Every raw answer is in [test_answers.jsonl](test_answers.jsonl). All scores are in
[test_scores.json](test_scores.json).
