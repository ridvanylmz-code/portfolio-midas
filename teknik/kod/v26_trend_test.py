"""v2.6 Trend adayı: Keltner girişi + Chandelier çıkışı (± ADX filtresi), 1s, 10 hisse. python3 teknik/kod/v26_trend_test.py"""
if __name__ != '__main__':  # pytest bunu test sanıp topluyor; geriye dönük test betiği, elle çalıştırılır
    import pytest; pytest.skip('v26 geriye dönük test betiği: python3 teknik/kod/v26_trend_test.py', allow_module_level=True)
import glob, os, sys; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
from v25_tdseq import yukle
import v25_trend as T
def var(d, f):
    c = d.c; V = {}; A = f['A']
    for k in (2, 2.5):
        kel = c > f[20] + k * A
        for ad_f, fl in (('', True), (' + ADX>20', (f['adx'] > 20) & (f['pdi'] > f['mdi'])), (' + ADX>25', (f['adx'] > 25) & (f['pdi'] > f['mdi']))):
            g = kel & fl
            V[f'Kelt{k} → EMA20{ad_f}'] = (g, c < f[20])
            for m in (3, 3.5):
                V[f'Kelt{k} → Chand{m}{ad_f}'] = (g, c < d.h.rolling(22).max() - m * A)
    V['(ref) Donchian 20/10'] = (c > f['hh20'], c < f['ll10'])
    return V
rows = []
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    h = os.path.basename(p).split('_')[0]; d = yukle(p, '1s'); f = T.ozellik(d); o = d.o.to_numpy(); n = len(d); m = int(n * .6)
    yil = (d.t.iat[-1] - d.t.iat[0]).days / 365; bh = np.r_[o[1:] / o[:-1] - 1, 0]
    for ad, (g, c) in var(d, f).items():
        Tr = T.calis(d, g, c); r, pz = T.esitlik(Tr, o, n)
        for dn, sl in (('eg', slice(100, m)), ('te', slice(m, n))):
            TT = [t for t in Tr if sl.start <= t[0] < sl.stop]
            if len(TT) < 2: continue
            tr = np.array([o[x] / o[e] - 1 - 2 * T.M for e, x in TT]); s = T.sans(TT, o)
            y, sh, dd = T.ozet(r[sl], 252 * 7); by, bsh, bdd = T.ozet(bh[sl], 252 * 7)
            rows.append(dict(ad=ad, h=h, d=dn, isl=len(Tr) / yil, ort=tr.mean(), isb=(tr > 0).mean(), yuz=(s < tr.mean()).mean(),
                             pz=pz[sl].mean(), y=y, sh=sh, dd=dd, bsh=bsh, bdd=bdd, sure=np.mean([x - e for e, x in TT])))
R = pd.DataFrame(rows); R.to_csv('teknik/is/test/v26_trend.csv', index=False)
print('sistem                           işlem/yıl | net eğt/test | isabet | şanstan iyi eğt·test | süre(bar) | piyasada | Sharpe eğt/test (al-tut) | düşüş test (al-tut) | yıllık test medyan')
Z = []
for ad, G in R.groupby('ad', sort=False):
    e, t = G[G.d == 'eg'], G[G.d == 'te']
    Z.append((e.sh.mean() + t.sh.mean(), f"{ad:32s} {G.isl.mean():5.1f} | {e.ort.mean()*100:+.2f}/{t.ort.mean()*100:+.2f}% | {G.isb.mean():.2f} | {int((e.yuz>.5).sum())}/10·{int((t.yuz>.5).sum())}/10 | {G.sure.mean():4.0f} | %{G.pz.mean()*100:3.0f} | {e.sh.mean():+.2f}/{t.sh.mean():+.2f} ({e.bsh.mean():+.2f}/{t.bsh.mean():+.2f}) | {t.dd.mean()*100:4.0f}% ({t.bdd.mean()*100:4.0f}%) | {t.y.median()*100:+4.0f}%"))
for _, s in sorted(Z, key=lambda z: -z[0]): print(s)
