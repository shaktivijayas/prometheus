from prometheus.forge.roles import anchor_path, named_files


def test_named_files_finds_backticked_file_names():
    task = "Write `wordcount.py` with `count_words(text) -> int`; the page `index.html` loads `js/logic.js`."
    assert named_files(task) == {"wordcount.py", "index.html", "js/logic.js"}


def test_anchor_path_moves_a_nested_copy_of_a_named_file():
    named = {"wordcount.py", "js/logic.js"}
    assert anchor_path("wordcount/wordcount.py", named) == "wordcount.py"
    assert anchor_path("src/js/logic.js", named) == "js/logic.js"
    assert anchor_path("wordcount.py", named) == "wordcount.py"
    assert anchor_path("helpers.py", named) == "helpers.py"
    assert anchor_path("tests/wordcount.py", named) == "tests/wordcount.py"  # tests stay where the tester put them


def test_pytest_name_makes_test_files_collectable():
    from prometheus.forge.roles import pytest_name
    assert pytest_name("tests/tipcalc.py") == "tests/test_tipcalc.py"
    for keep in ("tests/test_x.py", "tests/x_test.py", "tests/conftest.py", "tests/__init__.py", "tipcalc.py",
                 "tests/data.json", "tests/helpers/test_y.py"):
        assert pytest_name(keep) == keep


def test_pytest_name_drops_extra_dots_pytest_cannot_import():
    from prometheus.forge.roles import pytest_name
    assert pytest_name("tests/test_index.html.py") == "tests/test_index_html.py"
    assert pytest_name("tests/logic.js.py") == "tests/test_logic_js.py"
    assert pytest_name("tests/logic.test.py") == "tests/logic_test.py"  # pytest collects *_test.py too
    assert pytest_name("tests/test_my-app.py") == "tests/test_my_app.py"


def test_dotted_test_file_name_is_collected_and_run(tmp_path):
    import subprocess
    import sys
    from prometheus.forge.roles import pytest_name
    f = tmp_path / pytest_name("tests/test_index.html.py")
    f.parent.mkdir()
    f.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(f.parent)], cwd=tmp_path,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and "1 passed" in r.stdout, r.stdout + r.stderr


def test_placeholder_folders_copied_from_the_format_example_are_dropped():
    from prometheus.forge.roles import strip_placeholder
    assert strip_placeholder("relative/path/to/index.html") == "index.html"
    assert strip_placeholder("relative/path/to/tests/test_x.py") == "tests/test_x.py"
    assert strip_placeholder("path/to/logic.js") == "logic.js"
    assert strip_placeholder("relative/logic.js") == "logic.js"
    assert strip_placeholder("src/path/to/x.py") == "src/path/to/x.py"  # only a leading placeholder
