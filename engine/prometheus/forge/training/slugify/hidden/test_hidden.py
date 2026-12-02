from slug import slugify


def test_basic():
    assert slugify("Hello, World!") == "hello-world"


def test_runs_of_spaces():
    assert slugify("  Many   spaces  ") == "many-spaces"


def test_digits_kept():
    assert slugify("Top 10 -- Tips") == "top-10-tips"


def test_lowercases():
    assert slugify("ABC") == "abc"


def test_strips_hyphens_at_ends():
    assert slugify("--a--b--") == "a-b"


def test_all_symbols():
    assert slugify("!!!") == ""


def test_empty():
    assert slugify("") == ""
