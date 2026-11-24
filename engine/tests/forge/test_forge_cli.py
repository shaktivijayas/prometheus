import json
import sys
from pathlib import Path

import pytest

from prometheus import cli
from prometheus.forge import service
from prometheus.forge.llm import ForgeSetupError
from tests.forge.test_team import make_llm


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("PROMETHEUS_FORGE_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(service, "make_llm", lambda: make_llm())
    monkeypatch.setattr(service, "toolchain", lambda home=None: (Path(sys.executable), None))
    return tmp_path / "home"


def test_forge_cli_runs_with_fake_llm(home, capsys):
    cli.main(["forge", "add two numbers", "--plan", "default"])
    out = capsys.readouterr().out
    rec = json.loads((home / "tasks" / "T0001" / "task.json").read_text())
    assert rec["status"] == "done" and rec["parts"]["passed"] == 1 and 0 < rec["score"] <= 1
    assert (home / "tasks" / "T0001" / "project" / "calc.py").exists()
    assert "T0001" in out and "tests 1/1" in out


def test_forge_rate_and_list(home, capsys):
    cli.main(["forge", "add two numbers", "--plan", "default"])
    cli.main(["forge-rate", "T0001", "down"])
    cli.main(["forge-list"])
    out = capsys.readouterr().out
    assert json.loads((home / "tasks" / "T0001" / "task.json").read_text())["rating"] == -1
    assert "T0001" in out.splitlines()[-1]


def test_out_dir_copy_and_must_not_exist(home, tmp_path, capsys):
    out = tmp_path / "myproj"
    cli.main(["forge", "add two numbers", "--plan", "default", "--out", str(out)])
    assert (out / "calc.py").exists()
    with pytest.raises(SystemExit) as e:
        cli.main(["forge", "again", "--out", str(out)])
    assert e.value.code == 2
    assert "already exists" in capsys.readouterr().err


def test_forge_cli_setup_error_is_one_line(home, monkeypatch, capsys):
    def broken():
        raise ForgeSetupError("cannot reach Ollama; start it: `ollama serve`")
    monkeypatch.setattr(service, "make_llm", broken)
    with pytest.raises(SystemExit) as e:
        cli.main(["forge", "x"])
    err = capsys.readouterr().err
    assert e.value.code == 2 and "ollama serve" in err and "Traceback" not in err
    assert len(err.strip().splitlines()) == 1


def test_forge_setup_reports_status(home, monkeypatch, capsys):
    class Client:
        def check(self, required):
            raise ForgeSetupError("missing models: `ollama pull qwen2.5-coder:7b`")
    monkeypatch.setattr(service, "ollama_client", lambda: Client())
    with pytest.raises(SystemExit) as e:
        cli.main(["forge-setup"])
    assert e.value.code == 2 and "ollama pull qwen2.5-coder:7b" in capsys.readouterr().err
