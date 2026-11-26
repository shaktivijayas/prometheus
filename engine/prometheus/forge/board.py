"""The board: the shared, structured workspace the children read and write (no free-form chat)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .sandbox import TestReport


@dataclass
class Issue:
    id: int
    author: str
    file: str
    text: str

    def to_dict(self) -> dict:
        return {"id": self.id, "author": self.author, "file": self.file, "text": self.text}


@dataclass
class Board:
    task: str
    plan_text: str = ""
    assignments: dict[str, str] = field(default_factory=dict)  # path -> role the planner assigned
    owners: dict[str, str] = field(default_factory=dict)        # path -> role that actually wrote it
    files: dict[str, str] = field(default_factory=dict)
    tests: TestReport | None = None
    issues: list[Issue] = field(default_factory=list)
    log: list[dict] = field(default_factory=list)
    calls: list[dict] = field(default_factory=list)  # every child call, in full: private training material

    def add_log(self, round_: int | str, role: str, kind: str, content: str, **extra) -> dict:
        entry = {"round": round_, "role": role, "kind": kind, "content": content, **extra}
        self.log.append(entry)
        return entry

    def context(self, max_chars: int = 12000) -> str:
        parts = [f"TASK:\n{self.task}", f"PLAN:\n{self.plan_text or '(none yet)'}"]
        if self.files:
            parts.append("FILES:\n" + "\n".join(f"- {p} (by {self.owners.get(p, '?')})" for p in sorted(self.files)))
        head = "\n\n".join(parts)
        if len(head) >= max_chars:
            return head[: max_chars - 15] + "\n[truncated]"
        out = head
        for path in sorted(self.files):
            block = f"\n\n--- {path} ---\n{self.files[path]}"
            room = max_chars - len(out)
            if room <= 40:
                break
            if len(block) > room:
                block = block[: room - 14] + "\n[truncated]"
            out += block
        return out[:max_chars]

    def to_dict(self) -> dict:
        return {"task": self.task, "plan_text": self.plan_text, "assignments": dict(self.assignments),
                "owners": dict(self.owners), "files": dict(self.files),
                "tests": self.tests.to_dict() if self.tests else None,
                "issues": [i.to_dict() for i in self.issues], "log": list(self.log), "calls": list(self.calls)}
