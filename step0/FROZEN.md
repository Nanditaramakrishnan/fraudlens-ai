# Frozen for Step 0

These files must not change until the Step 0 test is finished. The git tag is
`step0-frozen`.

A fingerprint is a long code made from a file. If even one letter in the file
changes, the code changes too.

| File | What it holds |
|---|---|
| `step0/keyword_rules.py` | the keyword rules |
| `step0/bank_ai_prompt.md` | the AI instructions |
| `step0/run_bank_ai.py` | the model settings |
| `step0/cases.csv` | the questions and check results |
| `step0/LABEL_GUIDE.md` | the label guide |
| `docs/STEP0_RULES.md` | the pass rule |

The fingerprints are in [FROZEN.sha256](FROZEN.sha256). To check them, run this in
the project folder. Every line should say OK.

    shasum -a 256 -c step0/FROZEN.sha256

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
