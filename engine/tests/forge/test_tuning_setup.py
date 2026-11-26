"""Stage C training environment: everything under forge_home/tuning (on D:)."""
from pathlib import Path

from prometheus.forge.tuning import setup_env


def test_all_paths_are_under_home(tmp_path):
    for p in setup_env.paths(tmp_path).values():
        assert Path(p).is_relative_to(tmp_path / "tuning")


def test_steps_keep_temp_caches_and_weights_under_home(tmp_path):
    env = setup_env.env(tmp_path)
    for key in ("TMP", "TEMP", "PIP_CACHE_DIR", "HF_HOME"):
        assert Path(env[key]).is_relative_to(tmp_path / "tuning"), key
    cmds = [" ".join(map(str, c)) for _, c in setup_env.steps(tmp_path)]
    assert any("download.pytorch.org/whl/cu124" in c for c in cmds)
    assert any("Qwen/Qwen2.5-Coder-1.5B-Instruct" in c for c in cmds)
    assert not any("qwen2.5-coder:3b" in c.lower() or "Coder-3B" in c for c in cmds)


def test_check_reports_missing_pieces_on_empty_home(tmp_path):
    problems = setup_env.check(tmp_path)
    assert len(problems) == 3 and any("venv" in p for p in problems) and any("weights" in p for p in problems)


def test_run_setup_skips_steps_already_done(tmp_path, monkeypatch):
    ran = []
    monkeypatch.setattr(setup_env, "_done", lambda home, label: label != "base weights")
    setup_env.run_setup(tmp_path, runner=lambda cmd, env: ran.append(cmd))
    assert len(ran) == 1 and "snapshot_download" in " ".join(map(str, ran[0]))
