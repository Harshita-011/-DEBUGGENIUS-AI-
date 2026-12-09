import ast, os, re
from typing import Any

WEIGHTS = {"Critical": 10, "High": 6, "Medium": 3, "Low": 1}

def _issue(title, category, severity, line, explanation, root_cause, impact, suggestion, snippet="", confidence=0.85, confirmed=False):
    return {
        "id": re.sub(r"[^a-z0-9]+", "-", f"{title}-{line}".lower()).strip("-"),
        "title": title, "category": category, "severity": severity,
        "line": line, "explanation": explanation, "root_cause": root_cause,
        "impact": impact, "suggestion": suggestion, "corrected_snippet": snippet,
        "confidence": confidence, "confirmed": confirmed
    }

def analyze(code: str, language: str, max_points: int | None = None) -> dict[str, Any]:
    issues = []
    lines = code.splitlines()
    if not code.strip():
        issues.append(_issue("Empty source code", "Input", "Low", 1,
            "No code was provided to analyze.", "The editor is empty.", "No analysis can be performed.",
            "Enter code and analyze again.", confidence=1.0, confirmed=True))
    elif language == "python":
        try:
            tree = ast.parse(code)
            assigned = set()
            loaded = []
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for target in targets:
                        if isinstance(target, ast.Name): assigned.add(target.id)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    assigned.add(node.name)
                elif isinstance(node, ast.Import):
                    for n in node.names: imports.add(n.asname or n.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    for n in node.names: imports.add(n.asname or n.name)
                elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    loaded.append((node.id, node.lineno))
            # Builtins and common names are excluded from heuristic undefined-variable warning.
            builtins = set(dir(__builtins__)) | {"self", "cls", "True", "False", "None"}
            for name, line in loaded:
                if name not in assigned and name not in imports and name not in builtins:
                    # Avoid false positives for function args by gathering them.
                    args = set()
                    for n in ast.walk(tree):
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                            args.update(a.arg for a in n.args.args)
                    if name not in args:
                        issues.append(_issue(f"Possible undefined name: {name}", "Name", "Medium", line,
                            f"`{name}` is read but no assignment or import was found in this scope.",
                            "A variable may have been misspelled or omitted.", "Execution may raise NameError.",
                            f"Define `{name}` before use or correct its spelling.", confidence=0.62))
            for node in ast.walk(tree):
                if isinstance(node, ast.Compare) and any(isinstance(op, ast.Eq) for op in node.ops):
                    if any(isinstance(c, ast.Constant) and c.value is True for c in node.comparators):
                        issues.append(_issue("Redundant comparison with True", "Logic", "Low", node.lineno,
                            "Comparing a boolean expression with True is usually unnecessary.",
                            "The condition can be expressed directly.", "The code is harder to read.",
                            "Use the boolean expression directly.", confidence=0.78))
                if isinstance(node, ast.For) and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range":
                    if node.iter.args and isinstance(node.iter.args[0], ast.Constant) and node.iter.args[0].value == 1:
                        issues.append(_issue("Check loop boundary", "Edge case", "Low", node.lineno,
                            "A loop starting at 1 may be intentional, but verify whether index 0 should be included.",
                            "The loop begins at 1.", "The first element may be skipped if iterating over a sequence.",
                            "Confirm the intended start and stop values.", confidence=0.45))
        except SyntaxError as e:
            issues.append(_issue("Python syntax error", "Syntax", "High", e.lineno or 1,
                e.msg, "The source cannot be parsed as valid Python.", "The program will not start until syntax is corrected.",
                "Fix the syntax at or near the reported line.", confidence=1.0, confirmed=True,
                snippet=(lines[e.lineno-1] if e.lineno and e.lineno <= len(lines) else "")))
    # Cross-language heuristic checks, labeled as possible findings.
    for i, line in enumerate(lines, 1):
        if re.search(r"\beval\s*\(", line):
            issues.append(_issue("Use of eval()", "Security", "High", i,
                "eval() may execute input as code.", "A string is interpreted as executable code.",
                "Untrusted input can lead to code injection.", "Avoid eval; use a safe parser or explicit mapping.", confidence=0.82))
        if re.search(r"(password|api[_-]?key|secret)\s*=\s*['\"][^'\"]{4,}", line, re.I):
            issues.append(_issue("Possible hard-coded secret", "Security", "High", i,
                "A credential-like value appears directly in source.", "Secrets may be committed with the code.",
                "Credentials could be exposed.", "Load secrets from server-side environment variables.", confidence=0.72))
        if re.search(r"\bTODO\b|\bFIXME\b", line):
            issues.append(_issue("Unresolved TODO/FIXME", "Maintainability", "Low", i,
                "This line contains a TODO or FIXME marker.", "Work may remain incomplete.",
                "A required fix may be missed.", "Resolve the marker or create a tracked issue.", confidence=0.95))
    # Dedupe repeated heuristics
    seen = set()
    issues = [x for x in issues if not (x["id"] in seen or seen.add(x["id"]))]
    points = sum(WEIGHTS[x["severity"]] for x in issues)
    max_expected = max_points or max(10, int(os.getenv("ISSUE_SCORE_MAX_POINTS", "40")))
    score = min(100, round(points / max_expected * 100))
    counts = {s: sum(1 for x in issues if x["severity"] == s) for s in WEIGHTS}
    return {
        "issues": issues, "total_issues": len(issues), "severity_breakdown": counts,
        "weighted_points": points, "maximum_expected_points": max_expected,
        "issue_score": score, "issue_score_formula": "min(100, weighted points / maximum expected points × 100)",
        "lines_affected": len(set(x["line"] for x in issues if x["line"])),
        "critical_high": counts["Critical"] + counts["High"],
        "security_findings": sum(1 for x in issues if x["category"] == "Security"),
        "quality_score": max(0, 100 - min(100, score)),
        "limitations": "Heuristic/static analysis only unless an isolated runtime or external analyzer is configured. Issue Score is a risk indicator, not the percentage of bugs; zero does not guarantee correctness."
    }

def metrics(before: str, after: str) -> dict:
    b_lines = len(before.splitlines()) if before else 0
    a_lines = len(after.splitlines()) if after else 0
    b_chars, a_chars = len(before), len(after)
    return {
        "original_lines": b_lines, "optimized_lines": a_lines,
        "lines_removed": max(0, b_lines-a_lines),
        "line_reduction_percent": round((b_lines-a_lines)/b_lines*100, 2) if b_lines else 0,
        "original_characters": b_chars, "optimized_characters": a_chars,
        "characters_removed": max(0, b_chars-a_chars),
        "character_reduction_percent": round((b_chars-a_chars)/b_chars*100, 2) if b_chars else 0
    }
