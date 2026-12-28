"""Yeni hisse ekranı (docs/yeni.js, deneme): takılınan adım, eleme nedenleri, risk sınırı."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

D = Path(__file__).resolve().parent.parent / "docs"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node yok")

SAG = dict(soru=["iyi"] * 5, sulanma="Düşük", close=100, stop_atr=90, rs=10, g="A", gn="Yazılım", engel=[])


def calis(x):
    k = "global.window={};require(%s);var R=window.YeniView.hesapla(%s);console.log(JSON.stringify(R))" % (json.dumps(str(D / "yeni.js")), json.dumps(x))
    return json.loads(subprocess.run(["node", "-e", k], capture_output=True, text=True, check=True).stdout)


def girdi(liste, bench="SPY", kod="nötr", nakit=5000, sat=(), verdict="Ol", eq=25000):
    return {"bench": bench, "P": {"portfolio": {"ELDE": {"shares": 1}}}, "book": {"eq": eq, "cash": nakit, "cashPct": nakit / eq * 100, "rows": [{"t": "ELDE", "v": 8000}]}, "sat": list(sat),
            "BEK": {"symbols": {"DUSEN": {"yon": "asagi"}, "IYI": {"yon": "yukari"}, "AZ": {"yon": "asagi", "az": True}}},
            "M": {"regime": {"kural": {"kod": kod, "ad": kod}, "cash_target": [20, 40]} if nakit else {}, "groups": [{"sym": "A", "name": "Yazılım", "verdict": verdict, "rs": {"score": 5}}],
                  "stocks": {"ELDE": {"group": "B"}}, "tarama": {"liste": [{**SAG, **q} for q in liste]}}}


def test_nakit_ve_bekleyen_satis_durdurur():
    x = girdi([{"t": "IYI"}], nakit=1200, sat=[{"t": "ELDE", "tam": True}])
    R = calis(x)
    assert R["dur"]["d"] == "Önce satış" and "nakit %37" in R["adimlar"][0]["alt"] and [o["q"]["t"] for o in R["aday"]] == ["IYI"]
    assert calis(girdi([], nakit=1200))["dur"]["d"] == "Nakit yetersiz" and calis(girdi([], nakit=9000, kod="risk-off"))["dur"]["ad"].startswith("Ortam")
    assert calis(girdi([{"t": "IYI"}], nakit=9000))["dur"] is None


def test_eleme_nedenleri():
    L = [{"t": "ELDE"}, {"t": "DUSEN"}, {"t": "AZ"}, {"t": "IYI"}, {"t": "KOTU", "engel": ["kalite"]}, {"t": "SEK", "engel": ["sektor"]}, {"t": "UZAK", "stop_atr": 60}]
    R = calis(girdi(L, nakit=9000))
    assert {o["q"]["t"] for o in R["aday"]} == {"IYI", "AZ"}                                   # 1–2 analistin tahmini tek başına elemez
    e = {o["q"]["t"]: o["ele"] for o in R["elenen"]}
    assert set(e) == {"DUSEN", "KOTU", "SEK", "UZAK"} and "%1,9" in e["UZAK"]                  # 1.200 $ × %40 / 25.000 $


def test_bist_sektor_yalniz_uyari_ve_guclu_yoksa_bekle():
    R = calis(girdi([{"t": "X", "engel": ["sektor"]}], bench="XU100", nakit=200000, eq=600000, verdict="Uzak dur"))
    assert R["aday"][0]["uyari"][0] == "sektörü uzun vadede zayıf" and R["dur"]["ad"].startswith("Hangi sektör")


def test_portfoy_kilitliyken_calisir():
    x = girdi([{"t": "IYI"}]); x["book"] = None; x["P"] = None
    R = calis(x)
    assert R["adimlar"][0]["d"] == "Portföy kilitli" and "risk" not in R["aday"][0]
