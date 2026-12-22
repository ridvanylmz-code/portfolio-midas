"""Adil karne: dokunma öncesi hareket ✓ sayılmamalı; gerçek tepki ✓, kırılım ✗ kalmalı."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'teknik', 'kod'))
import karne_adil as KA  # noqa: E402


def _v(barlar):
    """r=0 kapanış 100, ATR 1; barlar (h,l,c); bölge 102,0–102,3 (direnç)."""
    b = [(100, 100, 100)] + barlar; b += [b[-1][2:] * 3] * (13 - len(b))
    h, l, c = map(np.array, zip(*[tuple(map(float, x)) for x in b]))
    v, q = KA.vskor(h, l, c, np.ones(len(c)), 0, np.array([102.0]), np.array([102.3])); assert q[0] == 1
    return v[0]


def test_dokunmadan_onceki_dip_tepki_sayilmaz():
    # bar 100'den açılıp bölgeye çıkıyor (dip 100 = alt − 2 ATR, dokunmadan önce), sonra bölgede kalıyor
    assert _v([(102.2, 100, 102.1), (102.3, 101.8, 102.2)]) == .5


def test_gercek_tepki_ve_kirilim():
    assert _v([(102.2, 100, 102.1), (102.1, 100.9, 101.0)]) == 1
    assert _v([(102.9, 100, 102.8)]) == 0


def test_dokunmadi():
    assert np.isnan(_v([(101, 99, 100)]))
