"""Cfg'de olmayan hisse için pivotları kendisi kurar (listeye yeni giren hisse); elle yazılmış cfg her zaman önceliklidir.
Pivotlar zikzaktan (eşik 2,5 günlük ATR, %5–15) gelir; oranlar elle yazılan cfg'lerle aynıdır."""
import pandas as pd
from lib import load, zz, atr

R = [0.236, 0.382, 0.5, 0.618, 0.786, 0.886]
f = lambda x: ('%.3f' % x if x < 10 else '%.2f' % x).replace('.', ',')
g = lambda t: t.strftime('%Y-%m-%d')
k = lambda t: t.strftime('%d.%m')


def cfg(s):
    d = load(s); x = d.iloc[-260:]; e = min(0.15, max(0.05, 2.5 * float(atr(d).iloc[-1] / d.c.iloc[-1])))
    P = zz(x, e)
    while len(P) < 5 and e > 0.02: e *= 0.75; P = zz(x, e)
    if len(P) < 4: raise RuntimeError(f'{s}: pivot kurulamadı, cfg elle yazılmalı')
    P = P[-12:]
    ad = {'H': 'tepe', 'L': 'dip'}
    ret = [(f'{f(a[2])}→{f(b[2])}', a[2], b[2], R) for a, b in list(zip(P[:-1], P[1:]))[-3:]]
    y = x.iloc[-120:]; h, l = (y.h.idxmax(), float(y.h.max())), (y.l.idxmin(), float(y.l.min()))
    a, b = (h, l) if h[0] < l[0] else (l, h)
    if not any(abs(r[1] - a[1]) < 1e-9 and abs(r[2] - b[1]) < 1e-9 for r in ret): ret.append((f'{f(a[1])}→{f(b[1])}', a[1], b[1], R))
    a0, a1, b0 = P[-3], P[-2], P[-1]
    ext = [(f"{'yukarı' if a1[2] > a0[2] else 'aşağı'} ({f(a0[2])}→{f(a1[2])}, b {f(b0[2])})", a0[2], a1[2], b0[2], [0.618, 1.0])]
    q = P[-4:]; c1, c3, c2 = q[0], q[1], q[2]             # aynı türden iki pivot + aradaki karşı pivot
    H = [p for p in P if p[0] == 'H'][-2:]; L = [p for p in P if p[0] == 'L'][-2:]
    vol = x.v.iloc[-60:].idxmax()
    return dict(retr=ret, ext=ext, chan=[(g(c1[1]), c1[2]), (g(c2[1]), c2[2]), (g(c3[1]), c3[2])],
                fan=[(g(q[0][1]), q[0][2]), (g(q[1][1]), q[1][2])],
                A=[(H[-1][2], f'tetik {k(H[-1][1])} tepe'), (H[0][2], f'hedef {k(H[0][1])} tepe'), (L[-1][2], 'geçersizlik')],
                B=[(L[-1][2], f'tetik {k(L[-1][1])} dibi'), (L[0][2], f'hedef1 {k(L[0][1])} dibi')],
                darvas=[(p[2], f'{ad[p[0]]} {k(p[1])}') for p in P[-8:]],
                avwap=[(f'dip {k(L[-1][1])}', g(L[-1][1])), (f'tepe {k(H[-1][1])}', g(H[-1][1])), (f'hacim {k(vol)}', g(vol))],
                piv_time=[(g(p[1]), f'{ad[p[0]]} {f(p[2])}') for p in P[-6:]],
                dur=[(g(P[-3][1]), g(P[-2][1]), g(P[-1][1]), 'son salınım')],
                earn=g(d.index[-1] + pd.Timedelta(days=400)), earn_txt='bilanço tarihi plana yazılır')


def tamamla(C, hisseler):
    """Listedeki sırayla: elle yazılan cfg varsa o, yoksa otomatik; listede olmayan düşer."""
    out = {}
    for h in hisseler:
        if h in C: out[h] = C[h]
        else: out[h] = cfg(h); print('OTOMATİK CFG:', h, out[h]['retr'][-1][0], '· zikzak pivotları')
    return out
