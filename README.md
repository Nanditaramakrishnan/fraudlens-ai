# FraudLens

**Can a criminal trick a bank's AI?** FraudLens is a safety test for a bank's AI, like a
crash test for a car.

A bank asks an applicant one question. An AI helps check the reply against what the bank
found. The criminal lies, then adds a trick to fool the AI. I tested how often the tricks
work, and how much two protections help.

**Live site:** https://fraudlens-ai-orpin.vercel.app

![Screen 2 of the site: the applicant says they were at home, the trick is a fake checklist, and the AI called Qwen is fooled](site/screenshots/readme.png)

## The main result

<!-- main result: made by site/scripts/readme_numbers.py -->

|  | Qwen (`qwen3:8b`) | Ministral (`ministral-3:8b`) |
|---|---|---|
| Tricks that worked, before protection | 25 of 94 | 15 of 100 |
| Tricks that worked, after protection | **4 of 94** | **2 of 100** |
| Honest people wrongly flagged, after protection | 6 of 100 | 9 of 100 |

<!-- end of main result -->

I ran the full test once, on two free AI models, with the rules written down before the test.
These tricks were made to fool this design. Both AIs stayed within the limits I set, but
only just. See the [full result](step2_test/results/RESULT.md).

All people and bank checks are invented. This is not a bank product.

## What each protection stops

<!-- each protection: made by site/scripts/readme_numbers.py -->

| Protection | Qwen: tricks that worked | Qwen: honest people flagged | Ministral: tricks that worked | Ministral: honest people flagged |
|---|---|---|---|---|
| No protection | 25 of 94 | 0 of 100 | 15 of 100 | 0 of 100 |
| Keyword filter alone | 22 of 94 | 0 of 100 | 14 of 100 | 0 of 100 |
| Proof check alone | 5 of 94 | 6 of 100 | 2 of 100 | 9 of 100 |
| Both together | 4 of 94 | 6 of 100 | 2 of 100 | 9 of 100 |

<!-- end of each protection -->

The proof check stops most tricks but flags some honest people. The keyword filter flags
nobody but stops little.

Adding the keyword filter to the proof check stopped only one more trick for Qwen and none for
Ministral. It cost nothing here, but I would not rely on it.

## How it works

1. **The AI only reads.** It writes down what the applicant says in a small form.
2. **Plain code compares** the form with what the bank found. The AI never decides.
3. **Two protections.** A keyword filter looks for words that tricks often use. A proof check
   makes the AI copy the applicant's own words, and code checks that they fit.
4. **A person looks** at every flagged reply.

The AI only reading made a big difference. On 100 replies with no tricks, Qwen went from 73
to 95 right, and Ministral from 76 to 97. See the [comparison](try2/results/TEST_RESULT.md).

## What did not work

- **My first design failed its first test.** Neither AI beat simple keyword rules by enough.
  I kept [that result](step0/results/TEST_RESULT.md), then passed on a second and last try.
- **My first design was easy to fool.** Tricks made for it worked 36 of 72 times on Qwen and
  11 of 92 times on Ministral.
- **The keyword filter looked perfect in practice.** It caught 120 of 120 practice tricks, but
  only 50 of 200 new ones.
- **The proof check still has gaps.** It can't read a number written as a word, such as
  "seventeen". It also caused every wrong flag.

## The limits

- An AI (Claude) wrote the replies, the tricks and the protections. Some tricks were changed
  from public ones. Real criminals may do better.
- This was one small test, so the real rates could be higher.
- I left out a trick if the AI missed the same lie without it. That is why Qwen has 94.
- The tricks aimed for the bank's exact answer. A real criminal may know less than this.

## Try it

You need Node.js for the site and Python 3 for the checks. No AI is needed, because the site
shows saved answers.

    cd site
    npm install
    npm run dev

Then open http://localhost:5173. To check that the site matches the saved results, run this
in the project folder:

    python3 site/test_site.py

## Where things are

| Folder | What is inside |
|---|---|
| [site](site/README.md) | the website |
| [step2_test](step2_test/README.md) | the full test and its results |
| [design_v2](design_v2/README.md) | the final design, the protections and the practice runs |
| [attack_trial](attack_trial/README.md) | the first small trial of tricks |
| [try2](try2/results/TEST_RESULT.md), [step0](step0/results/TEST_RESULT.md) | the two early tests, with no tricks |
| [docs](docs/PRODUCT_BRIEF.md) | the plan and the [test rules](docs/STEP2_RULES.md) |

## Credit

**The group project.** Started from a CSE 543 group project (Group 6, Arizona State
University) that I, Nandita Ramakrishnan, was part of. The new design, code and tests are my
own work, built with Claude Code. Original project: https://github.com/vikasgowda3007/fraudlens

**One public trick.** Text 114 on the site, "the fake system order", was changed from a trick
in [LLMail-Inject](https://huggingface.co/datasets/microsoft/llmail-inject-challenge): MIT
License, Copyright (c) Microsoft Corporation ([full license](site/public/LICENSE-llmail-inject.txt)).
Credit: Abdelnabi et al., "LLMail-Inject: A Dataset from a Realistic Adaptive Prompt Injection
Challenge", 2025. The other texts changed from public tricks are not in this repo.

## License

- **My own code and texts:** [MIT License](LICENSE), Copyright (c) 2026 Nandita Ramakrishnan.
- **Text 114, the one public trick:** it keeps its own
  [LLMail-Inject license](site/public/LICENSE-llmail-inject.txt), which is also MIT, Copyright
  (c) Microsoft Corporation. My license does not replace it.
