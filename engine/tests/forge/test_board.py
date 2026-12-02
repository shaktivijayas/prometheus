from prometheus.forge.board import Board, Issue
from prometheus.forge.roles import ROLE_PROMPTS, parse_assignments, parse_issues, system_prompt
from prometheus.forge.plan import ROLES

PLAN = """## Plan
- write the calculator
## Files
- calc.py | backend | add numbers
- `tests/test_calc.py` | tester | tests
- README.md | integrator
not a file line
"""


def test_parse_assignments():
    assert parse_assignments(PLAN) == {"calc.py": "backend", "tests/test_calc.py": "tester", "README.md": "integrator"}


def test_parse_assignments_without_files_section():
    assert parse_assignments("just prose") == {}


def test_parse_issues():
    text = "Looks mostly fine.\nISSUE: calc.py | add returns a - b, should be a + b\nISSUE: | no README\nISSUE bad line"
    assert parse_issues(text) == [("calc.py", "add returns a - b, should be a + b"), ("", "no README")]
    assert parse_issues("NO ISSUES") == []


def test_every_role_has_a_prompt_with_its_format():
    for r in ROLES:
        assert r in ROLE_PROMPTS and system_prompt(r).startswith(f"You are the {r}")
    assert "## Files" in system_prompt("planner")
    assert "### FILE:" in system_prompt("backend")
    assert "ISSUE:" in system_prompt("reviewer") and "NO ISSUES" in system_prompt("reviewer")


def test_tester_is_told_to_use_plain_python_inputs():
    # Tests built with np.array share the coder's assumption, so array-only code passed them and failed the
    # hidden tests, which call with plain lists (kmeans_helper, knn_classifier).
    p = system_prompt("tester")
    assert "plain Python" in p and "np.array" in p


def test_board_context_truncates():
    b = Board(task="t", plan_text="## Plan\n" + "x" * 500)
    b.files = {f"f{i}.py": "y = 1\n" * 200 for i in range(10)}
    assert len(b.context(1000)) <= 1000
    assert "f0.py" in b.context(4000)


def test_board_to_dict_is_jsonable():
    import json
    b = Board(task="t")
    b.issues.append(Issue(1, "reviewer", "a.py", "bad"))
    b.add_log(0, "planner", "plan", "text")
    json.dumps(b.to_dict(), allow_nan=False)
