Write a Python module `ini.py` with `parse_ini(text) -> dict` that reads INI text into `{section: {key: value}}`.
Sections look like `[name]`; entries are `key = value` with whitespace trimmed; lines starting with `;` or `#`
and blank lines are ignored. Entries before any section go under the section `""`.
