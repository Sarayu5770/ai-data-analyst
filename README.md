# AI Data Analyst Assistant

Ask a question about a CSV in plain English. An LLM writes pandas code, a safety layer checks and sandboxes it, and you get a table, an auto-selected chart, and a short written summary.

## Run
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
streamlit run src/app.py     # bundled data/sales.csv, or upload your own
python -m pytest -q
```

## Safety layers (`src/safety.py`, `src/sandbox.py`)
1. **AST scan** rejects non-allow-listed imports, `eval/exec/open/getattr`, dunder access, and file I/O methods (`read_csv`, `to_csv`, …).
2. **Restricted execution:** stripped-down builtins; only `df`, `pd`, `np` in scope.
3. **Subprocess** with CPU-time + memory limits and a wall-clock timeout (infinite loops are killed).

10 attack snippets are covered in `tests/test_safety.py`. *This is defence in depth, not a hardened jail* — for public deployment add container isolation (no network, read-only filesystem).

## Charts (`src/charts.py`)
Time column → line; two numerics → scatter; ≤6 categories → pie; otherwise bar.

## Accuracy evaluation (30 questions with known answers)
```bash
python eval/run_eval.py --oracle   # offline harness check: 30/30 (validates the grader + sandbox)
python eval/run_eval.py            # real LLM run; writes eval/results.json
```
Record the real LLM score here after running: `Correct: __/30`. A result counts as correct if every value in the reference answer appears in the output.
