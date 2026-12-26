"""Haftalık stop: tatil haftasında son işlem günü haftalık kapanış sayılır; eksik veri sayılmaz."""
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "teknik" / "kod"))
import merdiven as MD  # noqa: E402


@pytest.mark.parametrize("gun,bist,beklenen", [
    ("2026-12-18", False, True),    # normal cuma
    ("2026-12-24", False, True),    # Noel cuması kapalı
    ("2026-12-23", False, False),   # perşembe işlem günü eksik
    ("2026-12-24", True, False),    # BIST 25 Aralık'ta açık
    ("2026-12-31", False, True),
    ("2026-12-31", True, True),
    ("2027-01-07", False, False),   # normal perşembe
])
def test_hafta_kapandi(gun, bist, beklenen):
    assert MD.hafta_kapandi(pd.Timestamp(gun + " 14:30", tz="UTC"), bist) is beklenen


def _yaz(tmp_path, son_gun):
    t = pd.bdate_range(end="2026-12-24", periods=250, tz="UTC") + pd.Timedelta(hours=14, minutes=30)
    d = pd.DataFrame({"t": t, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0})
    d.loc[d.t >= "2026-12-21", ["o", "h", "l", "c"]] = [90.0, 91.0, 89.0, 90.0]
    d[d.t < pd.Timestamp(son_gun, tz="UTC") + pd.Timedelta(days=1)].to_pickle(tmp_path / "AAA_1D.pkl")


def test_tatil_haftasinda_haftalik_stop_kacmaz(tmp_path):
    _yaz(tmp_path, "2026-12-24")
    M = MD.durum("AAA", False, str(tmp_path))
    assert M["1H"]["gecerli"] and M["1H"]["kapanis"] == 90.0
    assert MD.emirler("AAA", M)[0] == "SAT — TAMAMEN ÇIK (haftalık stop)"


def test_eksik_veride_haftalik_stop_tetiklenmez(tmp_path):
    _yaz(tmp_path, "2026-12-23")
    assert not MD.durum("AAA", False, str(tmp_path))["1H"]["alti"]
