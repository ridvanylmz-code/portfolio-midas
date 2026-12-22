"""python3 -m pytest -q casper/test_dip.py
Gerçek veriyle de sınamak için: CASPER_SAATLIK=<ohlcv_1h> CASPER_TEKNIK=<teknik-data klasörü>"""
import os, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pytest.importorskip("numba")          # numba olmadan testler dakikalarca sürer
import dip_test as dt

def yapay(n=6000, seed=1, seans=8):
    """Sürüklenmesiz rastgele yürüyüş (fiyat martingal), bar içi adımlarla OHLC."""
    g = np.random.default_rng(seed); x = np.exp(np.cumsum(g.normal(0, .004, n * seans) - .004 ** 2 / 2)) * 100
    x = x.reshape(n, seans); o = np.r_[100, x[:-1, -1]]
    return pd.DataFrame(dict(t=pd.date_range("2000-01-03", periods=n, freq="D", tz="UTC"), o=o, h=np.maximum(o, x.max(1)), l=np.minimum(o, x.min(1)), c=x[:, -1]))

def seriler():
    a, b = os.environ.get("CASPER_SAATLIK"), os.environ.get("CASPER_TEKNIK")
    if a and b: return [(k, v) for k, v in dt.yukle(a, b).items() if len(v) > 60]
    return [(("RKLB", "1D"), yapay(1500, s)) for s in range(4)]

def ayar(conf): return (0, 0.0) if conf == "yok" else (1 if conf[0] == "k" else 2, float(conf[-1]))

def calis(b, N, conf, X):
    o, h, l, c = (b[k].to_numpy(float) for k in "ohlc")
    return dt.bul(h, l, c, dt.wilder(h, l, c, 14), N, *ayar(conf), float(X))

@pytest.mark.parametrize("conf", dt.CONFS)
@pytest.mark.parametrize("N,X", [(50, 0), (100, 5)])
def test_ileriye_bakma_yok(conf, N, X):
    """Seri onay / giriş barında kesilince aynı olay, aynı D-P1-L1 ile bulunmalı."""
    g = np.random.default_rng(0); say = 0
    for _, b in seriler():
        ev = calis(b, N, conf, X)
        for i in g.permutation(len(ev))[:15]:
            d, q, p, fz, ec, sc, ei, si, _ = ev[i]
            e = calis(b.iloc[:q + 1], N, conf, X)[-1]; assert (e[0], e[1]) == (d, q); say += 1
            if fz >= 0:
                e = calis(b.iloc[:fz + 1], N, conf, X)[-1]; assert e[:4] == (d, q, p, fz)
            if ec >= 0:
                e = calis(b.iloc[:ec + 1], N, conf, X)[-1]; assert e[:6] == (d, q, p, fz, ec, sc)
            if ei >= 0:
                e = [x for x in calis(b.iloc[:ei + 1], N, conf, X) if x[0] == d][-1]; assert (e[6], e[7]) == (ei, si)
    assert say > 20

def test_kurallar_ham_barda():
    """Durum makinesinden bağımsız, dilimlerle doğrulama."""
    for _, b in seriler():
        h, l, c = (b[k].to_numpy(float) for k in "hlc"); a = dt.wilder(h, l, c, 14)
        for d, q, p, fz, ec, sc, ei, si, dur in calis(b, 50, "yapi2", 0):
            assert l[d] <= l[d - 49:d].min() and l[d + 1:q + 1].min() > l[d]
            assert p == d + 1 + np.argmax(h[d + 1:fz + 1]) and h[p] - l[d] >= 2 * a[d]
            assert l[p + 1:fz + 1].min() <= h[p] - .236 * (h[p] - l[d])
            if ec >= 0:
                assert c[ec] > h[p] and (c[fz + 1:ec] <= h[p]).all() and sc == l[p + 1:ec + 1].min() > l[d]
            if ei >= 0:
                assert h[ei] > h[p] and (h[p + 1:ei] <= h[p]).all() and si == l[p + 1:ei].min() > l[d]
            if ec >= 0: assert ei >= 0 and ei <= ec

def test_yuru_bosluk_ve_ayni_bar():
    f = lambda *z: np.array(z, float); res, R = np.empty(1), np.empty(1)
    def y(o, h, l, ayni=False, s=0): dt.yuru(f(*o), f(*h), f(*l), s, 100., 90., f(120), ayni, res, R); return res[0], R[0]
    m = dt.COST * 100 / 10
    assert y([100], [130], [80]) == (0, pytest.approx(-1 - m))            # aynı bar: önce stop
    assert y([80], [130], [75]) == (0, pytest.approx(-2 - m))             # boşlukla stop: açılış
    assert y([125], [130], [80]) == (1, pytest.approx(2.5 - m))           # boşlukla hedef: açılış
    assert y([85], [130], [84], True) == (0, pytest.approx(-1 - m))       # bar içi giriş barında stop seviyesi
    assert np.isnan(y([100], [110], [95])[0])

def test_rastgele_yuruyuste_avantaj_yok():
    """Sürüklenmesiz veride yöntem kendiliğinden avantaj üretmemeli."""
    ser = [dt.Seri("RKLB", "1D", yapay(6000, s)) for s in range(12)]
    for i, s in enumerate(ser): s.kume = [f"{i}-{k // 100}" for k in range(s.n)]
    E = pd.DataFrame([r for s in ser for r in dt.olaylar(s, 50, "yapi2", 0)])
    assert len(E) > 500
    for x, y, g in [("tut50", "tab50", "kume"), ("k2_vur", "k2_sur", "k_kume"), ("k2_vur", "k2_ras", "k_kume"), ("i2_vur", "i2_ras", "i_kume")]:
        F = E[E[g].notna()]; o, t, n, _ = dt.fark(F[x], F[y], F[g]); print(x, y, round(o, 3), round(t, 2), n)
        assert abs(o) < .05 and abs(t) < 3.5
