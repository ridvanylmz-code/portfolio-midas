"""Bilanço sürprizi ve tahmin değişimi (scripts/beklenti.py, docs/beklenti.js)."""
import json
import shutil
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import beklenti as B  # noqa: E402

BUGUN = date(2026, 12, 28)


def tv(**k):
    return {"close": 60, "earnings_release_date": datetime(2026, 11, 9, tzinfo=timezone.utc).timestamp(), "revenue_fq": 268e6, "revenue_forecast_fq": 257e6, **k}


def test_sifira_yakin_karda_yuzde_patlamaz():
    assert B.sinif(B.kar_farki(.01, .001, 60), 5) == 0 and B.sinif(B.kar_farki(-2.44, -.37, 20), 5) == -1
    assert B.kar_farki(None, 1, 60) is None and B.kar_farki(float("nan"), 1, 60) is None


def test_zarar_azalmasi_yukselis_sayilir():
    assert B.tahmin_yonu([[-1, -1.5, -2], None], 60) == "yukari" and B.tahmin_yonu([[-2, None, -1], [1, 1, 1]], 60) == "asagi"
    assert B.tahmin_yonu([[2, 1, 1], [1, 2, 2]], 60) == "karisik" and B.tahmin_yonu([[1, 1, None], None], 60) is None


def test_yahoo_sifiri_eksik_ve_az_analist():
    o = B.birlestir({"close": 20}, {"tahmin": [[0.0, 0.0, 1.83], [.48, .48, .51]], "analist": [1, 2]}, BUGUN)
    assert o["tahmin"][0] is None and o["az"] and o["yon"] == "asagi"
    assert "satis" not in B.birlestir(tv(revenue_fq=0, revenue_forecast_fq=111e3, earnings_per_share_fq=1, earnings_per_share_forecast_fq=1), {}, BUGUN)["son"]


def test_birlestir_celiski_eski_bilanco_ve_bos():
    o = B.birlestir(tv(earnings_per_share_fq=.47, earnings_per_share_forecast_fq=-.1), {"ceyrek": [["2026-09-30", -.5, -.1]]}, BUGUN)
    assert o["celiski"] and o["son"]["satis"][2:] == [4.3, 1]
    assert "son" not in (B.birlestir(tv(earnings_release_date=1.7e9, price_target_average=90, recommendation_total=5), {}, BUGUN))      # eski bilanço gösterilmez
    assert B.birlestir({"close": 3}, {"ceyrek": [["2014-03-31", 0, 0]], "tahmin": [[None] * 3, None]}, BUGUN) is None                    # BIST'te analistsiz hisse


@pytest.mark.skipif(shutil.which("node") is None, reason="node yok")
def test_takvim_etiketi():
    k = "global.window={};require(%s);var e=window.BeklentiView.etiket;console.log(JSON.stringify([e({symbols:{A:{yon:'asagi'}}},'A'),e({symbols:{A:{yon:'yatay'}}},'A'),e(null,'A')]))" % json.dumps(str(ROOT / "docs/beklenti.js"))
    assert json.loads(subprocess.run(["node", "-e", k], capture_output=True, text=True, check=True).stdout) == [["kâr tahmini düşüyor", "dn"], None, None]
