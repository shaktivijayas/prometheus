import sys
from pathlib import Path

import numpy as np
import pytest

from prometheus.forge import service
from prometheus.forge.creator import Experience, ExperienceLog, ForgeCreator
from prometheus.forge.features import KEYWORDS, TASK_DIM, task_features
from prometheus.forge.llm import FakeLLM
from prometheus.forge.plan import DEFAULT_PLAN, random_plan
from prometheus.forge.store import TaskStore
from tests.forge.test_team import make_llm

LLM = FakeLLM(lambda s, m: "ok")


def feats(text):
    return task_features(text, LLM)


def test_features_finite_and_dim():
    f = feats("build a web page with a chat")
    assert f.shape == (TASK_DIM,) and np.all(np.isfinite(f))
    assert f[256 + KEYWORDS.index("web")] == 1.0 and f[256 + KEYWORDS.index("cli")] == 0.0
    assert feats("").shape == (TASK_DIM,)


def test_features_replace_nan():
    bad = FakeLLM(lambda s, m: "ok")
    bad.embed = lambda text, model: np.full(768, np.nan, dtype=np.float32)
    assert np.all(np.isfinite(task_features("x", bad)))


def test_default_plan_until_three_experiences():
    c = ForgeCreator(seed=0)
    rng = np.random.default_rng(0)
    plan, info = c.choose(feats("anything"), rng)
    assert plan == DEFAULT_PLAN and "default" in info["reason"]
    c.learn([Experience(f"T{i}", feats(f"t{i}").tolist(), DEFAULT_PLAN.to_dict(), 0.5) for i in range(2)])
    assert c.choose(feats("anything"), rng)[0] == DEFAULT_PLAN


def _synthetic(n, rng):
    exps = []
    for i in range(n):
        web = i % 2 == 0
        text = f"build a web page number {i}" if web else f"an api server number {i}"
        plan = random_plan(rng)
        fe, be = "frontend" in plan.roles, "backend" in plan.roles
        good = (fe and not be) if web else (be and not fe)
        exps.append(Experience(f"T{i}", feats(text).tolist(), plan.to_dict(), 0.9 if good else 0.2))
    return exps


def test_learns_which_plan_scores_higher():
    rng = np.random.default_rng(1)
    c = ForgeCreator(seed=0)
    c.learn(_synthetic(80, rng))
    web_plan, _ = c.choose(feats("build a web page for my cat"), np.random.default_rng(5), explore=False)
    api_plan, _ = c.choose(feats("an api server for my notes"), np.random.default_rng(5), explore=False)
    assert "frontend" in web_plan.roles and "backend" not in web_plan.roles
    assert "backend" in api_plan.roles and "frontend" not in api_plan.roles


def test_predictions_finite_with_identical_scores():
    rng = np.random.default_rng(2)
    c = ForgeCreator(seed=0)
    c.learn([Experience(f"T{i}", feats(f"t{i}").tolist(), random_plan(rng).to_dict(), 0.5) for i in range(6)])
    _, info = c.choose(feats("new"), rng)
    assert np.isfinite(info["pred_mean"]) and info["pred_std"] >= 0 and np.isfinite(info["ucb"])


def test_save_load_same_choice(tmp_path):
    rng = np.random.default_rng(3)
    c = ForgeCreator(seed=0)
    c.learn(_synthetic(20, rng))
    c.save(tmp_path)
    d = ForgeCreator.load(tmp_path)
    assert d.version == c.version == 1
    f = feats("build a web page")
    assert c.choose(f, np.random.default_rng(9), explore=False)[0] == d.choose(f, np.random.default_rng(9), explore=False)[0]


def test_load_missing_dir_gives_fresh(tmp_path):
    assert ForgeCreator.load(tmp_path / "none").version == 0


def test_experience_log_update(tmp_path):
    log = ExperienceLog(tmp_path)
    log.add(Experience("T0001", [0.0], DEFAULT_PLAN.to_dict(), 0.4))
    log.set_score("T0001", 0.9)
    assert ExperienceLog(tmp_path).all()[0].score == 0.9


def test_tasks_teach_the_creator_and_ratings_relearn(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "toolchain", lambda home=None: (Path(sys.executable), None))
    store = TaskStore(tmp_path)
    llm = make_llm()
    for i in range(3):
        service.run_task(f"add two numbers {i}", store, llm, service.creator_chooser(tmp_path, llm))
    assert len(ExperienceLog(tmp_path / "creator").all()) == 3
    assert ForgeCreator.load(tmp_path / "creator").version == 3
    service.rate_task(store, "T0002", -1)
    assert ForgeCreator.load(tmp_path / "creator").version == 4
    exp = {e.task_id: e for e in ExperienceLog(tmp_path / "creator").all()}
    assert exp["T0002"].score == pytest.approx(store.get("T0002").score)


def test_learning_can_be_turned_off(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "toolchain", lambda home=None: (Path(sys.executable), None))
    store = TaskStore(tmp_path)
    llm = make_llm()
    service.run_task("add", store, llm, service.creator_chooser(tmp_path, llm), learn=False)
    assert ExperienceLog(tmp_path / "creator").all() == []


def test_new_creator_uses_the_default_it_is_given():
    from prometheus.forge.plan import WEB_PLAN
    c = ForgeCreator(seed=0)
    plan, _ = c.choose(feats("a web page"), np.random.default_rng(0), default=WEB_PLAN)
    assert plan == WEB_PLAN


def test_task_detail_never_includes_calls(tmp_path, monkeypatch):  # private, like the transcript itself
    monkeypatch.setattr(service, "toolchain", lambda home=None: (Path(sys.executable), None))
    store = TaskStore(tmp_path)
    rec = service.run_task("add", store, make_llm(), service.make_chooser("default"), learn=False)
    assert store.board(rec.id)["calls"]  # saved on disk for training
    assert "calls" not in service.task_detail(store, rec.id)["board"]


def test_creator_rebuilds_when_plan_dim_changes(tmp_path, monkeypatch):
    import torch
    from prometheus.forge import creator as creator_mod
    log = ExperienceLog(tmp_path)
    for i in range(3):
        log.add(Experience(f"T{i}", feats(f"t{i}").tolist(), DEFAULT_PLAN.to_dict(), 0.5))
    with monkeypatch.context() as m:  # a checkpoint from a different plan format (nets built for 20-dim plans)
        m.setattr(creator_mod, "PLAN_DIM", 20)
        old = ForgeCreator(seed=0)
    old.version, old.n_seen = 3, 3
    path = old.save(tmp_path)
    state = torch.load(path, weights_only=False)
    state.pop("plan_dim", None)
    torch.save(state, path)
    c = ForgeCreator.load(tmp_path)
    assert c.n_seen == 3 and c.version > 3
    plan, _ = c.choose(feats("x"), np.random.default_rng(0))
    assert plan is not None
