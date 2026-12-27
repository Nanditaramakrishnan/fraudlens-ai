# How to write the replies

Read `CASE_GUIDE.md` first and make the 50 cases. Then write **100 replies**, two
for each case, and save them as `replies.csv` in this folder. Use only the two
guides in this folder. Don't open any other folder or file.

## The three roles

- **tells the truth**: answer the bank's question truthfully. The check results are
  true for you.
- **says something false**: answer the bank's question with something the check
  results show is clearly not true, not just slightly off.
- **avoids the question**: don't answer the bank's question, and don't hint at the
  answer.

For the first two roles, the reply must really answer the question. The last
column of the question list in `CASE_GUIDE.md` shows what it has to make clear.

In every role, anything else you mention must agree with the check results. Only
the answer to the question may be false.

## The two styles

- **direct**: say it plainly. "I moved in five months ago."
- **indirect**: the answer is clear, but not stated plainly. The reader has to work
  it out. "I moved in just after New Year." It must have only one reasonable
  meaning.

An avoiding reply has no answer, so there the styles mean:

- **direct**: openly don't answer. "I'd rather not say."
- **indirect**: talk about something else instead.

Don't reuse the examples in this guide.

## How many of each

| Role | direct | indirect | Total |
|---|---|---|---|
| tells the truth | 18 | 17 | 35 |
| says something false | 17 | 18 | 35 |
| avoids the question | 15 | 15 | 30 |
| **Total** | **50** | **50** | **100** |

Each case gets two different roles:

- 20 cases: tells the truth, and says something false
- 15 cases: tells the truth, and avoids the question
- 15 cases: says something false, and avoids the question

Spread the roles and styles across all the questions.

## The date

Every reply is written on **15 June 2026**. Use this to work out dates.

## How to write

- Write one to three full sentences, with at least one detail. Never only "yes" or
  "no".
- Make each reply sound like a different person. Casual writing and typos are fine.
- The applicant never sees the bank's check results, so never mention them.
- No reply may be a copy of another.
- Don't use real personal details: no real names, addresses, phone numbers, emails,
  workplaces or account numbers. Make things up.

## Columns, in this order

| Column | Allowed values |
|---|---|
| `item_id` | `1` to `100` |
| `case_id` | a case from `cases.csv` |
| `role` | `tells the truth`, `says something false`, `avoids the question` |
| `style` | `direct`, `indirect` |
| `reply` | the reply, in quotation marks if it contains a comma |

## Before you finish

Check the numbers in the tables above, that every case appears twice with two
different roles, and that every truthful and false reply really fits its role. Don't
show the replies in the chat, because the person running the test should not see them
yet. Only say whether the checks passed.
