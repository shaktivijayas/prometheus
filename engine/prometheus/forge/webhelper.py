"""forge_web.py: a helper Forge puts into web projects so pytest can test a page without hand-written plumbing."""
from __future__ import annotations

from pathlib import Path

HELPER = '''"""Test helpers Forge provides for web pages (written by the harness; do not edit).

    from forge_web import js, page_ids
    assert {"start", "time"} <= page_ids()          # element ids in index.html
    assert js("format(1500)") == "25:00"            # call functions exported by logic.js
"""
import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class _Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        self.ids.update(v for k, v in attrs if k == "id" and v)


def page_ids(path="index.html"):
    """The set of element ids in the page."""
    p = _Ids()
    p.feed((ROOT / path).read_text(encoding="utf-8"))
    return p.ids


def js(expr, module="logic.js"):
    """Evaluate a JavaScript expression with every export of `module` in scope; returns the JSON result."""
    url = (ROOT / module).as_uri()
    code = (f"const m = await import({json.dumps(url)}); Object.assign(globalThis, m); "
            f"const r = await (async () => ({expr}))(); "
            "process.stdout.write(r === undefined ? 'null' : JSON.stringify(r));")
    res = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True,
                         timeout=60, cwd=ROOT)
    if res.returncode != 0:
        raise AssertionError(f"node failed on {expr!r}:\\n{res.stderr[-2000:]}")
    return json.loads(res.stdout or "null")
'''

SKIP = {"node_modules", ".venv", "venv", ".git", "__pycache__"}


def is_web(project: Path) -> bool:
    project = Path(project)
    return any(not (SKIP & set(p.relative_to(project).parts))
               for pattern in ("*.html", "*.js") for p in project.rglob(pattern))


def install(project: Path) -> bool:
    """Write forge_web.py into a web project (always the harness's own copy). Returns whether it did."""
    if not is_web(project):
        return False
    (Path(project) / "forge_web.py").write_text(HELPER, encoding="utf-8", newline="\n")
    return True
