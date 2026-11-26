import numpy as np

from prometheus.forge.plan import (DEFAULT_PLAN, OPTIONAL, PLAN_DIM, REQUIRED, ROLES, TEMPS, TeamPlan,
                                   candidate_plans, random_plan)


def test_constants():
    assert ROLES == ("planner", "architect", "frontend", "backend", "tester", "reviewer", "integrator")
    assert REQUIRED == ("planner", "tester", "integrator")
    assert OPTIONAL == ("architect", "frontend", "backend", "reviewer")
    assert TEMPS == (0.2, 0.5, 0.8)
    assert PLAN_DIM == 23


def test_default_plan():
    assert DEFAULT_PLAN.roles == ("planner", "backend", "tester", "reviewer", "integrator")
    assert set(DEFAULT_PLAN.model.values()) == {"small"}
    assert DEFAULT_PLAN.rounds == 1 and DEFAULT_PLAN.debate is False
    assert DEFAULT_PLAN.temp["planner"] == 1 and all(v == 0 for r, v in DEFAULT_PLAN.temp.items() if r != "planner")


def test_required_roles_always_present():
    p = TeamPlan(roles=("frontend", "wizard"), model={}, rounds=1, debate=False, temp={}).validated()
    assert p.roles == ("planner", "frontend", "tester", "integrator")
    assert set(p.model) == set(p.roles) and set(p.temp) == set(p.roles)
    assert all(v in ("small", "large") for v in p.model.values())


def test_rounds_clamped():
    assert TeamPlan(("planner",), {}, 9, False, {}).validated().rounds == 3
    assert TeamPlan(("planner",), {}, -1, False, {}).validated().rounds == 0


def test_vector_dim_and_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(50):
        p = random_plan(rng)
        v = p.to_vector()
        assert v.shape == (PLAN_DIM,) and v.dtype == np.float32 and np.all(np.isfinite(v))
        assert TeamPlan.from_dict(p.to_dict()) == p


def test_absent_role_has_no_model_bit():
    p = TeamPlan(("planner", "tester", "integrator"), {r: "large" for r in ROLES}, 0, False, {}).validated()
    v = p.to_vector()
    large_bits = v[4:11]
    for i, r in enumerate(ROLES):
        assert large_bits[i] == (1.0 if r in p.roles else 0.0)
    assert np.all(v[:4] == 0)  # no optional roles


def test_candidates_unique_and_start_with_default():
    c = candidate_plans(np.random.default_rng(1), n=64)
    assert c[0] == DEFAULT_PLAN
    keys = [tuple(p.to_vector().tolist()) for p in c]
    assert len(set(keys)) == len(keys) == 64


def test_default_plan_staffs_the_kind_of_project_the_task_asks_for():
    from prometheus.forge.plan import FULLSTACK_PLAN, WEB_PLAN, default_plan
    assert default_plan("build me a pomodoro timer page with start and reset") == WEB_PLAN
    assert default_plan("Build a quiz app: `index.html` shows the question") == WEB_PLAN
    assert default_plan("Write a FastAPI app in `app.py` for notes") == DEFAULT_PLAN
    assert default_plan("Write a Python module `merge.py` with deep_merge") == DEFAULT_PLAN
    assert default_plan("a web page for my notes, backed by an api server") == FULLSTACK_PLAN
    assert "frontend" in WEB_PLAN.roles and "backend" not in WEB_PLAN.roles
    assert {"frontend", "backend"} <= set(FULLSTACK_PLAN.roles)


def test_candidates_include_every_default_plan():
    from prometheus.forge.plan import FULLSTACK_PLAN, WEB_PLAN
    c = candidate_plans(np.random.default_rng(0))
    assert WEB_PLAN in c and FULLSTACK_PLAN in c


def test_plan_vector_has_tuned_flags():
    p = TeamPlan(("planner", "tester", "integrator"), {"tester": "tuned"}, 1, False, {}).validated()
    assert p.model["tester"] == "tuned" and p.to_vector().shape == (PLAN_DIM,)
    assert p.to_vector()[len(OPTIONAL) + ROLES.index("tester")] == 0.5  # small 0, tuned 0.5, large 1
    assert "tester (tuned)" in p.describe()
    assert TeamPlan.from_dict(p.to_dict()) == p


def test_random_plans_use_all_three_models():
    rng = np.random.default_rng(0)
    seen = {m for _ in range(200) for m in random_plan(rng).model.values()}
    assert seen == {"small", "tuned", "large"}
