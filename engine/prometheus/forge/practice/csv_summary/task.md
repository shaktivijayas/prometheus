Write a Python module `csv_summary.py` with `summarize(path) -> dict`. It reads a CSV file with a header row and
returns, for every numeric column, `{"min": ..., "max": ..., "mean": ...}` keyed by the column name. Columns
with any non-numeric value are left out. Use only the standard library.
