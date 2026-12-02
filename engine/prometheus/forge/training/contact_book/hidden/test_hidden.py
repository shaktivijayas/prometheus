"""Hidden tests for this page task. Each check is its own test, so a build earns partial credit."""
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

HERE = Path(__file__).parent
IDS = ['name', 'phone', 'search', 'add', 'contacts']
CHECKS = ['add', 'add_new_array', 'same_digits_ignored', 'blank_name_ignored', 'search_name', 'search_name_ignores_case', 'search_digits_sorted_by_name', 'search_digits']
IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)["'](\.{1,2}/[^"']+)["']""")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.srcs, self.inline, self.module = set(), [], [], False
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "script":
            self._in_script = True
            if (a.get("type") or "").strip().lower() == "module":
                self.module = True
            if a.get("src"):
                self.srcs.append(a["src"])

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self.inline.append(data)


def page() -> Page:
    p = Page()
    p.feed(Path("index.html").read_text(encoding="utf-8"))
    return p


def _local(src: str) -> str | None:
    src = src.split("?")[0].split("#")[0]
    if not src or re.match(r"^[a-z]+:|^//", src, re.I):
        return None
    return src.lstrip("/")


def test_page_has_ids():
    assert set(IDS) <= page().ids, f"missing ids: {sorted(set(IDS) - page().ids)}"


def test_page_loads_a_module_script():
    assert page().module, 'index.html needs a <script type="module">'


def test_every_script_the_page_loads_exists():
    p, root, missing = page(), Path.cwd().resolve(), []
    todo = [(root / s, None) for s in filter(None, map(_local, p.srcs))]
    todo += [(root / rel, None) for text in p.inline for rel in IMPORT.findall(text)]
    seen = set()
    while todo:
        f, _ = todo.pop()
        f = f.resolve()
        if f in seen:
            continue
        seen.add(f)
        if not f.is_file():
            missing.append(str(f.relative_to(root)) if f.is_relative_to(root) else str(f))
            continue
        if f.suffix in (".js", ".mjs"):
            todo += [(f.parent / rel, None) for rel in IMPORT.findall(f.read_text(encoding="utf-8", errors="replace"))]
    assert not missing, f"index.html loads files that do not exist: {missing}"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("check", CHECKS)
def test_logic(check):
    r = subprocess.run(["node", str(HERE / "logic_check.mjs"), str(Path.cwd()), check], capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
