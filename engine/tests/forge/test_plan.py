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
