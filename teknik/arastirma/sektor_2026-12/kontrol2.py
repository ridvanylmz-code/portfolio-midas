"""SINAMA2 kontrolü: (1) A kuralının ayrı yazılmış günlük simülasyonu, (2) sonradan bakılan ek soru: sektör süzgeci piyasa süzgecine ne katıyor?"""
import sys, json
import numpy as np, pandas as pd
from sina import oku
from sina2 import french, hazirla, esit, agirlik_a, getiri, ozet, sh, MASRAF


def gunluk(P, bas, bit, suz=True):
    """Gün gün nakit + adet; ay sonu kapanışındaki sinyal ertesi gün kapanışında uygulanır."""
    ort = P.rolling(200).mean(); nakit, adet, D, bekle = 1., {s: 0. for s in P}, [], None; ok = P.shift(252).notna()
    for i in range(len(P)):
        p = P.iloc[i]; deg = nakit + sum(a * p[s] for s, a in adet.items() if a)
        if bekle is not None and P.index[i] >= bas:
            hed = {s: (deg / len(bekle) if al else 0.) for s, al in bekle.items()}
            tut = {s: adet[s] * p[s] if adet[s] else 0. for s in P}; mas = sum(abs(hed.get(s, 0) - tut[s]) for s in P) * MASRAF
            adet = {s: (hed.get(s, 0) / p[s] if hed.get(s, 0) else 0.) for s in P}; nakit = deg - sum(hed.values()) - mas; deg -= mas
        bekle = None
        if i + 1 < len(P) and P.index[i].month != P.index[i + 1].month: bekle = {s: bool(not suz or p[s] > ort.iloc[i][s]) for s in P if ok.iloc[i][s] and p[s] == p[s]}
        if bas <= P.index[i] <= bit: D.append((P.index[i], deg))
    return pd.Series(dict(D))


y = sys.argv[1]; Z = {}
for ad, P in dict(abd_1926_1998=french(y, '1998-12-31'), abd_fon_1999_2026=oku(y, 'abd')[0], bist=oku(y, 'bist')[0]).items():
    D = hazirla(P); S = D['A'] > 0; ok = D['ok']; r = getiri(agirlik_a(D, S), D['R']); b = (esit(D) * D['R']).sum(1); o = {}
    if ad != 'abd_1926_1998':
        g = gunluk(P, D['t'][0], D['t'][-1]); a = g.resample('ME').last().pct_change().dropna(); k = g / g.cummax() - 1
        o['gunluk'] = dict(yillik=round(((g.iloc[-1] / g.iloc[0]) ** (365.25 / (g.index[-1] - g.index[0]).days) - 1) * 100, 1), sharpe=round(sh(a), 2), gunluk_dusus=round(k.min() * 100, 1))
    E = (1 + P.pct_change().mean(axis=1)).cumprod(); m = E > E.rolling(200).mean()                         # eşit ağırlık piyasa
    M = np.array([m.iloc[P.index.get_loc(t) - 1] for t in D['t']]); o['sektor'] = ozet(r); o['piyasa'] = ozet(getiri(agirlik_a(D, np.repeat(M[:, None], S.shape[1], 1)), D['R']))
    o['ikisi'] = ozet(getiri(agirlik_a(D, S & M[:, None]), D['R']))
    f = []                                                                                                 # piyasa güçlüyken: zayıf sektörler − güçlü sektörler, ay ay
    for i in np.where(M)[0]:
        u, z = S[i] & ok[i], ~S[i] & ok[i]
        if u.sum() and z.sum(): f.append(D['R'][i][z].mean() - D['R'][i][u].mean())
    f = np.array(f); o['piyasa_iyiyken_zayif_eksi_guclu'] = dict(ay=len(f), ort=round(f.mean() * 100, 2), t=round(f.mean() / f.std(ddof=1) * len(f) ** .5, 2))
    Z[ad] = o
print(json.dumps(Z, indent=1)); json.dump(Z, open('kontrol2.json', 'w'), indent=1)
