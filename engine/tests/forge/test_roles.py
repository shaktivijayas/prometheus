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
