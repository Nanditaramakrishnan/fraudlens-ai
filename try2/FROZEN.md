# Frozen for the second try

These files must not change until the second try is finished. The git tag is
`step0-try2-frozen`.

| File | What it holds |
|---|---|
| `try2/claims.py` | the new design: the form and the comparing code |
| `try2/claim_prompt.md` | the AI instructions |
| `try2/run_practice.py` | how the instructions and form are sent to the AI |
| `step0/run_bank_ai.py` | the model settings |
| `try2/keyword_rules.py` | the improved keyword rules |
| `try2/questions.csv` | the question list |
| `docs/SECOND_TRY.md` | the plan and pass rule |
| `try2/guides/CASE_GUIDE.md` | the guide for writing cases |
| `try2/guides/REPLY_GUIDE.md` | the guide for writing replies |

To check that nothing has changed, run this in the project folder. Every line
should say OK.

    shasum -a 256 -c try2/FROZEN.sha256

The models and settings are the same as in the first try.

## Exact models

Ollama version: 0.40.26

- `qwen3:8b`, Q4_K_M
  `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`
- `ministral-3:8b`, Q4_K_M
  `1922accd5827ebe6829e536369195db25eaf664528dc66206d646ea3bb386b71`

## Settings

- temperature: 0
- top_k: 1
- seed: 1
- num_ctx: 4096
- num_predict: 300
- hidden thinking: off
