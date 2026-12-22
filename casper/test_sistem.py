"""python3 -m pytest -q casper/test_sistem.py  (gerçek veri için CASPER_SAATLIK ve CASPER_TEKNIK)"""
import os, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pytest.importorskip("numba")
import dip_test as dt, sistem_test as st
from test_dip import yapay

BOS = np.empty(0)
def seri(b, sym="RKLB"):
    s = dt.Seri(sym, "1D", b); s.fe = s.fw = np.ones(s.n); return s
def kos(o, h, l, c, S, D, T, ad="T0"):
    W, *z = st.CIKIS[ad]; f = lambda x: np.array(x, float); return st.cik(f(o), f(h), f(l), f(c), 0, S, D, f(T), W, *z, BOS)

def test_yukselen_dip_ve_kismi_satis():
    # giriş 100, stop 90; tepe 110, geri çekilme 104, 111 kapanış -> stop 104; 1.00=112'de çeyrek; 103 kapanış -> çık
    o = [100, 101, 109, 105, 111, 105]; h = [100, 110, 109, 112, 111, 105]; l = [99, 100, 104, 105, 106, 102]; c = [100, 109, 105, 111, 107, 103]
    R, y, son, acik, hl = kos(o, h, l, c, 90, 80, [1e9, 1e9, 112, 1e9]); m = dt.COST / 2
    assert (son, acik, hl) == (5, 0, 1)
    assert y == pytest.approx(.25 * (1.12 * (1 - m) - 1) + .75 * (1.03 * (1 - m) - 1) - m) and R == pytest.approx(y * 10)
    assert kos(o, h, l, c, 90, 80, [1e9, 1e9, 112, 1e9], "deger")[1] == pytest.approx(.25 * (1.12 * (1 - m) - 1) + .75 * (1.04 * (1 - m) - 1) - m)

def test_buyuk_bolum_iki_asama():
    o = [100, 92, 88, 79]; h = [100, 92, 89, 79]; l = [99, 88, 84, 78]; c = [100, 89, 85, 79]
    R, y, son, *_ = kos(o, h, l, c, 90, 80, [1e9] * 4, "buyuk_bolum"); m = dt.COST / 2
    assert son == 3 and y == pytest.approx(.75 * (.89 * (1 - m) - 1) + .25 * (.79 * (1 - m) - 1) - m)

def test_cikis_ileriye_bakmaz():
    s = seri(yapay(3000, 5)); L = st.islemler(s); assert len(L) > 20
    for r in L[:40]:
        for ad, (W, *z) in st.CIKIS.items():
            a = st.cik(s.o, s.h, s.l, s.c, r["e"], r["S"], r["D"], r["T"], W, *z, BOS)
            if a[3]: continue
            k = a[2] + 1; b = st.cik(s.o[:k], s.h[:k], s.l[:k], s.c[:k], r["e"], r["S"], r["D"], r["T"], W, *z, BOS)
            assert b[:3] == pytest.approx(a[:3]) and b[4] == a[4]

def test_yapay_fiyatta_avantaj_yok():
    ser = [seri(yapay(6000, i)) for i in range(12)]
    F = pd.DataFrame([r for s in ser for r in st.uygula(s, st.islemler(s))]); g = np.arange(len(F)) // 5
    for ad in st.CIKIS:
        o, t, n, _ = dt.fark(F[f"{ad}_y"] + 100 * dt.COST, np.zeros(len(F)), g); print(ad, round(o, 3), round(t, 2), n); assert abs(t) < 3.5
        f, t, *_ = dt.fark(F[f"{ad}_R"], F[f"{ad}_rR"], g); assert abs(t) < 3.5

@pytest.mark.skipif(not os.environ.get("CASPER_TEKNIK"), reason="gerçek veri yok")
def test_filtre_ileriye_bakmaz():
    te = os.environ["CASPER_TEKNIK"]; S = dt.yukle(os.environ["CASPER_SAATLIK"], te)
    E = {"ABD": dt._j(f"{te}/ohlcv_AMEX_SPY_1D.json"), "BIST": dt._j(f"{te}/ohlcv_BIST_XU100_1D.json")}
    for sym, tf in [("THYAO", "1D"), ("RKLB", "1D"), ("SASA", "4h"), ("SGML", "1h"), ("UAMY", "1W")]:
        s = dt.Seri(sym, tf, S[sym, tf]); fe, fw = st.filtreler(s, S, E); gun = 86400 * pd.Timedelta(seconds=1)
        for i in range(120, s.n - 1, max(1, s.n // 12)):
            son = s.b.t[i] + {"1D": .6, "1W": 6.9}.get(tf, .02) * gun      # bar kapanışından sonrası silinir
            gunbas = (lambda x: x.t <= son) if tf in ("1D", "1W") else (lambda x: x.t.dt.date < s.b.t[i].date())
            E2 = {k: v[gunbas(v)].reset_index(drop=True) for k, v in E.items()}
            W = S[sym, "1W"]; W2 = W[(W.t + 4.5 * gun) <= max(son, s.b.t[i])] if tf != "1W" else W[W.t <= s.b.t[i]]
            s2 = dt.Seri(sym, tf, S[sym, tf].iloc[:i + 1].reset_index(drop=True)); a, b = st.filtreler(s2, {(sym, "1W"): W2.reset_index(drop=True)}, E2)
            assert np.array_equal([a[-1], b[-1]], [fe[i], fw[i]], equal_nan=True), (sym, tf, i)
