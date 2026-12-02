import pytest

from csv_summary import summarize


def write(tmp_path, text):
    p = tmp_path / "d.csv"
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_only_numeric_columns(tmp_path):
    out = summarize(write(tmp_path, "name,age,score\na,10,1.5\nb,20,2.5\n"))
    assert set(out) == {"age", "score"}


def test_integer_column(tmp_path):
    out = summarize(write(tmp_path, "name,age,score\na,10,1.5\nb,20,2.5\n"))
    assert out["age"] == {"min": 10, "max": 20, "mean": 15}


def test_float_column(tmp_path):
    out = summarize(write(tmp_path, "name,age,score\na,10,1.5\nb,20,2.5\n"))
    assert out["score"]["min"] == pytest.approx(1.5) and out["score"]["max"] == pytest.approx(2.5)
    assert out["score"]["mean"] == pytest.approx(2.0)


def test_column_with_one_non_numeric_value_left_out(tmp_path):
    out = summarize(write(tmp_path, "a,b\n1,2\nx,3\n"))
    assert set(out) == {"b"}


def test_negative_numbers(tmp_path):
    out = summarize(write(tmp_path, "t\n-5\n5\n0\n"))
    assert out["t"]["min"] == -5 and out["t"]["max"] == 5 and out["t"]["mean"] == pytest.approx(0)


def test_single_row(tmp_path):
    out = summarize(write(tmp_path, "v\n7\n"))
    assert out["v"]["min"] == 7 and out["v"]["max"] == 7 and out["v"]["mean"] == pytest.approx(7)
