import json
import socket

import numpy as np
import pytest

from prometheus.forge import config
from prometheus.forge.llm import FakeLLM, ForgeSetupError, OllamaClient, RepeatLimitError


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_ollama_check_reports_fix_when_unreachable():
    client = OllamaClient(base_url=f"http://127.0.0.1:{_free_port()}", timeout=2)
    with pytest.raises(ForgeSetupError) as err:
        client.check(["qwen2.5-coder:1.5b"])
    assert "ollama serve" in str(err.value)


def test_ollama_check_reports_missing_model(monkeypatch):
    client = OllamaClient(timeout=2)
    monkeypatch.setattr(client, "_get", lambda path: {"models": []})
    with pytest.raises(ForgeSetupError) as err:
        client.check(["qwen2.5-coder:1.5b"])
    assert "ollama pull qwen2.5-coder:1.5b" in str(err.value)


def test_ollama_check_accepts_latest_suffix(monkeypatch):
    client = OllamaClient(timeout=2)
    monkeypatch.setattr(client, "_get", lambda path: {"models": [{"name": "nomic-embed-text:latest"}]})
    client.check(["nomic-embed-text"])


def test_ollama_complete_sends_chat_request(monkeypatch):
    client = OllamaClient(timeout=2)
    seen = {}

    def fake_post(path, payload):
        seen["path"], seen["payload"] = path, payload
        return {"message": {"role": "assistant", "content": "hello"}}

    monkeypatch.setattr(client, "_post", fake_post)
    out = client.complete("be brief", [{"role": "user", "content": "hi"}], model="m", temperature=0.2, max_tokens=50)
    assert out == "hello"
    assert seen["path"] == "/api/chat"
    p = seen["payload"]
    assert p["stream"] is False and p["model"] == "m"
    assert p["messages"][0] == {"role": "system", "content": "be brief"}
    assert p["options"]["temperature"] == 0.2 and p["options"]["num_predict"] == 50


def test_ollama_complete_retries_with_repeat_penalty_after_repeat_abort(monkeypatch):
    client = OllamaClient(timeout=2)
    sent = []

    def fake_post(path, payload):
        sent.append(payload["options"])
        if len(sent) == 1:
            raise RepeatLimitError("prediction aborted, token repeat limit reached")
        return {"message": {"content": "fixed"}}

    monkeypatch.setattr(client, "_post", fake_post)
    assert client.complete("s", [{"role": "user", "content": "hi"}], model="m", temperature=0.2) == "fixed"
    assert "repeat_penalty" not in sent[0] and sent[1]["repeat_penalty"] > 1


def test_ollama_complete_returns_empty_reply_when_model_keeps_looping(monkeypatch):
    client = OllamaClient(timeout=2)

    def fake_post(path, payload):
        raise RepeatLimitError("prediction aborted, token repeat limit reached")

    monkeypatch.setattr(client, "_post", fake_post)
    assert client.complete("s", [{"role": "user", "content": "hi"}], model="m", temperature=0.2) == ""


def test_repeat_limit_http_500_is_its_own_error():
    assert issubclass(RepeatLimitError, ForgeSetupError)


def test_fake_llm_embed_deterministic():
    llm = FakeLLM(lambda system, messages: "ok", dim=64)
    a, b, c = llm.embed("web app", "e"), llm.embed("web app", "e"), llm.embed("api", "e")
    assert a.dtype == np.float32 and a.shape == (64,)
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_fake_llm_records_calls():
    llm = FakeLLM(lambda system, messages: system.upper())
    assert llm.complete("sys", [{"role": "user", "content": "x"}], model="m", temperature=0.5) == "SYS"
    assert llm.calls[0]["model"] == "m"


def test_models_env_override(monkeypatch):
    monkeypatch.setenv("PROMETHEUS_FORGE_MODELS", json.dumps({"small": "x"}))
    m = config.models()
    assert m["small"] == "x"
    assert m["large"] == "qwen2.5-coder:7b" and m["embed"] == "nomic-embed-text"


def test_forge_home_env(monkeypatch, tmp_path):
    monkeypatch.setenv("PROMETHEUS_FORGE_HOME", str(tmp_path))
    assert config.forge_home() == tmp_path
