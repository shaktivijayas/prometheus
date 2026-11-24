import pytest

from csv_summary import summarize

def test_summarize(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("name,age,score\na,10,1.5\nb,20,2.5\n", encoding="utf-8")
    out = summarize(str(p))
    assert set(out) == {"age", "score"}
    assert out["age"] == {"min": 10, "max": 20, "mean": 15}
    assert out["score"]["mean"] == pytest.approx(2.0)
