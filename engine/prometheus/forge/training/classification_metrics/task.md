Write a Python module `metrics.py` with `confusion(y_true, y_pred, labels) -> list[list[int]]` (row = true label,
column = predicted label, in the order of `labels`) and `report(y_true, y_pred, labels) -> dict` mapping each label
to `{"precision", "recall", "f1"}` (0.0 wherever a denominator is 0).
