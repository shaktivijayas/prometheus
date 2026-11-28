"""Turning model output into files, without ever writing outside the task folder.

Models return files as:

    ### FILE: path/to/file.py
    ```python
    ...
    ```
"""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

_HEADER = re.compile(r"^#{2,4}\s*FILE:\s*(?P<path>\S.*?)\s*$")
_FENCE = re.compile(r"^\s*```")


class UnsafePath(ValueError):
    pass


def parse_files(text: str) -> dict[str, str]:
    files: dict[str, str] = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = _HEADER.match(lines[i])
        if not m:
            i += 1
            continue
        path = m.group("path").split("|", 1)[0].strip("`'\" ")  # "x.html | tester | why" -> plan columns copied in
        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines) or not _FENCE.match(lines[j]):
            i += 1
            continue
        k = j + 1
        while k < len(lines) and not _FENCE.match(lines[k]):
            k += 1
        if k >= len(lines):  # unclosed fence: ignore the block
            break
        body = "\n".join(lines[j + 1:k])
        files[path] = body + "\n" if body else ""
        i = k + 1
    return files


def safe_path(root: Path, rel: str) -> Path:
    rel = (rel or "").strip()
    if not rel:
        raise UnsafePath("empty path")
    norm = rel.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        raise UnsafePath(f"absolute path not allowed: {rel}")
    parts = PurePosixPath(norm).parts
    if any(p == ".." for p in parts):
        raise UnsafePath(f"path leaves the project: {rel}")
    root = Path(root).resolve()
    target = root.joinpath(*parts).resolve()
    if target != root and root not in target.parents:
        raise UnsafePath(f"path leaves the project: {rel}")
    return target


def write_files(root: Path, files: dict[str, str]) -> list[str]:
    written = []
    for rel, content in files.items():
        try:
            target = safe_path(root, rel)
        except UnsafePath:
            continue
        if re.fullmatch(r"\s*<[^<>\n]*>\s*", content or ""):  # the format example's "<full file content>", copied
            continue
        if target.is_dir():  # a model named a folder as a file; the folder's contents matter more
            continue
        base = Path(root).resolve()
        try:
            for parent in reversed(target.relative_to(base).parents[:-1]):
                if (base / parent).is_file():  # a stray file sits where a folder is needed: the folder wins
                    (base / parent).unlink()
                    if parent.as_posix() in written:  # it was written earlier in this same reply: it is gone now
                        written.remove(parent.as_posix())
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        except OSError:  # a name the OS refuses (e.g. "what?.py" on Windows): skip that file, keep the run going
            continue
        written.append(target.relative_to(Path(root).resolve()).as_posix())
    return written
