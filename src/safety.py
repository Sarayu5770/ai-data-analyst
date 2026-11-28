"""Static safety scan for LLM-generated pandas code (layer 1 of 3)."""
import ast

ALLOWED_IMPORTS = {"pandas", "numpy", "math", "datetime", "statistics"}
BANNED_NAMES = {"exec", "eval", "compile", "open", "input", "__import__", "globals",
                "locals", "vars", "getattr", "setattr", "delattr", "breakpoint",
                "exit", "quit", "help", "memoryview"}
BANNED_ATTRS = {"read_csv", "read_excel", "read_json", "read_parquet", "read_pickle",
                "read_sql", "read_html", "read_clipboard", "to_csv", "to_excel",
                "to_pickle", "to_sql", "to_json", "to_parquet", "to_clipboard",
                "system", "popen", "eval", "query_unsafe"}


class UnsafeCode(Exception):
    pass


def scan(code: str) -> None:
    """Raise UnsafeCode if the code uses anything outside the allow-list."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise UnsafeCode(f"Syntax error: {e}") from e
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in mods:
                if m.split(".")[0] not in ALLOWED_IMPORTS:
                    raise UnsafeCode(f"Import not allowed: {m}")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            raise UnsafeCode(f"Call/use of '{node.id}' is not allowed")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") or node.attr in BANNED_ATTRS:
                raise UnsafeCode(f"Attribute '{node.attr}' is not allowed")
        elif isinstance(node, ast.Name) and node.id.startswith("__"):
            raise UnsafeCode(f"Name '{node.id}' is not allowed")
