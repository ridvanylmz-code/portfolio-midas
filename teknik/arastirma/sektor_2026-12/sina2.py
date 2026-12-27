"""Sektör alternatifi sınaması (SINAMA2.md ön kaydı). python3 sina2.py veri.json.gz → sonuc2.json
Karar ay sonu kapanışı, işlem ertesi gün kapanışı; aylık getiri. A: 200 gün süzgeci · B: 12-1 ay momentum, üst üçte bir."""
import gzip, json, os, sys
import numpy as np, pandas as pd
from sina import oku, MASRAF

RNG = np.random.default_rng(20261228); N = 2000


def french(yol, bit):
    x = json.load(gzip.open(yol, 'rt'))['FRENCH12']; G = pd.DataFrame(x['g'], index=pd.to_datetime(x['d']), columns=x['ad'])
    return (1 + G.where(G > -99) / 100).cumprod()[:bit]


def hazirla(P):
    m = P.groupby(P.index.to_period('M')).tail(1).index; i = np.array([P.index.get_loc(t) for t in m]); i = i[(i + 1 < len(P))][:-1 if len(m) else None]
    A = (P / P.rolling(200).mean() - 1).iloc[i]; K = P.iloc[i]; B = K.shift(1) / K.shift(12) - 1
    ex = P.iloc[i + 1]; R = (ex.shift(-1) / ex - 1).set_axis(K.index)                 # satır = karar günü
    ok = (A.notna() & B.notna() & R.notna()); bas = int(ok.sum(axis=1).ge(8).to_numpy().argmax()); s = slice(bas, len(i) - 1)
    return dict(t=P.index[i + 1][s], A=A.to_numpy()[s], B=B.to_numpy()[s], R=np.nan_to_num(R.to_numpy()[s]), ok=ok.to_numpy()[s])


def getiri(W, R):
    brut = (W * R).sum(1); son = W * (1 + R) / (1 + brut)[:, None]                 # ay sonunda kayan ağırlık
    return brut - np.abs(W - np.vstack([np.zeros(W.shape[1]), son[:-1]])).sum(1) * MASRAF


def esit(D): return D['ok'] / D['ok'].sum(1, keepdims=True)
def agirlik_a(D, S): return esit(D) * S


def agirlik_b(D, X):
    X = np.where(D['ok'], X, -9e9); k = np.maximum(1, np.round(D['ok'].sum(1) / 3)).astype(int); s = (-X).argsort(1).argsort(1)
    W = (s < k[:, None]) & D['ok']; return W / W.sum(1, keepdims=True)


sh = lambda r: float(r.mean() / r.std(ddof=1) * 12 ** .5)
def ozet(r):
    k = np.r_[1, np.cumprod(1 + r)]; return dict(yillik=round((k[-1] ** (12 / len(r)) - 1) * 100, 1), sharpe=round(sh(r), 2), dusus=round(float((k / np.maximum.accumulate(k) - 1).min()) * 100, 1))


def sina(P):
    D = hazirla(P); n = len(D['t']); h = n // 2; b = (esit(D) * D['R']).sum(1); S = D['A'] > 0; out = dict(donem=[str(D['t'][0].date()), str(D['t'][-1].date())], ay=n, sektor=P.shape[1], esit=ozet(b))
    for ad in 'AB':
        r = getiri(agirlik_a(D, S) if ad == 'A' else agirlik_b(D, D['B']), D['R'])
        Q = []
        for _ in range(N):
            if ad == 'A': W = agirlik_a(D, np.column_stack([np.roll(S[:, j], RNG.integers(12, n - 12)) for j in range(S.shape[1])]))
            else:                                                                  # aynı devir hızı için momentum sırası sektörler arasında karıştırılır
                W = agirlik_b(D, D['B'][:, RNG.permutation(S.shape[1])])
            Q.append(sh(getiri(W, D['R'])))
        o, e = ozet(r), out['esit']; yz = float((np.array(Q) < sh(r)).mean() * 100)
        s1 = [sh(r[:h]) > sh(b[:h]), sh(r[h:]) > sh(b[h:])]; s3 = o['dusus'] >= e['dusus'] * .75
        out[ad] = dict(o, yari=[[round(sh(x[c]), 2) for x in (r, b)] for c in (slice(0, h), slice(h, n))], yuzdelik=round(yz, 1), sart1=[bool(x) for x in s1], sart2=yz >= 97.5, sart3=bool(s3) if ad == 'A' else None,
                       gecti=bool(all(s1) and yz >= 97.5 and (ad == 'B' or s3)))
        if ad == 'A':
            out[ad]['dolu'] = round(float((S & D['ok']).sum() / D['ok'].sum()) * 100)
            v = lambda M: round(float(D['R'][M & D['ok']].mean()) * 100, 2)
            out[ad]['sonraki_ay'] = dict(ustunde=v(S), altinda=v(~S), std_ust=round(float(D['R'][S & D['ok']].std() * 100), 1), std_alt=round(float(D['R'][~S & D['ok']].std() * 100), 1))
    return out


if __name__ == '__main__':
    y = sys.argv[1]; Z = dict(abd_1926_1998=sina(french(y, '1998-12-31')), abd_fon_1999_2026=sina(oku(y, 'abd')[0]), bist=sina(oku(y, 'bist')[0]))
    json.dump(Z, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sonuc2.json'), 'w'), ensure_ascii=False, indent=1); print(json.dumps(Z, ensure_ascii=False, indent=1))
