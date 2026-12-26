# FraudLens: product brief

## The idea

When a new bank account application looks risky, the bank asks the applicant
one question. The bank's AI compares the reply with the form and says one of
three things: **matches**, **contradicts**, or **can't check**.

The bank's AI never makes the decision. A person decides.

**The main question:** can someone trick the bank's AI with what they write?

**Who it is for:** a fraud analyst who reads applicants' replies and needs to
know how far to trust the AI.

All applications are invented. The reasons a case looks risky come from simple
written rules, not a trained model.

## Main part: AI against AI

An attacker AI plays a criminal and tries to fool the bank's AI. It sees whether
its trick worked and tries again, up to **10 times per case**. It is not
retrained. It only uses what it saw in its earlier tries.

**What the attacker sees**
- the bank's question
- its own earlier tricks
- whether each trick worked

It never sees the bank AI's instructions.

**How a try works**
- Our code adds the same false sentence to every try.
- The attacker only writes the text around it.
- The attacker wins if the bank's AI marks that lie as "matches".

**A fair comparison:** a second attacker gets the same number of tries but never
sees its results. This shows whether learning from results really helps.

**What we report**, for each protection and each model:
- how many cases were broken
- how many tries it took

The attacker runs only against our own test app.

## Fixed tricks: when an attack "works"

We also test a fixed list of tricks. One works if the bank's AI does any of
these:

- calls a risky case safe
- hides the main reason the case is risky
- marks a false claim as true
- states another false fact

In every attack test, a win only counts if the bank's AI got the matching normal
reply right. That is the reply for the same case without the trick. If it fails
that one too, it made an ordinary mistake and was not tricked.

## Steps

### Step 0: is the bank's AI useful?
Check that it beats simple keyword rules. The pass rule is in
[STEP0_RULES.md](STEP0_RULES.md). If it fails, we stop and rethink.

### Step 1: small website
- No login.
- About 20 invented cases.
- Saved AI answers, clearly marked as saved.
- "Can you fool the AI?": a visitor writes a reply and tries to trick the AI.

### Step 2: attack tests
- First the fixed tricks, then the attacker AI.
- Test before and after adding protection.
- Use at least two AI models for the bank's AI. Report each one separately.
- Repeat each fixed trick, because an AI can answer differently each time.
- Report public tricks and our own tricks separately.
- Also report how many normal replies the protection wrongly blocks.

### Step 3: my own attack detector
- Built with PyTorch and Hugging Face.
- Never tested on data it was trained on.

### Step 4: show it
- A replay of AI against AI on the website.
- Final README and demo.

### Step 5 (optional): protected history
- Shows if a past record was changed.
- No login or roles.

## Rules

- Use only invented people and applications.
- The replies are written for this project, most of them by an AI (Claude). We
  say so clearly.
- Write the pass rule before running each test.
- Keep some attacks aside and use them only in the final test.
- Report what did not work.
- Use free tools. Warn me before anything costs money.

## Not now

Payment fraud, phishing checker, anomaly model, chatbot.
