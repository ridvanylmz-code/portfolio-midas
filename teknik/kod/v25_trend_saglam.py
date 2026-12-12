"""1s trend sistemleri dayanıklılık: parametre komşuluğu, maliyet, yıl yıl. python3 teknik/kod/v25_trend_saglam.py"""
import glob, os, sys; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
from v25_tdseq import yukle
import v25_trend as T
def var(d, f):
    c = d.c; V = {}
    for k in (1.5, 2, 2.5): V[f'Keltner EMA20+{k}ATR'] = (c > f[20] + k * f['A'], c < f[20])
    for k in (1.5, 2, 2.5):
        st = T.supertrend(d, 10, k); V[f'Supertrend 10,{k}'] = (st & ~st.shift(fill_value=True), ~st)
    for a in (20, 25, 30): V[f'ADX>{a} +DI'] = ((f['adx'] > a) & (f['pdi'] > f['mdi']), f['pdi'] < f['mdi'])
    for k in (2.5, 3, 3.5): V[f'Donch20+Chand {k}ATR'] = (c > f['hh20'], c < d.h.rolling(22).max() - k * f['A'])
    return V
rows = []
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    h = os.path.basename(p).split('_')[0]; d = yukle(p, '1s'); f = T.ozellik(d); o = d.o.to_numpy()
    for ad, (g, c) in var(d, f).items():
        for e, x in T.calis(d, g, c): rows.append(dict(ad=ad, h=h, yil=d.t.iat[e].year, r=o[x] / o[e] - 1))
R = pd.DataFrame(rows)
for ad, G in R.groupby('ad', sort=False):
    ph = (G.r - .002).groupby(G.h).mean(); y = (G.r - .002).groupby(G.yil).mean()
    print(f"{ad:24s} net %0,1: {(G.r-.002).mean()*100:+.2f}%  %0,2: {(G.r-.004).mean()*100:+.2f}%  %0,3: {(G.r-.006).mean()*100:+.2f}% | artı hisse {int((ph>0).sum())}/10 | yıllar " + ' '.join(f"{i%100}:{v*100:+.1f}" for i, v in y.items()))
print('\nhisse bazında (%0,1):'); print((R.assign(n=R.r-.002).pivot_table(index='ad', columns='h', values='n', aggfunc='mean', sort=False) * 100).round(1).to_string())
