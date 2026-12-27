"""Hisse taraması (scripts/hisse_tarama.py) ve ekranı (docs/tarama.js). Uydurma veri."""
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import market  # noqa: E402
import hisse_tarama as tarama  # noqa: E402

NODE = shutil.which("node")


def test_is_gunu_farki_tatil_ve_hafta_sonu():
    f = tarama.is_gunu_farki
    assert f(date(2026, 12, 24), date(2026, 12, 28), "abd") == 1        # 25 Aralık tatil, 26–27 hafta sonu
    assert f(date(2026, 12, 28), date(2026, 12, 30), "bist") == 2 and f(date(2026, 12, 28), date(2026, 12, 27), "abd") == -1


def _c(t, k, g="G", **x):
    return dict({"t": t, "name": t, "close": 100, "rs": k, "trend": 6, "_k": k}, **x), dict(EMA20=98, ATR=2)


def _h(*L):
    h = tarama.Huni()
    for g, c, x in L:
        h.ekle(g, c, x)
    return h


def test_etiketler(monkeypatch):
    d = {"docs/data/dilution.json": {"tickers": {"A": {"risk": "Yüksek"}, "B": {"risk": "Düşük"}}},
         "docs/data/karne.json": {"symbols": {"B": {"sorular": [{"sonuc": s} for s in ("zayif", "zayif", "zayif", "iyi", "yok")]}}},
         "docs/bist/data/karne.json": {"symbols": {"A": {"sorular": [], "eksi": ["Son 12 ayda bedelli sermaye artırımı var"]}}}}
    monkeypatch.setattr(tarama, "_oku", lambda p: d.get(p, {}))
    L = [("G", *_c("A", 9)), ("Z", *_c("B", 8, earn_next="2026-12-29")), ("G", _c("C", 7)[0], dict(EMA20=90, ATR=2)), ("G", *_c("D", 6))]
    gm = {"G": dict(name="Güçlü", close=11, sma200=10), "Z": dict(name="Zayıf", close=9, sma200=10)}
    r = {x["t"]: x for x in tarama.uret(_h(*L), gm, "abd", date(2026, 12, 28))["liste"]}
    assert r["A"]["engel"] == ["sulanma"] and r["B"]["engel"] == ["sektor", "bilanco", "kalite"] and r["C"]["engel"] == ["uzamis"] and r["D"]["engel"] == []
    assert r["D"]["sulanma"] is None
    b = {x["t"]: x for x in tarama.uret(_h(*L), gm, "bist", date(2026, 12, 28))["liste"]}
    assert b["A"]["engel"] == ["sulanma"]


def test_ayni_hisse_bir_kez_ve_grup_siniri():
    h = _h(*[("G", *_c(f"T{i}", 50 - i)) for i in range(6)], ("Y", *_c("T0", 99)))
    L = tarama.uret(h, {}, "abd", date(2026, 12, 28))["liste"]
    assert [x["t"] for x in L] == ["T0", "T1", "T2", "T3", "T4"] and L[0]["g"] == "Y"


def _satir(name, **k):
    return {**dict(name=name, industry="X", sector="S", close=100, average_volume_10d_calc=1e7, ATR=3, ADX=20, RSI=60, EMA20=95, EMA50=90, SMA50=88, SMA200=70,
                   market_cap_basic=5e9, **{"EMA20|1W": 90, "SMA50|1W": 80, "RSI|1W": 60, "Perf.W": 5, "Perf.1M": 10, "Perf.3M": 20, "Perf.6M": 30}), **k}


def test_huni_her_adimi_sayar(monkeypatch):
    big = [_satir("OK"), _satir("BNK", industry="Bank"), _satir("AZ", average_volume_10d_calc=10), _satir("DONUK", ATR=.3), _satir("DUSUS", close=60), _satir("GERI", **{"Perf.W": -9, "Perf.1M": -9, "Perf.3M": -9, "Perf.6M": -9}), _satir("YENI", SMA200=None), _satir("P/X")]
    monkeypatch.setattr(market.tvscan, "screen", lambda *a, **k: big)
    monkeypatch.setattr(market.tvscan, "fetch", lambda *a, **k: {})
    h = tarama.Huni()
    market.build_picks(dict(sector_group={"S": "G"}, picks=dict(exclude_industries=["Bank"])), {"G": dict(sym="G", perf={})}, {"w": 0, "m1": 0, "m3": 0, "m6": 0}, set(), h)
    s = [len(x) for x in h.s]
    assert s[:4] == [7, 6, 5, 4] and "DUSUS" not in h.s[4] and "GERI" not in h.s[5] and set(h.aday) == {"OK"}


@pytest.mark.skipif(NODE is None, reason="node yok")
def test_takvim_ve_elek():
    kod = (f"global.window={{}};require({json.dumps(str(ROOT / 'docs' / 'tarama.js'))});var T=window.TaramaView;"
           "var M={stocks:{A:{earn_next:'2027-01-05'},B:{earn_next:'2026-12-01'},C:{earn_next:null},D:{},E:{earn_next:'2027-05-01'}}},P={portfolio:{A:{},C:{}},watchlist:['B','D','E']},K={symbols:{C:{donem:'2026-09-30'},B:{donem:'2026-06-30'}}};"
           "function o(v){return [v.yakin.map(function(x){return x.t+x.gun}),v.uzak.map(function(x){return x.t}),v.yasal.map(function(x){return x.t+x.d}),v.yok]}"
           "console.log(JSON.stringify([o(T.takvim(M,P,K,true,'2026-12-28')),o(T.takvim(M,P,K,false,'2026-12-28')),['2025-12-31','2026-03-31','2026-06-30','2026-09-30',null].map(T.yasal),T.suz([{t:1,engel:['a']},{t:2,engel:['b']},{t:3}],['a']).length]))")
    r = subprocess.run([NODE, "-e", kod], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-600:]
    b, a, y, n = json.loads(r.stdout)
    assert b == [["A8"], ["E"], ["B2026-11-09", "C2027-03-11"], []]
    assert a == [["A8"], ["E"], [], ["C", "B", "D"]]
    assert y == ["2026-05-11", "2026-08-19", "2026-11-09", "2027-03-11", None] and n == 2
