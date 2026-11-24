from pathlib import Path

import pytest

from prometheus.forge.fileblocks import UnsafePath, parse_files, safe_path, write_files

TWO_BLOCKS = """Here is the code.

### FILE: src/app.py
```python
def add(a, b):
    return a + b
```

Some prose in between.

### FILE: index.html
```html
<h1>Hi</h1>
```
"""


def test_parse_files_reads_multiple_blocks():
    files = parse_files(TWO_BLOCKS)
    assert files == {"src/app.py": "def add(a, b):\n    return a + b\n", "index.html": "<h1>Hi</h1>\n"}


def test_parse_files_ignores_unclosed_fence_and_prose():
    text = "intro\n### FILE: ok.py\n```python\nx = 1\n```\n### FILE: broken.py\n```python\ny = 2\n"
    assert parse_files(text) == {"ok.py": "x = 1\n"}


@pytest.mark.parametrize("bad", ["../x.py", "..\\x.py", "C:\\x.py", "/etc/x", "", "a/../../x", "D:x.py"])
def test_safe_path_rejects_escape(tmp_path, bad):
    with pytest.raises(UnsafePath):
        safe_path(tmp_path, bad)


def test_safe_path_accepts_nested(tmp_path):
    p = safe_path(tmp_path, "src/app.py")
    assert p == (tmp_path / "src" / "app.py").resolve()


def test_write_files_skips_unsafe(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    written = write_files(root, {"good.py": "a = 1\n", "../evil.py": "boom\n", "sub/b.py": "b = 2\n"})
    assert sorted(written) == ["good.py", "sub/b.py"]
    assert not (tmp_path / "evil.py").exists()
    assert (root / "sub" / "b.py").read_text(encoding="utf-8") == "b = 2\n"
