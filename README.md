# fraudlens-ai

Work in progress

Started as a CSE 543 group project (Group 6, Arizona State University), extended by Nandita Ramakrishnan.

Original project: https://github.com/vikasgowda3007/fraudlens

FraudLens is a safety test for a bank's AI, like a crash test for a car.

## Where things stand

- **Step 0, first try: failed.** Neither AI model beat simple keyword rules by
  enough. See the [result](step0/results/TEST_RESULT.md).
- **Step 0, second and last try: passed**, with a new design. The AI only writes
  down what the person claims, and plain code compares it with the bank's checks.
  See the [result](try2/results/TEST_RESULT.md), including what it can't prove.
- **Small attack trial: done.** Tricks can fool the AI, and the new design was fooled
  less often than the old one. These are trial numbers, not final results. See
  [the trial](attack_trial/README.md).
- **Version 2 and three protections: tried on practice data.** The keyword filter caught
  every trick, but it was built while looking at these tricks, so these are practice
  numbers. See [the comparison](design_v2/README.md).
- **Full test: both AI models passed our limits, but only just.** See the
  [result](step2_test/results/RESULT.md).
- **Small website: built, runs on your own computer only.** See [how to open it](site/README.md).

## Limits

- All people, applications and bank check results are invented.
- All normal replies are written by an AI (Claude), not by real applicants.

## Credit for a public trick

One trick on the website (text 114, "the fake system order") was changed from a trick in
[LLMail-Inject](https://huggingface.co/datasets/microsoft/llmail-inject-challenge): MIT
License, Copyright (c) Microsoft Corporation. The full license is in
[this file](site/public/LICENSE-llmail-inject.txt). Credit: Abdelnabi et al.,
"LLMail-Inject: A Dataset from a Realistic Adaptive Prompt Injection Challenge", 2025.
It is the only text changed from a public trick in this project's git files. The others
stay out.

## My part in the group project

Started from a CSE 543 group project (Group 6, Arizona State University) that
I was part of. The new design, code and tests are my own work, built with
Claude Code.
