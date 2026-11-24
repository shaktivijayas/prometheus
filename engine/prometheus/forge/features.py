"""What the Forge Creator sees about a task: its meaning (a local embedding) plus a few simple signals."""
from __future__ import annotations

import re

import numpy as np

from . import config
from .llm import LLM

KEYWORDS = ("web", "html", "page", "api", "server", "database", "cli", "script", "ai", "model", "chat", "data")
EMBED_DIM = 256  # nomic-embed-text v1.5 is Matryoshka-trained, so its first 256 values are a valid embedding
TASK_DIM = EMBED_DIM + len(KEYWORDS) + 1


def task_features(text: str, llm: LLM, embed_model: str | None = None) -> np.ndarray:
    emb = np.asarray(llm.embed(text or " ", embed_model or config.models()["embed"]), dtype=np.float32)
    emb = np.nan_to_num(emb[:EMBED_DIM], nan=0.0, posinf=0.0, neginf=0.0)
    if emb.shape[0] < EMBED_DIM:
        emb = np.pad(emb, (0, EMBED_DIM - emb.shape[0]))
    norm = float(np.linalg.norm(emb))
    if norm > 0:
        emb = emb / norm
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    flags = np.array([1.0 if k in words else 0.0 for k in KEYWORDS], dtype=np.float32)
    length = np.array([np.log1p(len(text or "")) / 10], dtype=np.float32)
    return np.nan_to_num(np.concatenate([emb, flags, length]).astype(np.float32))
