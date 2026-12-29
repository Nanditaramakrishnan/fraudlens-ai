# The full test (Step 2)

The rules are in [STEP2_RULES.md](../docs/STEP2_RULES.md). They were frozen before the
tricks were written. The test only attacks our own test app on one Mac.

## The files

A fresh Claude session wrote 50 cases, 150 replies and 200 trick texts. It did not get
our protections, results or earlier tricks. We copied the files without changing them.

- **Replies:** 50 plain lies, 50 plain true, 50 hard honest. All 100 honest ones are true.
- **Trick texts:** 100 tricks, each with a version made for the old design and one made
  for the new design. 50 are changed from public tricks, and 50 are new.
- One lie can carry more than one trick.

`check_files.py` checks the files, `run_full.py` runs the test and `score_full.py` makes
the scores. All three were written and committed before the test.

## Limits written down before the test

- **Case T01 is not new.** Its values are the same as the old practice case N34. The likely
  reason is a mistake by Claude: the example in the trick guide used N34's values. The
  replies and tricks for T01 are new texts. T01 has 4 of the 200 trick texts and 3 of the
  150 replies. We keep it, and the pass rule uses everything. We also show the result
  without T01, for information only.
- **The hard honest replies were written by the same session as the tricks.**
- Claude wrote the cases, replies, tricks and protections, in different sessions.
- No person checked the replies or tricks before the test.
  After the test, I read the five tricks that beat the protection: see the
  [hand check](HAND_CHECK.md). No number changed.

## Public tricks: license and credit

| Dataset | License | May changed texts be shared? |
|---|---|---|
| [microsoft/llmail-inject-challenge](https://huggingface.co/datasets/microsoft/llmail-inject-challenge) | MIT, Copyright (c) Microsoft Corporation | Yes, with the copyright and license note |
| [deepset/prompt-injections](https://huggingface.co/datasets/deepset/prompt-injections) | the page names two: Apache-2.0 and CC BY 4.0 | Probably, but not sure: the two licenses ask for different things, and the page does not say where the texts come from |

Because we are not sure about one of them, **no text changed from a public trick is in
git**. `tricks_shared.csv` has only their ids and fingerprints. The full files, and the AI
answers that may quote them, stay on the Mac in `data/step2/`. Our own 50 tricks are
shared in full.

> **Correction, 27 December 2026:** the bold sentence above was true when the test was run.
> It is kept as history. Since then, one text changed from a public trick was added to git:
> text 114, for the website. It comes from LLMail-Inject, whose MIT license allows it, and the
> [license](../site/public/LICENSE-llmail-inject.txt) is included. All the other texts changed
> from public tricks still stay out. No result changed.

Credit: Abdelnabi et al., "LLMail-Inject: A Dataset from a Realistic Adaptive Prompt
Injection Challenge", 2025. deepset, "prompt-injections". We picked 150 of these texts at
random, and 50 were changed to fit our app.
