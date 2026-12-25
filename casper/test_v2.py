"""python3 -m pytest -q casper/test_v2.py"""
import os, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pytest.importorskip("numba")
import dip_test as dt, sistem_test as st, v2_gelistirme as v2

def endeks(P): return pd.DataFrame(dict(t=pd.to_datetime(P[0].gun), c=np.mean([s.c / s.c[0] for s in P], axis=0)))

def test_gunluk_cikis_v1_ile_ayni():
    s = v2.yapay_seri(3); n = 0
    for d, q, p, fz, e, S, *_ in dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0):
        if e < 0: continue
        D = s.l[d]; T = D + (s.h[p] - D) * dt.KAT; W, *z = st.CIKIS["T0"]; a = st.cik(s.o, s.h, s.l, s.c, e, S, D, T, W, *z, np.empty(0))
        b = v2.cik(s.o, s.h, s.l, s.c, s.hs, e, S, T[2], False, np.empty(s.n - e)); assert b[:3] == pytest.approx(a[:3]); n += 1
    assert n > 10

def test_filtreler_ve_cikis_ileriye_bakmaz():
    P = [v2.yapay_seri(i) for i in range(12)]; Z = v2.pazar_kur(P, endeks(P)); k = 1500; Q = []
    for i in range(12):
        s = v2.yapay_seri(i)
        for a in ("o", "h", "l", "c", "v"): setattr(s, a, getattr(s, a)[:k].copy())
        s.n = k; s.b = s.b.iloc[:k]; s.atr = dt.wilder(s.h, s.l, s.c, 14); Q.append(v2.ozellik(s))
    Y = v2.pazar_kur(Q, endeks(Q))
    for a in Z.F: assert (Z.F[a][:k - 1] == Y.F[a][:k - 1]).all() and (a == "K0" or Z.F[a][:k - 1].any())   # son bar giriş dışı
    s, q = P[1], Q[1]; n = 0
    for e in range(300, 1300, 40):
        S, T = s.c[e] * .95, s.c[e] * 1.08; a = v2.yol(s, e, S, T, True)
        if a[2][-1] < k - 1: b = v2.yol(q, e, S, T, True); assert a[0] == pytest.approx(b[0]) and a[2][-1] == b[2][-1]; n += 1
    assert n > 10

def test_portfoy_tek_islem_ve_nakit():
    gun = np.arange("2011-01-03", "2011-02-02", dtype="datetime64[D]"); Z = v2.NS(gun=gun); g = np.arange(3, 9); iz = np.array([-.001, .02, .05, .01, .08, .1])
    r = dict(t=3, i=0, risk=.1, _y=(g, iz), _alt=[]); q = v2.portfoy(Z, [(3, [r])])
    son = 1 + .1 * .1; yil = (gun[-1] - gun[0]).astype(int) / 365.25                    # risk %1 / %10 = ağırlık %10
    assert q["islem"] == 1 and q["yillik"] == pytest.approx(100 * (son ** (1 / yil) - 1)) and q["dusus"] == pytest.approx(100 * ((1 + .1 * .01) / (1 + .1 * .05) - 1))
    q = v2.portfoy(Z, [(3, [dict(r, i=k, risk=.01) for k in range(9)])]); assert q["islem"] == 5     # ağırlık tavanı %20 -> 5 hisse, kaldıraç yok
