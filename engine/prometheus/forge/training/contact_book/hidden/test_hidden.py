import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

HERE = Path(__file__).parent
IDS = ['name', 'phone', 'search', 'add', 'contacts']

class Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        self.ids.update(v for k, v in attrs if k == "id")

def test_page_has_ids():
    p = Ids()
    p.feed(Path("index.html").read_text(encoding="utf-8"))
    assert set(IDS) <= p.ids

@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_logic():
    r = subprocess.run(["node", str(HERE / "logic_check.mjs"), str(Path.cwd())], capture_output=True, text=True,
                       timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
