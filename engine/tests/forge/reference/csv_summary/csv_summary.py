import csv


def summarize(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = {}
    for col in (rows[0].keys() if rows else []):
        try:
            vals = [float(r[col]) for r in rows]
        except (TypeError, ValueError):
            continue
        out[col] = {"min": min(vals), "max": max(vals), "mean": sum(vals) / len(vals)}
    return out
