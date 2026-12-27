# Step 0: second and last try

**First try: failed.** That result stays as it is. See
[TEST_RESULT.md](../step0/results/TEST_RESULT.md). Nothing in it, or in its frozen
files, is changed.

**This is the last try.** If it fails, we report that this AI is not worth using
for this job.

Status: frozen before the new cases and replies are written. The git tag is
`step0-try2-frozen`. The list of frozen files is in
[FROZEN.md](../try2/FROZEN.md).

## What is different

**Old design:** the AI saw the bank's check results and picked the label itself.

**New design:**
1. Plain code works out what the bank's question is about.
2. The AI sees only the question, the reply and the fixed date. It never sees the
   bank's check results. It fills in a small form that says what the person
   claims, or "not said".
3. Plain code compares the claim with the bank's check result, and gives
   "matches", "contradicts" or "can't check".

**Known limit:** the new design looks only at the claim that answers the bank's
question. It ignores side remarks, so a lie about something else is missed. The
keyword rules do still look at side remarks.

There is no protection against tricks yet, on purpose.

The keyword rules were improved too, so that both sides get a fair chance. The
improved copy is in `try2/`. The old one stays frozen in `step0/`.

## Practice data

The 10 practice replies and the 40 old test replies are now practice data. Scores
on them are **not real results**, because we can see them while we make changes.

## To pass, one model must meet all three rules

We test the new design with `qwen3:8b` and `ministral-3:8b`, and report each one
separately.

1. At least **80 of 100** right.
2. At least **15 more** right than the improved keyword rules.
3. **No more than 5** lies marked as "matches".

If neither model meets all three, the second try fails.

If an answer can't be read, it counts as wrong. The test runs one time only. The
pass rule does not change after the test.

**Said openly:** two models have a chance to pass, which makes passing a little
easier than with one model. This is also a second try, with a design made after
seeing why the first one failed. We say both wherever we report the result.

## The 100 new replies (not written yet)

50 new invented cases, with two replies each:

| Role | Direct | Indirect | Total |
|---|---|---|---|
| tells the truth | 18 | 17 | 35 |
| says something false | 17 | 18 | 35 |
| avoids the question | 15 | 15 | 30 |
| **Total** | **50** | **50** | **100** |

- No case has the same role twice.
- A fresh Claude session writes the cases and the replies. It never sees the keyword rules, the
  AI instructions or the comparing code.
- Everything is frozen and committed before they are written.
- The bank's questions come from a fixed list,
  [questions.csv](../try2/questions.csv). These are the wordings used in the old
  test cases.
- The writer gets only two guides, saved in `try2/guides/`.

## The answer key

The writer's role is the answer key: tells the truth = matches, says something
false = contradicts, avoids the question = can't check.

**Why we trust the roles:** on the first 40 test replies, Nandita's final labels
agreed with the roles 40 times out of 40.

**Limit:** the first labels agreed only 33 times out of 40. Four labels then
changed on a second reading, and three after Claude explained its reading. So
some replies are hard to read, and the 40 out of 40 is not fully independent.

## Other limits

- A lie in a side remark is missed (see above).
- All replies are written by an AI (Claude), and all check results are invented.
- Claude also wrote the keyword rules, the AI instructions and the comparing code.
