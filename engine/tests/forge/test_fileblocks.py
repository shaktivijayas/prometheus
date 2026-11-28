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


def test_a_stray_file_where_a_folder_is_needed_gives_way(tmp_path):
    from prometheus.forge.fileblocks import write_files
    (tmp_path / "tests").write_text("junk", encoding="utf-8")
    assert write_files(tmp_path, {"tests/test_x.py": "def test_x():\n    pass\n"}) == ["tests/test_x.py"]
    assert (tmp_path / "tests" / "test_x.py").is_file()


def test_a_file_that_would_replace_a_folder_is_skipped(tmp_path):
    from prometheus.forge.fileblocks import write_files
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("x", encoding="utf-8")
    assert write_files(tmp_path, {"tests": "junk", "a.py": "x = 1\n"}) == ["a.py"]
    assert (tmp_path / "tests" / "test_x.py").is_file()


def test_a_file_replaced_by_a_folder_in_the_same_reply_is_not_reported(tmp_path):
    # a reply names "tests" as a file and then "tests/test_logic.js": the folder wins, so only the real file is written
    from prometheus.forge.fileblocks import write_files
    written = write_files(tmp_path, {"tests": "junk", "tests/test_logic.js": "test('x', () => {});\n"})
    assert written == ["tests/test_logic.js"]
    assert all((tmp_path / w).is_file() for w in written)


def test_placeholder_only_blocks_are_not_written(tmp_path):
    from prometheus.forge.fileblocks import write_files
    assert write_files(tmp_path, {"path.ext": "<full file content>\n", "a.py": "x = 1\n"}) == ["a.py"]


def test_plan_columns_in_a_file_header_are_dropped(tmp_path):
    from prometheus.forge.fileblocks import parse_files, write_files
    reply = "### FILE: index.html | `tester` | HTML file for testing\n```html\n<p></p>\n```\n"
    assert write_files(tmp_path, parse_files(reply)) == ["index.html"]


def test_a_name_windows_refuses_is_skipped_not_fatal(tmp_path):
    from prometheus.forge.fileblocks import write_files
    assert write_files(tmp_path, {"what?.py": "x", "a.py": "x = 1\n"}) == ["a.py"]
