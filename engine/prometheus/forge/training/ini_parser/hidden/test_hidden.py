from ini import parse_ini

TEXT = '''
top = 1
; comment
[server]
host = example.org
port=8080
[db]
# another comment
name = main
'''


def test_whole_file():
    assert parse_ini(TEXT) == {"": {"top": "1"}, "server": {"host": "example.org", "port": "8080"},
                               "db": {"name": "main"}}


def test_section():
    assert parse_ini("[a]\nk = v\n") == {"a": {"k": "v"}}


def test_whitespace_trimmed():
    assert parse_ini("[s]\n  key   =   some value  \n") == {"s": {"key": "some value"}}


def test_entries_before_any_section():
    assert parse_ini("x = 1\n") == {"": {"x": "1"}}


def test_comments_ignored():
    assert parse_ini("; a\n# b\n[s]\nk=v\n") == {"s": {"k": "v"}}


def test_empty():
    assert parse_ini("") == {}
