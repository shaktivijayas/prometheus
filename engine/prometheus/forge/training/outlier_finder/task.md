Write a Python module `outliers.py` with `iqr_outliers(xs) -> list[int]`: indexes of values below Q1 - 1.5 * IQR
or above Q3 + 1.5 * IQR, where Q1 and Q3 are numpy's default (linear) 25th and 75th percentiles. Fewer than 4
values gives `[]`.
