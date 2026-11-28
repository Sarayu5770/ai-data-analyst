"""Run scanned code in a restricted subprocess (layers 2 and 3).

Layer 2: restricted builtins + only `df`, `pd`, `np` in scope.
Layer 3: separate process with CPU-time and memory limits and a wall-clock timeout.
NOTE: this is defence in depth, not a hardened jail. For untrusted public use,
add container/VM isolation (e.g. Docker with no network, read-only FS).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from .safety import UnsafeCode, scan

CHILD = r'''
import json, sys, resource, builtins
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
resource.setrlimit(resource.RLIMIT_AS, (2_000_000_000, 2_000_000_000))
import pandas as pd, numpy as np, math, datetime, statistics
payload = json.load(open(sys.argv[1]))
df = pd.read_csv(payload["csv"])
for c in df.columns:
    if "date" in c.lower():
        df[c] = pd.to_datetime(df[c], errors="coerce")
SAFE = ["abs","all","any","bool","dict","enumerate","filter","float","int","len","list",
        "map","max","min","range","round","set","sorted","str","sum","tuple","zip",
        "isinstance","reversed","slice","pow","divmod","print","ValueError","KeyError",
        "TypeError","Exception"]
safe_builtins = {k: getattr(builtins, k) for k in SAFE}
ALLOWED = {"pandas","numpy","math","datetime","statistics"}
real_import = builtins.__import__
def guarded_import(name, *a, **k):
    if name.split(".")[0] not in ALLOWED:
        raise ImportError(name)
    return real_import(name, *a, **k)
safe_builtins["__import__"] = guarded_import
ns = {"__builtins__": safe_builtins, "df": df, "pd": pd, "np": np}
try:
    exec(payload["code"], ns)
    res = ns.get("result", None)
    if isinstance(res, pd.Series):
        res = res.reset_index() if res.index.name or not isinstance(res.index, pd.RangeIndex) else res.to_frame()
    if isinstance(res, pd.DataFrame):
        out = {"kind": "table", "data": json.loads(res.head(200).to_json(orient="split", date_format="iso"))}
    elif res is None:
        out = {"kind": "error", "error": "Code did not set a variable named `result`."}
    else:
        out = {"kind": "scalar", "data": float(res) if isinstance(res,(int,float,np.integer,np.floating)) else str(res)}
except BaseException as e:
    out = {"kind": "error", "error": f"{type(e).__name__}: {e}"}
print("@@RESULT@@" + json.dumps(out, default=str))
'''


def run(code: str, csv_path: str, timeout: int = 20) -> dict:
    """Returns {'kind': 'table'|'scalar'|'error'|'blocked', ...}."""
    try:
        scan(code)
    except UnsafeCode as e:
        return {"kind": "blocked", "error": str(e)}
    with tempfile.TemporaryDirectory() as d:
        child, payload = Path(d, "child.py"), Path(d, "p.json")
        child.write_text(CHILD)
        payload.write_text(json.dumps({"code": code, "csv": str(Path(csv_path).resolve())}))
        try:
            p = subprocess.run([sys.executable, str(child), str(payload)],
                               capture_output=True, text=True, timeout=timeout, cwd=d)
        except subprocess.TimeoutExpired:
            return {"kind": "error", "error": "Timed out"}
    for line in p.stdout.splitlines()[::-1]:
        if line.startswith("@@RESULT@@"):
            return json.loads(line[len("@@RESULT@@"):])
    return {"kind": "error", "error": (p.stderr or "No output")[-300:]}


def to_frame(res: dict) -> pd.DataFrame | None:
    if res["kind"] != "table":
        return None
    d = res["data"]
    return pd.DataFrame(d["data"], columns=d["columns"])
