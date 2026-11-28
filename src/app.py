"""Streamlit app.  Run: streamlit run src/app.py   (needs ANTHROPIC_API_KEY)"""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st
from src import llm, sandbox
from src.charts import auto_chart

st.set_page_config(page_title="AI Data Analyst", layout="wide")
st.title("AI Data Analyst Assistant")

up = st.sidebar.file_uploader("Upload a CSV", type="csv")
default = Path(__file__).resolve().parents[1] / "data" / "sales.csv"
if up:
    tmp = Path(tempfile.gettempdir()) / "uploaded.csv"; tmp.write_bytes(up.getvalue()); csv = str(tmp)
else:
    csv = str(default); st.sidebar.caption("Using bundled sales.csv")
df = pd.read_csv(csv)
for c in df.columns:
    if "date" in c.lower(): df[c] = pd.to_datetime(df[c], errors="coerce")
with st.expander("Data preview"): st.dataframe(df.head(20))

q = st.text_input("Ask a question", placeholder="Which region had the highest total revenue?")
if q:
    code = llm.generate_code(q, df)
    res = sandbox.run(code, csv)
    if res["kind"] in ("error",):                      # one self-repair attempt
        code = llm.generate_code(q, df, res["error"]); res = sandbox.run(code, csv)
    if res["kind"] == "blocked":
        st.error(f"Blocked by safety layer: {res['error']}")
    elif res["kind"] == "error":
        st.error(res["error"])
    else:
        table = sandbox.to_frame(res)
        shown = table.to_string(index=False) if table is not None else str(res["data"])
        st.subheader("Answer"); st.write(llm.summarize(q, shown))
        if table is not None:
            st.dataframe(table)
            fig, kind = auto_chart(table)
            if fig: st.plotly_chart(fig, use_container_width=True); st.caption(f"Auto-selected chart: {kind}")
    with st.expander("Generated code"): st.code(code, language="python")
