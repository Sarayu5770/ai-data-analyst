"""LLM calls: question -> pandas code, and result -> short summary."""
import os
import re

SYSTEM = """You write pandas code to answer questions about a DataFrame named `df`.
Rules:
- `df`, `pd` and `np` are already available. Do NOT read or write files, and do not import anything except pandas/numpy/math/datetime.
- Assign the final answer to a variable named `result` (a scalar, Series or DataFrame).
- Use only the columns listed. The `date` column is already datetime.
- Output ONLY a python code block, no explanation."""


def schema_text(df) -> str:
    lines = [f"{c}: {t}" for c, t in df.dtypes.astype(str).items()]
    return "Columns:\n" + "\n".join(lines) + "\n\nFirst 3 rows:\n" + df.head(3).to_string()


def _client():
    import anthropic
    return anthropic.Anthropic()


def _model():
    return os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")


def extract_code(text: str) -> str:
    m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def generate_code(question: str, df, error_feedback: str | None = None) -> str:
    user = f"{schema_text(df)}\n\nQuestion: {question}"
    if error_feedback:
        user += f"\n\nYour previous code failed with: {error_feedback}\nFix it."
    msg = _client().messages.create(model=_model(), max_tokens=700, system=SYSTEM,
                                    messages=[{"role": "user", "content": user}])
    return extract_code(msg.content[0].text)


def summarize(question: str, result_text: str) -> str:
    msg = _client().messages.create(
        model=_model(), max_tokens=200,
        system="Summarize the result in 1-2 plain-English sentences for a non-technical reader. Use only numbers shown.",
        messages=[{"role": "user", "content": f"Question: {question}\nResult:\n{result_text}"}])
    return msg.content[0].text
