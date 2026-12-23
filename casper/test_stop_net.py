"""python3 -m pytest -q casper/test_stop_net.py  (internet gerekmez)"""
import os, sys
import numpy as np, pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pytest.importorskip("numba")
import stop_net as sn

def yol(c, S=90., atr=1., T3=1e9, ust=False, hs=None):
    c = np.array(c, float); n = len(c); iz = np.full(n, np.nan); hs = np.zeros(n, bool) if hs is None else np.array(hs, bool)
    return (*sn.cik(c, c, c, c, hs, np.full(n, atr), np.full(n, atr), 0, S, T3, ust, iz), iz)

def test_net_dip_tepe_asilmadan_stopu_tasir():
    *_, iz = yol([100, 110, 101, 104, 106, 107]); assert list(iz) == [90, 90, 90, 90, 101, 101]                   # düşüş 9 (%45), yarısı 105,5; tepe 110 aşılmadı

def test_kucuk_dalga_stopu_tasimaz():
    *_, iz = yol([100, 110, 105, 109, 112]); assert (iz == 90).all()                                               # 5/20 = %25
    *_, iz = yol([100, 110, 101, 109, 112], atr=5); assert (iz == 90).all()                                         # 9 < 2 ATR

def test_stop_altinda_kapanis_cikar_ve_stop_dusmez():
    R, x, _, iz = yol([100, 110, 101, 107, 100.5, 120]); assert x == 4 and iz[4] == 101 and R == pytest.approx((100.5 / 100 * .999 - 1 - .001) * 10, abs=1e-9)
    g = np.random.default_rng(3)
    for _ in range(200):
        c = 100 * np.exp(np.cumsum(g.normal(0, .02, 300))); _, x, _, iz = yol(c, S=c[0] * .9, atr=c.mean() * .02); assert (np.diff(iz[:x + 1]) >= 0).all()

def test_ust_periyot_yalniz_kapanan_ust_barda():
    *_, h, iz = yol([100, 126, 105, 124, 125, 126], T3=125, ust=True, hs=[0, 1, 1, 0, 0, 1]); assert h and list(iz) == [90, 90, 90, 90, 90, 105]

def test_hassas_esik_kucuk_net_dibi_de_alir():
    c = np.array([100, 110, 103, 107, 108.]); iz = [np.empty(5) for _ in range(2)]; f = np.zeros(5, bool); a = np.full(5, 5.)          # düşüş 7: 1,4 ATR, %35
    for z, es in zip(iz, ((), sn.HASSAS["1h"])): sn.cik(c, c, c, c, f, a, a, 0, 90., 1e9, False, z, *es)
    assert (iz[0] == 90).all() and list(iz[1]) == [90, 90, 90, 103, 103]

def test_kademe_hassas_stopta_bir_porsiyon_kalan_normal_stopta():
    c = np.array([100, 110, 103, 107, 102, 95, 89.]); n = len(c); f = np.zeros(n, bool); a = np.full(n, 5.)
    R, j2, j = sn.kademe(c, c, c, c, f, a, a, 0, 90., 1e9, False)
    m = sn.dt.COST / 2; assert (j2, j) == (4, 6) and np.isclose(R, (.25 * 102 * (1 - m) + .75 * 89 * (1 - m) - 100 - 100 * m) / 10)
