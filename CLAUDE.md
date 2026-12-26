# Rules for working on fraudlens-ai

- Ask me before every commit and every push.
- Never commit secrets or data files.
- Never print secret values.
- Explain things in simple words.
- Work in small steps.
- Never change `fraudlens-original`. It is for reading only.
- Write new code. Do not copy code from the group repo.
- Credit Group 6 for any idea that came from the group project.
- Use nothing from my internship: no code, data, documents or private details.
- Use only invented people. Never use real names or personal details.
- Warn me before anything costs money.

## What the bank's check results mean

- **Address record**: how many months the person has been at their address.
- **Job check**: the person's job status.
- **Email check**: whether the email matches the person's name.
- **"Phone not valid"**: the bank checked the number and it is not in service.
- **"From another country"**: the application was sent from outside the bank's
  country. Every home address is in the bank's country.
- **"Other apps"**: applications by anyone from the same device in the last two
  months, not counting this one.

The applicant never sees these results. They are simulated, because real ones
are private. Age group and credit asked are application details, not check
results.
