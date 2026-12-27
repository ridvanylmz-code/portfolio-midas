"""Ölçüm denetimi: (1) günleri karıştırılmış fiyatta yüzdelik ~%50 olmalı, (2) geleceği bilen pay %100 vermeli. python3 yapay.py <veri> abd|bist"""
import sys; from sina import *
D = yukle(*sys.argv[1:3]); p = sys.argv[2]; S = [s for s, iv in D if iv == '4h' and len(D[s, iv]) > 5000][:60]; Y = {}
for q in range(12):
    X = {(ENDEKS[p], '1D'): D[ENDEKS[p], '1D']}; T = sorted(set().union(*[set(D[s, '4h'].t.dt.normalize()) for s in S])); sira = dict(zip(T, np.random.default_rng(q).random(len(T))))
    for s in S:
        d = D[s, '4h']; g = d.t.dt.normalize(); on = d.c.shift().fillna(d.o.iat[0]).to_numpy(); G = [x for x in d.groupby(g).indices.items()]; yeni = sorted(G, key=lambda x: sira[x[0]]); c = 10.; L = []
        for _, i in yeni:
            v = d[list('ohlc')].to_numpy()[i] / on[i[0]] * c; c = v[-1, 3]; L.append(v)
        v = np.vstack(L); t = np.concatenate([[a + (x - b) for x in d.t.to_numpy()[i]] for (a, _), (b, i) in zip([(np.datetime64(a), 0) for a, _ in G], [(np.datetime64(b), i) for b, i in yeni])])
        h = pd.DataFrame(v, columns=list('ohlc')); h.insert(0, 't', t); X[s, '4h'] = h; X[s, '1D'] = topla(h, 'D').drop(columns='t_son')
    z = Panel(X, p, '4h', pd.Timestamp('2000'), pd.Timestamp('2100'))
    for k in ('M', 'K1', 'K2', 'A2', 'A3', 'A7'): Y.setdefault(k, []).append(z.kiyas(k, 300)['yuzde'])
print(p, 'yapay yüzdelikler', {k: (round(np.mean(v)), [round(x) for x in v]) for k, v in Y.items()})
z = Panel(D, p, '4h', pd.Timestamp('2000'), KES); z.E['kahin'] = (z.R > 0).astype(float); r = z.kiyas('kahin', 300); print('kâhin', r['yuzde'], round(r['sharpe'], 1))
