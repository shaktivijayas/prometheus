import sys
from pathlib import Path

from prometheus.forge.llm import FakeLLM
from prometheus.forge.plan import DEFAULT_PLAN, WEB_PLAN, TeamPlan
from prometheus.forge.roles import system_prompt
from prometheus.forge.team import run_team

PY = Path(sys.executable)

PLAN = "## Plan\n- add two numbers\n## Files\n- calc.py | backend | add\n- tests/test_calc.py | tester | tests\n"
TESTS = "### FILE: tests/test_calc.py\n```python\nfrom calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n```\n"


def role_of(system: str) -> str:
    return system.split()[3].rstrip(".,:")  # "You are the <role>. ..."


def kind_of(messages) -> str:
    return messages[-1]["content"].split("\n", 1)[0].removeprefix("KIND: ").strip()


def make_llm(buggy_first=False, review_issue=False, extra=None):
    state = {"backend_writes": 0, "reviews": 0}

    def script(system, messages):
        role, kind = role_of(system), kind_of(messages)
        if extra and (role, kind) in extra:
            return extra[(role, kind)]
        if role == "planner":
            return PLAN
        if kind == "critique":
            return "Looks fine."
        if role == "backend" and kind in ("write", "fix"):
            state["backend_writes"] += 1
            op = "-" if buggy_first and state["backend_writes"] == 1 else "+"
            return f"### FILE: calc.py\n```python\ndef add(a, b):\n    return a {op} b\n```\n"
        if role == "tester":
            return TESTS
        if role == "reviewer":
            state["reviews"] += 1
            if review_issue and state["reviews"] == 1:
                return "ISSUE: calc.py | add subtracts; it should add"
            return "NO ISSUES"
        if role == "integrator":
            return "### FILE: README.md\n```markdown\n# Calc\n```\n"
        return "ok"

    return FakeLLM(script)


def test_team_builds_passing_project(tmp_path):
    res = run_team("add two numbers", DEFAULT_PLAN, make_llm(), tmp_path, PY, node=None)
    assert res.tests.passed == res.tests.total == 1
    assert res.run_check.ok and res.open_issues == 0
    assert (tmp_path / "calc.py").exists() and (tmp_path / "README.md").exists()
    assert res.calls > 0 and res.seconds >= 0


def test_review_round_fixes_bug(tmp_path):
    res = run_team("add two numbers", DEFAULT_PLAN, make_llm(buggy_first=True, review_issue=True), tmp_path, PY, node=None)
    assert res.tests.passed == res.tests.total == 1
    assert any(e["kind"] == "fix" for e in res.board.log)
    assert res.open_issues == 0


def test_no_reviewer_uses_failing_tests_as_issues(tmp_path):
    plan = TeamPlan(("backend",), {}, 1, False, {}).validated()
    res = run_team("add two numbers", plan, make_llm(buggy_first=True), tmp_path, PY, node=None)
    assert res.tests.passed == 1  # fixed from the failing-test issue alone


def test_unassigned_files_go_to_integrator(tmp_path):
    plan_text = "## Plan\n- x\n## Files\n- calc.py | frontend | not in team\n"
    integrator_write = "### FILE: calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
    llm = make_llm(extra={("planner", "plan"): plan_text, ("integrator", "write"): integrator_write})
    res = run_team("add", DEFAULT_PLAN, llm, tmp_path, PY, node=None)
    writers = [e["role"] for e in res.board.log if e["kind"] == "write"]
    assert "integrator" in writers and "frontend" not in writers
    assert (tmp_path / "calc.py").exists()


def test_debate_adds_critique_calls(tmp_path):
    with_debate = TeamPlan(("backend", "reviewer"), {}, 0, True, {}).validated()
    without = TeamPlan(("backend", "reviewer"), {}, 0, False, {}).validated()
    a = run_team("add", with_debate, make_llm(), tmp_path / "a", PY, node=None)
    b = run_team("add", without, make_llm(), tmp_path / "b", PY, node=None)
    assert a.calls > b.calls
    assert any(e["kind"] == "debate" for e in a.board.log)


def test_unsafe_paths_from_model_never_written(tmp_path):
    evil = "### FILE: ../evil.py\n```python\nx = 1\n```\n### FILE: calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
    llm = make_llm(extra={("backend", "write"): evil})
    run_team("add", DEFAULT_PLAN, llm, tmp_path / "p", PY, node=None)
    assert not (tmp_path / "evil.py").exists()


def test_events_emitted_in_order(tmp_path):
    events = []
    run_team("add", DEFAULT_PLAN, make_llm(buggy_first=True, review_issue=True), tmp_path, PY, node=None,
             on_event=events.append)
    kinds = [e["kind"] for e in events]
    collapsed = [k for i, k in enumerate(kinds) if i == 0 or kinds[i - 1] != k]
    assert collapsed == ["plan", "write", "tests", "review", "fix", "tests", "final", "review"]


def test_models_and_temperatures_follow_plan(tmp_path):
    plan = TeamPlan(("backend",), {"backend": "large"}, 0, False, {"backend": 2}).validated()
    llm = make_llm()
    run_team("add", plan, llm, tmp_path, PY, node=None, model_tags={"small": "S", "large": "L", "embed": "E"})
    backend_calls = [c for c in llm.calls if role_of(c["system"]) == "backend"]
    assert backend_calls and all(c["model"] == "L" and c["temperature"] == 0.8 for c in backend_calls)
    assert all(c["model"] == "S" for c in llm.calls if role_of(c["system"]) == "planner")


def test_files_the_task_names_land_where_the_task_says(tmp_path):
    # Small models often nest the named module in a folder; the hidden tests then cannot import it.
    nested_plan = "## Plan\n- add\n## Files\n- calc/calc.py | backend | add\n- tests/test_calc.py | tester | tests\n"
    nested_write = "### FILE: calc/calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
    llm = make_llm(extra={("planner", "plan"): nested_plan, ("backend", "write"): nested_write})
    res = run_team("Write a Python module `calc.py` with add(a, b).", DEFAULT_PLAN, llm, tmp_path, PY, node=None)
    assert (tmp_path / "calc.py").exists() and not (tmp_path / "calc" / "calc.py").exists()
    assert "calc.py" in res.board.assignments and res.tests.passed == 1


def test_test_files_pytest_would_skip_are_renamed(tmp_path):
    bad_name = TESTS.replace("tests/test_calc.py", "tests/calc.py")
    res = run_team("add two numbers", DEFAULT_PLAN, make_llm(extra={("tester", "tests"): bad_name}), tmp_path, PY,
                   node=None)
    assert (tmp_path / "tests" / "test_calc.py").exists() and not (tmp_path / "tests" / "calc.py").exists()
    assert res.tests.passed == res.tests.total == 1


def test_files_assigned_to_non_coding_roles_go_to_the_integrator(tmp_path):
    plan = "## Plan\n- add\n## Files\n- calc.py | planner | add\n- tests/test_calc.py | tester | tests\n"
    code = "### FILE: calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
    res = run_team("add two numbers", DEFAULT_PLAN,
                   make_llm(extra={("planner", "plan"): plan, ("integrator", "write"): code}), tmp_path, PY, node=None)
    first_build = [e for e in res.board.log if e["round"] == 0 and e["kind"] == "write"]
    assert [e["role"] for e in first_build][0] == "integrator" and "calc.py" in first_build[0]["files"]
    assert all(e["role"] != "planner" for e in first_build)


def test_placeholder_paths_land_in_the_project_root(tmp_path):
    code = "### FILE: relative/path/to/calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
    run_team("add two numbers", DEFAULT_PLAN, make_llm(extra={("backend", "write"): code}), tmp_path, PY, node=None)
    assert (tmp_path / "calc.py").exists() and not (tmp_path / "relative").exists()


def test_tester_is_reminded_of_plain_inputs_last(tmp_path):
    # The system-prompt rule alone was ignored by the 1.5B tester (it copied the array-only code it was shown),
    # so the reminder is repeated at the end of the message, right before it writes.
    seen = []
    base = make_llm()

    def script(system, messages):
        if role_of(system) == "tester" and kind_of(messages) == "tests":
            seen.append(messages[-1]["content"])
        return base.script(system, messages)

    run_team("add two numbers", DEFAULT_PLAN, FakeLLM(script), tmp_path, PY, node=None)
    assert seen and seen[0].rstrip().endswith("Write the tests.")
    tail = seen[0][-400:]
    assert "plain Python" in tail and "np.array" in tail


def test_python_coders_are_reminded_to_accept_plain_inputs_on_write_and_fix(tmp_path):
    # Tuned children wrote numpy code that assumed array input (points.shape) and crashed on the plain lists
    # the hidden tests pass; the coder is told to convert with np.asarray, at the end of each write/fix message.
    seen = []
    base = make_llm(buggy_first=True, review_issue=True)

    def script(system, messages):
        role, kind = role_of(system), kind_of(messages)
        if kind in ("write", "fix"):
            seen.append((role, kind, messages[-1]["content"][-500:]))
        return base.script(system, messages)

    run_team("add two numbers", DEFAULT_PLAN, FakeLLM(script), tmp_path, PY, node=None)
    backend = [(k, tail) for r, k, tail in seen if r == "backend"]
    assert {k for k, _ in backend} == {"write", "fix"}
    assert all("np.asarray" in tail and "plain Python" in tail for _, tail in backend)
    assert "np.asarray" in system_prompt("backend")


def test_frontend_is_not_given_the_numpy_reminder(tmp_path):
    seen = []
    plan = "## Plan\n- page\n## Files\n- logic.js | frontend | logic\n- tests/test_calc.py | tester | tests\n"
    base = make_llm(extra={("planner", "plan"): plan})

    def script(system, messages):
        if role_of(system) == "frontend":
            seen.append(messages[-1]["content"])
        return base.script(system, messages)

    run_team("a page", WEB_PLAN, FakeLLM(script), tmp_path, PY, node=None)
    assert seen and not any("np.asarray" in m for m in seen)


def test_tester_is_asked_again_when_pytest_finds_no_tests(tmp_path):
    jest = "### FILE: tests/test_calc.js\n```js\ndescribe('add', () => {});\n```\n"
    res = run_team("add two numbers", DEFAULT_PLAN, make_llm(extra={("tester", "tests"): jest}), tmp_path, PY,
                   node=None)
    retries = [e for e in res.board.log if e["role"] == "tester" and e["kind"] == "retry"]
    assert len(retries) == 1 and res.tests.passed == res.tests.total == 1


def test_a_test_file_that_cannot_load_goes_back_to_the_tester(tmp_path):
    broken = "### FILE: tests/test_calc.py\n```python\nfrom frontend import add\n\ndef test_add():\n    assert add(2, 3) == 5\n```\n"
    no_reviewer = TeamPlan(("planner", "backend", "tester", "integrator"), {}, 1, False, {}).validated()
    llm = make_llm(extra={("tester", "tests"): broken, ("tester", "retry"): broken})
    res = run_team("add two numbers", no_reviewer, llm, tmp_path, PY, node=None)
    fixes = [e["role"] for e in res.board.log if e["kind"] == "fix"]
    assert fixes == ["tester"] and res.tests.passed == res.tests.total == 1


def test_page_logic_that_cannot_be_tested_is_flagged(tmp_path):
    from prometheus.forge.team import page_logic_issues
    (tmp_path / "index.html").write_text("<p id='t'></p>", encoding="utf-8")
    (tmp_path / "logic.js").write_text("function f() { document.getElementById('t').textContent = 1; }\n",
                                       encoding="utf-8")
    issues = dict(page_logic_issues(tmp_path))
    assert "exports nothing" in issues["logic.js"] and "document" in issues["logic.js"]
    (tmp_path / "logic.js").write_text("export function f(n) { return n + 1; }\n", encoding="utf-8")
    assert page_logic_issues(tmp_path) == []


def test_python_projects_have_no_page_logic_issues(tmp_path):
    from prometheus.forge.team import page_logic_issues
    (tmp_path / "calc.py").write_text("x = 1\n", encoding="utf-8")
    assert page_logic_issues(tmp_path) == []


def test_without_a_reviewer_missing_tests_and_page_logic_still_count_as_open(tmp_path):
    page = ("### FILE: index.html\n```html\n<p id='t'></p>\n```\n"
            "### FILE: logic.js\n```js\nfunction f() { document.title = 'x'; }\n```\n")
    no_reviewer = TeamPlan(("planner", "backend", "tester", "integrator"), {}, 0, False, {}).validated()
    llm = make_llm(extra={("backend", "write"): page, ("tester", "tests"): "none", ("tester", "retry"): "none"})
    res = run_team("a page", no_reviewer, llm, tmp_path, PY, node=None)
    assert res.tests.total == 0 and res.open_issues == 2  # no tests + logic.js


def test_every_child_call_is_recorded(tmp_path):
    res = run_team("add two numbers", DEFAULT_PLAN, make_llm(), tmp_path, PY, node=None)
    calls = res.board.calls
    assert len(calls) == res.calls
    assert {"role", "kind", "model", "system", "user", "reply"} <= set(calls[0])
    assert calls[0]["role"] == "planner" and calls[0]["user"].startswith("KIND: plan")
    assert res.board.to_dict()["calls"] == calls
