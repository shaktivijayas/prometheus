Write a Python module `dedupe.py` with `dedupe(lines, ignore_case=False) -> list[str]` that removes repeated lines,
keeping the first occurrence of each and the original order. With `ignore_case=True`, lines that differ only in
case count as repeats (the first spelling is kept). Surrounding whitespace is ignored when comparing.
