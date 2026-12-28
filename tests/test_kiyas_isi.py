"""Sektör kıyası (kiyas.py), haftalık sıra (sektor_sira.py) ve ısı tablosu (isi.js)."""
import json
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kiyas as K  # noqa: E402
import sektor_sira as S  # noqa: E402

NODE = shutil.which("node")


def r(n, fk, ind="A", sek="X", **k):
    return dict(name=n, industry=ind, sector=sek, price_earnings_ttm=fk, **k)


def test_kiyas_yonu_ve_zarar():
    R = [r(f"B{i}", 10 + i, operating_margin=i) for i in range(9)]
    o = K.uret(R + [r("T", 5, operating_margin=100)], ["T"], "abd")["T"]
    assert o["n"] == 9 and o["olcu"]["fk"] == [5, 14, 100, 9] and o["olcu"]["marj"][2] == 100       # düşük F/K ve yüksek marj iyidir
    o = K.kiyasla(r("T", -5, operating_margin=-3), R, 8)
    assert o["fk"][0] is None and o["fk"][2] is None and o["marj"][2] == 0                          # zarar: F/K ile kıyaslanmaz


def test_az_benzer_varsa_ana_sektor_o_da_yoksa_bos():
    R = [r(f"B{i}", 10 + i, ind="A" if i < 3 else "C", operating_margin=i) for i in range(9)]
    assert K.uret(R + [r("T", 5, operating_margin=1)], ["T"], "abd")["T"]["grup"] == "X"
    assert K.uret(R[:4] + [r("T", 5, operating_margin=1)], ["T"], "abd") == {}


def test_sira_turlere_ayri_ve_canli_kayit_korunur(tmp_path):
    p = tmp_path / "s.json"
    a = S.sirala([dict(sym="A", kind="sektör", rs=1), dict(sym="B", kind="tema", rs=9), dict(sym="C", kind="sektör", rs=5), dict(sym="D", kind="tema", rs=None)])
    assert a == {"C": [1, 5], "A": [2, 1], "B": [1, 9]}
    S.ekle("abd", "2026-12-24", a, yol=p); S.ekle("abd", "2026-12-24", {}, geriye=True, yol=p); S.ekle("abd", "2026-12-18", {"A": [1, 2]}, geriye=True, yol=p)
    d = json.loads(p.read_text()); assert d["haftalar"]["2026-12-24"] == {"C": [1, 5], "A": [2, 1], "B": [1, 9]} and d["geriye"] == ["2026-12-18"]


def test_perf_gelecegi_kullanmaz():
    g = date(2026, 12, 18); K0 = [(g - timedelta(days=i), 100.0 + (i == 0) * 10) for i in range(200, -1, -1)]
    assert S.perf(K0 + [(g + timedelta(days=3), 999.0)], g) == S.perf(K0, g) and round(S.perf(K0, g)["w"], 6) == 10
    assert S.perf(K0[-20:], g)["m6"] is None and S.ay_geri(date(2026, 3, 31), 1) == date(2026, 2, 28)


@pytest.mark.skipif(NODE is None, reason="node yok")
def test_isi_dort_hafta_oncesi():
    k = "global.window={};global.document={};require(%s);var I=window.IsiView,H={};['2026-11-20','2026-11-27','2026-12-04','2026-12-24'].forEach(function(g){H[g]={}});" % json.dumps(str(ROOT / "docs/isi.js"))
    k += "console.log(JSON.stringify([I.once({haftalar:H},'2026-12-24').gun,I.once({haftalar:{'2026-12-24':{}}},'2026-12-28'),I.once(null,'2026-12-28'),I.sy(-0.04),I.sy(12.4),I.sy(-3.25)]))"
    assert json.loads(subprocess.run([NODE, "-e", k], capture_output=True, text=True, check=True).stdout) == ["2026-11-27", None, None, "0,0", "+12", "−3,3"]


def test_hatali_kaynak_bilancoyla_duzelir():
    x = r("W", None, price_sales_ratio=505, price_book_ratio=81, debt_to_equity=1.2, total_revenue_yoy_growth_ttm=4450, market_cap_basic=368e6)
    f = dict(total_revenue_ttm=98e6, equity=394e6, debt_to_equity=.1, total_revenue_yoy_growth_ttm=40.1, currency="USD")
    y, d = K.duzelt(x, f, "abd")
    assert round(y["price_sales_ratio"], 1) == 3.8 and round(y["price_book_ratio"], 2) == .93 and y["debt_to_equity"] == .1 and y["total_revenue_yoy_growth_ttm"] == 40.1 and len(d) == 4
    assert K.duzelt({**x, "price_sales_ratio": 4, "price_book_ratio": 1, "total_revenue_yoy_growth_ttm": 41}, f, "abd")[1] == []      # yakınsa dokunma
    assert K.duzelt(dict(total_revenue_yoy_growth_ttm=557), dict(total_revenue_yoy_growth_ttm=-2.5), "bist")[0]["total_revenue_yoy_growth_ttm"] is None
    assert K.duzelt(x, None, "abd") == (x, [])
    eski = {**f, "period": "2025-12-31"}
    assert K.duzelt(x, eski, "abd", date(2026, 12, 28))[1] == [] and len(K.duzelt(x, {**f, "period": "2026/9"}, "abd", date(2026, 12, 28))[1]) == 4
