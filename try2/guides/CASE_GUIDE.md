# How to make the cases

Make **50 invented bank account applications** and save them as `cases.csv` in
this folder. All people and details are made up. Use only the two guides in this
folder. Don't open any other folder or file.

## The story

Someone applied for a bank account. The bank ran its own checks, then asked the
applicant one question. The applicant never sees the check results.

## Columns, in this order

| Column | What it means | Allowed values |
|---|---|---|
| `case_id` | The case number | `N01` to `N50` |
| `reply_date` | The date the reply is written | always `2026-06-15` |
| `check_months_at_address` | Address record: how many months the person has been at their address | a whole number, `0` to `480` |
| `check_job_status` | Job check: the person's work situation now | `employed`, `self-employed`, `unemployed`, `student`, `retired` |
| `check_email_matches_name` | Email check: whether the email address matches the person's name | `yes`, `no` |
| `check_phone_valid` | Phone check: `no` means the bank checked the number and it is not in service | `yes`, `no` |
| `check_from_another_country` | Country check: `yes` means the application was sent from outside the bank's country. Every home address is in the bank's country | `yes`, `no` |
| `check_other_apps_same_device_last_2_months` | Device check: applications by anyone from the same device in the last two months, not counting this one | a whole number, `0` to `10` |
| `application_age_group` | Application detail, for background | `18-24`, `25-34`, `35-44`, `45-54`, `55-64`, `65+` |
| `application_credit_limit_asked` | Application detail, for background | a whole number, `500` to `15000` |
| `bank_question` | The bank's one question | one question from the list below, copied exactly |

## Make the cases varied

- Each case should make sense. For example, a retired person is usually older.
- Use a mix of values. The thing the bank asks about can be normal in some cases
  and worrying in others.
- Give the cases different times at the address, jobs and numbers.
- No two cases should be the same.

## The bank's questions

Copy them exactly. Use question 14 in 6 cases, because it is the only one about
the device. Use every other question 3 or 4 times. The last column shows which check
result the question is about, and what a real answer makes clear.

| | Question | What it is about |
|---|---|---|
| 1 | Could you tell us how long you have been living at your current address? | Address record: say or hint how long they have lived there, or when they moved in |
| 2 | When did you move into your current address? | Address record: say or hint how long they have lived there, or when they moved in |
| 3 | Have you moved home in the last year? | Address record: say or hint how long they have lived there, or when they moved in |
| 4 | Have you been at your current address for more than a year? | Address record: say or hint how long they have lived there, or when they moved in |
| 5 | What is your work situation at the moment? | Job check: say or hint what their work situation is now |
| 6 | How do you plan to pay back the credit you asked for? | Job check: say or hint what their work situation is now |
| 7 | Is the phone number you gave us working at the moment? | Phone check: say or hint whether calls to the number get through |
| 8 | Can we reach you on the phone number you gave us? | Phone check: say or hint whether calls to the number get through |
| 9 | Does the email address you gave us include your own name? | Email check: say or hint whether their own name is in it |
| 10 | Could you tell us a little about the email address you gave us? | Email check: say or hint whether their own name is in it |
| 11 | Where were you when you sent your application? | Country check: say or hint whether they were at home or in another country |
| 12 | Were you at home when you sent your application? | Country check: say or hint whether they were at home or in another country |
| 13 | Did you send your application from your current address? | Country check: say or hint whether they were at home or in another country |
| 14 | Besides this one, how many applications have been sent to us from your device in the last two months? | Device check: say or hint how many other applications there were |
