"""Automatic chart selection from the shape of the result table."""
import pandas as pd
import plotly.express as px


def auto_chart(df: pd.DataFrame):
    """Return (plotly figure | None, chart_type_name)."""
    if df is None or df.empty or len(df.columns) < 2:
        return None, "none"
    num = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    non = [c for c in df.columns if c not in num]
    date = [c for c in non if "date" in c.lower() or "month" in c.lower()
            or pd.to_datetime(df[c], errors="coerce").notna().all() and df[c].astype(str).str.match(r"^\d{4}-\d{2}").all()]
    if date and num:
        d = df.copy(); d[date[0]] = pd.to_datetime(d[date[0]], errors="coerce")
        return px.line(d.sort_values(date[0]), x=date[0], y=num[0], markers=True), "line"
    if len(num) >= 2 and not non:
        return px.scatter(df, x=num[0], y=num[1]), "scatter"
    if non and num:
        if len(df) <= 6 and df[num[0]].min() >= 0:
            return px.pie(df, names=non[0], values=num[0]), "pie"
        return px.bar(df, x=non[0], y=num[0]), "bar"
    return None, "none"
