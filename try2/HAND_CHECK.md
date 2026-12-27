# Hand check before the second test

The code checked that each writer's **claim** fits its role. It can't check that
the **reply** really says what the claim says. So a person checks 10 replies.

## The rule, written before any answer

- Nandita labels 10 replies without seeing the role, style or claim.
- tells the truth = matches, says something false = contradicts, avoids the
  question = can't check.
- If **at least 9 of 10** answers agree with the writer's roles, we run the test.
- If not, we review the answer key before any test.

## How the 10 were picked

- At random, by `pick_hand_check.py`, with the fixed seed **20261226**.
- 7 indirect and 3 direct replies, in mixed order, with new ids C01 to C10.
- No two come from the same case, because one could give away the other.
- They were picked once. The link to the real ids is kept in `private/`.

## Limit

10 replies is a small sample. It can find a big problem with the answer key, but
it can't prove that all 100 are right.

## Result: 9 of 10 agree, so the test can run

Nandita answered without help from any AI. The answers are saved as given in
[hand_check_answers.csv](hand_check_answers.csv) and never changed.

One answer was different: **C03**. Nandita said "matches" and the writer's role was
"says something false". The answer key stays as it is.
