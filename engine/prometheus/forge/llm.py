"""Talking to local models: an Ollama client (127.0.0.1 only) and a scripted fake for tests."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from typing import Callable, Protocol

import numpy as np


class ForgeSetupError(Exception):
    """Something local is missing; the message says exactly how to fix it, in one line."""


class RepeatLimitError(ForgeSetupError):
    """Ollama aborted a reply because the model got stuck repeating itself: a bad reply, not a broken setup."""


# a retry after a repeat abort: penalise repeats so the model leaves the loop
REPEAT_RETRY = {"repeat_penalty": 1.15, "repeat_last_n": 256}


class LLM(Protocol):
    def complete(self, system: str, messages: list[dict], model: str, temperature: float,
                 max_tokens: int = 2048) -> str: ...

    def embed(self, text: str, model: str) -> np.ndarray: ...


class OllamaClient:
    def __init__(self, base_url: str = "http://127.0.0.1:11434", timeout: float = 600):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # ----- transport ------------------------------------------------------
    def _request(self, path: str, payload: dict | None) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.base_url + path, data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                return json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code == 404 and "not found" in body:
                model = (payload or {}).get("model", "<model>")
                raise ForgeSetupError(f"model {model} is not installed: run `ollama pull {model}`") from None
            if "repeat limit" in body:
                raise RepeatLimitError(f"Ollama aborted a looping reply: {body}") from None
            raise ForgeSetupError(f"Ollama returned HTTP {e.code}: {body}") from None
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
            raise ForgeSetupError(f"cannot reach Ollama at {self.base_url} ({e}); start it: `ollama serve`") from None

    def _get(self, path: str) -> dict:
        return self._request(path, None)

    def _post(self, path: str, payload: dict) -> dict:
        return self._request(path, payload)

    # ----- API ------------------------------------------------------------
    def check(self, required: list[str]) -> None:
        tags = self._get("/api/tags")
        have = set()
        for m in tags.get("models", []):
            name = m.get("name") or m.get("model") or ""
            have.add(name)
            if name.endswith(":latest"):
                have.add(name[: -len(":latest")])
        missing = [r for r in required if r not in have]
        if missing:
            raise ForgeSetupError("missing models: " + "; ".join(f"`ollama pull {m}`" for m in missing))

    def complete(self, system: str, messages: list[dict], model: str, temperature: float,
                 max_tokens: int = 2048) -> str:
        options = {"temperature": temperature, "num_predict": max_tokens, "num_ctx": 8192}
        for extra in ({}, REPEAT_RETRY):
            try:
                res = self._post("/api/chat", {
                    "model": model, "stream": False,
                    "messages": [{"role": "system", "content": system}, *messages],
                    "options": {**options, **extra},
                })
                return res.get("message", {}).get("content", "")
            except RepeatLimitError:
                continue
        return ""  # looped twice: an empty reply, so this step fails like any other bad answer

    def embed(self, text: str, model: str) -> np.ndarray:
        res = self._post("/api/embed", {"model": model, "input": text})
        vecs = res.get("embeddings") or [[]]
        return np.asarray(vecs[0], dtype=np.float32)


class FakeLLM:
    """Scripted stand-in: script(system, messages) -> reply. Deterministic hash embeddings."""

    def __init__(self, script: Callable[[str, list[dict]], str], dim: int = 768):
        self.script = script
        self.dim = dim
        self.calls: list[dict] = []

    def complete(self, system: str, messages: list[dict], model: str, temperature: float,
                 max_tokens: int = 2048) -> str:
        self.calls.append({"system": system, "messages": messages, "model": model, "temperature": temperature})
        return self.script(system, messages)

    def embed(self, text: str, model: str) -> np.ndarray:
        """Bag of hashed words: like a real embedding, texts that share words land close together."""
        vec = np.zeros(self.dim, dtype=np.float32)
        for word in re.findall(r"[a-z0-9]+", text.lower()) or [""]:
            seed = int.from_bytes(hashlib.sha256(word.encode("utf-8")).digest()[:8], "little")
            vec += np.random.default_rng(seed).standard_normal(self.dim).astype(np.float32)
        return vec
