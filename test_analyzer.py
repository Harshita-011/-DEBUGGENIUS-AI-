from app.analyzer import analyze, metrics

def test_python_syntax_error():
    result = analyze("if True print('x')", "python")
    assert any(i["category"] == "Syntax" for i in result["issues"])

def test_issue_score_bounded():
    result = analyze("password = 'supersecretvalue'\neval(input())", "python")
    assert 0 <= result["issue_score"] <= 100
    assert result["security_findings"] >= 1

def test_metrics_empty_safe():
    result = metrics("", "")
    assert result["line_reduction_percent"] == 0
    assert result["character_reduction_percent"] == 0

def test_metrics_reduction():
    result = metrics("a\nb\nc", "a")
    assert result["lines_removed"] == 2
    assert result["line_reduction_percent"] == 66.67
