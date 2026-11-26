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

def test_sections_and_values():
    assert parse_ini(TEXT) == {"": {"top": "1"}, "server": {"host": "example.org", "port": "8080"},
                               "db": {"name": "main"}}

def test_empty():
    assert parse_ini("") == {}
