Write a Python module `duration.py` with `parse_duration(s) -> int` that turns strings like "1h30m", "45s" or
"2h5s" into seconds (units h, m, s, each at most once, in that order), raising `ValueError` for anything else,
and `format_duration(seconds) -> str`, the inverse, which leaves out zero units ("0s" for 0).
