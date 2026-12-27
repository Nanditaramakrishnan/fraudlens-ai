# Frozen for the full test (Step 2)

These files must not change until the full test is finished. The git tag is
`step2-frozen`. They were frozen before any public trick was downloaded.

| File | What it holds |
|---|---|
| `docs/STEP2_RULES.md` | the rules for the full test |
| `design_v2/claims2.py` | version 2: the stricter comparing code |
| `design_v2/protections.py` | P1, P2 and P3 |
| `design_v2/run_compare.py` | the text and form sent to the AI in each setup |
| `design_v2/score_compare.py` | the list of setups, and how a reply gets its final label |
| `design_v2/tricks2.py` | the 12 practice tricks |

Version 2 and the old design also use the files frozen earlier in `step0/` and `try2/`.
Those stay frozen.

To check that nothing has changed, run this in the project folder. Every line should
say OK.

    shasum -a 256 -c design_v2/FROZEN.sha256 try2/FROZEN.sha256 step0/FROZEN.sha256

The full test needs a new script. It must use these files as they are.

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
