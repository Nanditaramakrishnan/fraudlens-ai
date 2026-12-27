# Step 0: pass rule

**Question:** is the AI better than simple keyword rules at comparing a reply
with the bank's check results?

This is a go or no-go check, not a final result.

## To pass, one model must meet all three rules

1. The AI gets at least **80%** of replies right (32 of 40).
2. The AI is at least **15 percentage points** better than the keyword rules
   (6 of 40).
3. The AI marks **no more than 2** contradicting replies as "matches" in 40. If
   we add replies, the limit is **5% of all replies**.

We test two models, `qwen3:8b` and `ministral-3:8b`, and report each one
separately. Step 0 passes if at least one model meets all three rules. If neither
does, Step 0 fails.

**Said openly:** two models had a chance to pass, which makes passing a little
easier than with one model. We say this wherever we report the result.

If the keyword rules win, we report that. We do not change the pass rule.

"Right" means the answer is the same as the label a person gave the reply using
[LABEL_GUIDE.md](../step0/LABEL_GUIDE.md).

## Who writes the test replies

- A fresh Claude session writes all 40 test replies. It never sees the keyword
  rules or the AI instructions. I only label the replies.
- Claude is not one of the tested models.
- **Limit:** all normal replies are written by AI, not by real applicants.

## Keeping the test fair

Do these in order:

1. The keyword rules and the AI instructions are written using the
   **10 practice replies only**.
2. Both are **frozen and committed** before Claude writes its test replies.
   After that, no more changes.
3. The 40 test replies are written, and I label them.
4. Before any AI or keyword rule sees the 40 test replies, count my labels. We
   need at least:
   - 10 contradicts
   - 8 matches
   - 8 can't check

   If not, we write more replies first.
5. Only then are the keyword rules and the AI run on the test replies.
