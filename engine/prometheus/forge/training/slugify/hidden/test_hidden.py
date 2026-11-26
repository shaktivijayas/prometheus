from slug import slugify

def test_basic():
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("  Many   spaces  ") == "many-spaces"

def test_digits_and_edges():
    assert slugify("Top 10 -- Tips") == "top-10-tips"
    assert slugify("!!!") == "" and slugify("") == ""
