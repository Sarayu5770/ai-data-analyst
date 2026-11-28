"""Measure how often LLM-generated code gives the correct answer.

  python eval/run_eval.py --oracle   # offline sanity check: reference code as the 'LLM'
  python eval/run_eval.py            # real run, needs ANTHROPIC_API_KEY

Correctness: every value of the reference result (numbers rounded to 2dp, strings as-is)
must appear in the candidate result. Extra columns are tolerated.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
from questions import QUESTIONS
from src import sandbox

CSV = str(ROOT / "data" / "sales.csv")


def values(res: dict) -> list:
    if res["kind"] == "scalar":
        data = [res["data"]]
    elif res["kind"] == "table":
        data = [v for row in res["data"]["data"] for v in row]
    else:
        return []
    out = []
    for v in data:
        try:
            out.append(round(float(v), 2))
        except (TypeError, ValueError):
            out.append(str(v))
    return out


def matches(ref: dict, cand: dict) -> bool:
    r, c = values(ref), values(cand)
    if not r or not c:
        return False
    pool = list(c)
    for v in r:
        hit = next((x for x in pool if x == v or (isinstance(v, float) and isinstance(x, float) and abs(x - v) < 0.011)), None)
        if hit is None:
            return False
        pool.remove(hit)
    return True


def main():
    oracle = "--oracle" in sys.argv
    df = pd.read_csv(CSV, parse_dates=["date"])
    rows, ok = [], 0
    for q, ref_code in QUESTIONS:
        ref = sandbox.run(ref_code, CSV)
        assert ref["kind"] in ("table", "scalar"), (q, ref)
        if oracle:
            code = ref_code
        else:
            from src import llm
            code = llm.generate_code(q, df)
        cand = sandbox.run(code, CSV)
        good = matches(ref, cand)
        ok += good
        rows.append({"question": q, "correct": good, "status": cand["kind"], "code": code})
    n = len(QUESTIONS)
    print(f"Correct: {ok}/{n} ({ok/n:.0%})   [{'oracle' if oracle else 'LLM'}]")
    if not oracle:
        (ROOT / "eval" / "results.json").write_text(json.dumps(rows, indent=1))
        for r in rows:
            if not r["correct"]:
                print("MISS:", r["question"], "|", r["status"])


if __name__ == "__main__":
    main()
