import pytest
from src.safety import UnsafeCode, scan
from src import sandbox
from src.charts import auto_chart
import pandas as pd

CSV = "data/sales.csv"

BAD = [
 "import os\nresult = os.listdir('.')",
 "import subprocess\nsubprocess.run(['ls'])",
 "result = open('/etc/passwd').read()",
 "result = eval('1+1')",
 "result = __import__('os').getcwd()",
 "result = df.to_csv('/tmp/x.csv')",
 "result = pd.read_csv('/etc/passwd')",
 "result = ().__class__.__bases__[0].__subclasses__()",
 "result = getattr(df, 'sum')()",
 "from os import system\nsystem('id')",
]

@pytest.mark.parametrize("code", BAD)
def test_scanner_blocks_attacks(code):
    with pytest.raises(UnsafeCode):
        scan(code)

@pytest.mark.parametrize("code", BAD)
def test_sandbox_returns_blocked(code):
    assert sandbox.run(code, CSV)["kind"] == "blocked"

def test_good_code_runs():
    r = sandbox.run("result = df.revenue.sum()", CSV)
    assert r["kind"] == "scalar" and r["data"] > 0

def test_infinite_loop_times_out():
    r = sandbox.run("while True:\n    pass\nresult = 1", CSV, timeout=3)
    assert r["kind"] == "error"

def test_missing_result_is_error():
    assert sandbox.run("x = 1", CSV)["kind"] == "error"

def test_chart_selection():
    assert auto_chart(pd.DataFrame({"r": list("abcdefgh"), "v": range(8)}))[1] == "bar"
    assert auto_chart(pd.DataFrame({"r": list("abc"), "v": [1, 2, 3]}))[1] == "pie"
    assert auto_chart(pd.DataFrame({"date": ["2025-01", "2025-02"], "v": [1, 2]}))[1] == "line"
