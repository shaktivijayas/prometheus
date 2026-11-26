"""Training examples: child calls from work that passed, as chat triples in <home>/tuning/examples.jsonl."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def from_calls(calls: list[dict], source: str) -> list[dict]:
    """Every call of a passing attempt, except reviewer replies that raised issues (they may be false alarms)."""
    out = []
    for c in calls:
        if c["role"] == "reviewer" and c["reply"].strip() != "NO ISSUES":
            continue
        messages = [{"role": "system", "content": c["system"]}, {"role": "user", "content": c["user"]},
                    {"role": "assistant", "content": c["reply"]}]
        digest = hashlib.sha256("\x1f".join(m["content"] for m in messages).encode("utf-8")).hexdigest()
        out.append({"messages": messages, "role": c["role"], "model": c["model"], "source": source, "id": digest})
    return out


def _eligible(rec) -> bool:
    if rec.rating == -1:  # thumbs down: never trained on
        return False
    if rec.rating == 1:
        return True
    p = rec.parts or {}
    return p.get("total", 0) > 0 and p.get("passed") == p.get("total")


def from_real_tasks(store) -> list[dict]:
    """The owner's own tasks that passed all their tests or got a thumbs-up (only those with recorded calls)."""
    out = []
    for rec in store.all():
        board = store.board(rec.id) or {}
        if _eligible(rec) and board.get("calls"):
            out += from_calls(board["calls"], f"real:{rec.id}")
    return out


def ids_in(path: Path) -> set[str]:
    p = Path(path)
    if not p.exists():
        return set()
    return {json.loads(line)["id"] for line in p.read_text(encoding="utf-8").splitlines() if line.strip()}


def append(path: Path, new: list[dict]) -> int:
    """Append examples whose id is not in the file yet; returns how many were added."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    seen, added = ids_in(p), 0
    with p.open("a", encoding="utf-8") as f:
        for e in new:
            if e["id"] not in seen:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
                seen.add(e["id"])
                added += 1
    return added
