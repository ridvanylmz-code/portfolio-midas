"""Çıkış kuralı sınaması (SINAMA.md). python3 -I değil, repo içinden: python3 sina.py <veri klasörü> abd|bist [gel|sinav|m1|ek] """
import glob, lzma, os, pickle, sys
import numpy as np, pandas as pd
from numba import njit, prange
KOK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(KOK, '..', '..', 'kod'))
import merdiven as M
KES = pd.Timestamp('2022-01-01'); MAS = .0015
ENDEKS = {'abd': 'AMEX:SPY', 'bist': 'BIST:XU100'}


def yukle(k, p):
    b = b''.join(open(f, 'rb').read() for f in sorted(glob.glob(f'{k}/{p}.part.*'))); D = {}
    for (s, iv), (t, x) in pickle.loads(lzma.decompress(b)).items():
        t = pd.to_datetime(t, unit='s' if t[-1] < 1e11 else 'ms' if t[-1] < 1e14 else 'us' if t[-1] < 1e17 else 'ns').astype('datetime64[ns]')
        d = pd.DataFrame(x.astype(float), columns=list('ohlc')); d.insert(0, 't', t); d = d[(d[list('ohlc')] > 0).all(axis=1)].drop_duplicates('t').reset_index(drop=True)
        d['h'] = d[list('ohlc')].max(axis=1); d['l'] = d[list('ohlc')].min(axis=1); D[s, iv] = d
    return D


def topla(d, per):
    return M._agg(d, d.t.dt.to_period(per))


def tasi(tf, alt, base):
    """tf barı k'nin kapanış durumu, k+1. barın başladığı temel bardan itibaren bilinir."""
    j = np.searchsorted(tf.t.to_numpy(), base.to_numpy(), side='right') - 2; a = np.asarray(alt, float); return np.where(j >= 0, a[np.maximum(j, 0)], np.nan)


@njit
def iz25(c, hh50, oran):
    n = len(c); e = np.ones(n); ic = True; z = c[0]
    for i in range(n):
        if ic:
            z = max(z, c[i])
            if c[i] < (1 - oran) * z: ic = False
        elif c[i] >= hh50[i]: ic = True; z = c[i]
        e[i] = 1. if ic else 0.
    return e


def alti(d, L): return np.where(L.notna(), (d.c < L).astype(float), np.nan)


def paylar(g, h4, h1, idx, base, secim=None):
    """Kural → her temel barın açılışından itibaren pay (NaN: çizgi yok)."""
    ad = lambda tf: (secim or {}).get(tf, M.VARSAYILAN[tf]); P = {}; w = topla(g, 'W-FRI')
    sat = lambda d, L, k: 1 - (1 - k) * tasi(d, alti(d, L), base)
    H = lambda k: sat(w, M.cizgi(w, ad('1H')), k)
    P['K1'] = H(0.); P['A5'] = H(.5); P['A1'] = sat(w, M.cizgi(w, 'EMA40'), 0.)
    if h4 is not None:
        P['K2'] = sat(h4, M.cizgi(h4, ad('4s')), .25); P['M'] = np.minimum(P['K1'], P['K2'])
        if h1 is not None: P['M1'] = np.minimum(P['M'], sat(h1, M.cizgi(h1, ad('1s')), .5)); P['S1'] = sat(h1, M.cizgi(h1, ad('1s')), .5)
    for k, a in (('A2', 3), ('A3', 5)): P[k] = sat(g, M.cizgi(g, f'Chandelier 22·{a}'), 0.)
    P['A4'] = sat(g, g.c.rolling(200).mean(), 0.)
    P['A6'] = tasi(g, iz25(g.c.to_numpy(), g.c.rolling(50, min_periods=1).max().to_numpy(), .25), base)
    a = alti(w, M.cizgi(w, ad('1H'))); P['A7'] = 1 - tasi(w, a * np.r_[0, a[:-1]], base)
    P['A8'] = 1 - tasi(w, a, base) * tasi(idx, alti(idx, idx.c.rolling(200).mean()), base)
    return P


@njit(parallel=True)
def rastgele(E, R, bas, son, K, mas):
    """E,R: bar×hisse. Her K için paylar hisse penceresinde K bar dairesel kayar. Döner: K×bar net getiri."""
    n, m = R.shape; O = np.zeros((len(K), n))
    for q in prange(len(K)):
        top = np.zeros(n); say = np.zeros(n)
        for s in range(m):
            L = son[s] - bas[s]
            if L < 60: continue
            k = K[q] % L; once = -1.
            for i in range(bas[s], son[s]):
                j = i - bas[s] - k
                if j < 0: j += L
                e = E[bas[s] + j, s]; top[i] += e * R[i, s] - (mas * abs(e - once) if once >= 0 else 0.); say[i] += 1; once = e
        for i in range(n):
            if say[i] > 0: O[q, i] = top[i] / say[i]
    return O


def olc(X, gun):
    """X: deneme×bar net getiri → yıllık bileşik, Sharpe (günlük), en büyük düşüş."""
    ilk = np.flatnonzero(np.r_[True, gun[1:] != gun[:-1]]); D = np.add.reduceat(np.log1p(X), ilk, axis=1); G = np.expm1(D)
    ku = np.cumsum(D, 1); dd = np.expm1((ku - np.maximum(0, np.maximum.accumulate(ku, 1))).min(1))
    return np.expm1(ku[:, -1] * 252 / D.shape[1]), G.mean(1) / G.std(1) * 252 ** .5, dd


class Panel:
    def __init__(z, D, p, taban, basla, bitis, secimli=None, semboller=None, faiz=0., isinma=None):
        S = semboller or sorted({s for s, iv in D if iv == taban and s != ENDEKS[p]}); z.p = p; z.faiz = faiz; idx = D[ENDEKS[p], '1D']; P = {}; T = {}; z.bozuk = 0
        for s in S:
            b = D.get((s, taban)); g = D.get((s, '1D'))
            if b is None or g is None or len(b) < 300: continue
            r = b.o.shift(-1) / b.o - 1; r.iloc[-1] = 0; kotu = (r.abs() > .25) if p == 'bist' else (r > 4) | (r < -.9); z.bozuk += int(kotu.sum()); r[kotu] = 0
            q = paylar(g, D.get((s, '4h')), D.get((s, '1h')), idx, b.t, M.SECIM.get(s.split(':')[1]) if secimli else None)
            ok = b.t >= g.t.iat[min(250, len(g) - 1)]
            if taban == '1h': ok &= np.arange(len(b)) >= 200
            ok &= (b.t >= basla) & (b.t < bitis)
            if taban != '1h': q.pop('M1', None); q.pop('S1', None)        # 1 saatlik veri kısa; uzun dönemi kırpmasın
            if taban == '1D': q.pop('M', None); q.pop('K2', None)
            for v in q.values(): ok &= ~np.isnan(v)
            if ok.sum() < 120: continue
            T[s] = pd.DataFrame({'r': r[ok].to_numpy(), **{k: v[ok] for k, v in q.items()}}, index=b.t[ok])
        # ortak takvim: hissedeki eksik bar 0 getiri, önceki pay
        U = pd.DatetimeIndex(sorted(set().union(*[x.index for x in T.values()]))); say = pd.concat([pd.Series(1, x.index) for x in T.values()]).groupby(level=0).sum()
        U = U[(say.reindex(U) >= max(3, .05 * len(T)) if len(T) > 20 else say.reindex(U) >= 1)]; z.U = U; z.S = list(T); z.gun = U.normalize().to_numpy()
        z.kural = [c for c in next(iter(T.values())).columns if c != 'r']; n = len(U); m = len(T); z.R = np.zeros((n, m)); z.E = {k: np.ones((n, m)) for k in z.kural}; z.bas = np.zeros(m, int); z.son = np.zeros(m, int)
        for j, x in enumerate(T.values()):
            y = x.reindex(U); i = np.flatnonzero(y.r.notna()); z.bas[j], z.son[j] = i[0], i[-1] + 1; z.R[:, j] = y.r.fillna(0)
            for k in z.kural: z.E[k][:, j] = y[k].ffill().bfill()
        z.R -= faiz / 252 * len(np.unique(z.gun)) / n    # faiz: elde tutmanın fırsat maliyeti

    def tek(z, E, K=(0,), mas=MAS): return rastgele(E, z.R, z.bas, z.son, np.asarray(K, np.int64), mas)

    def kiyas(z, k, N=2000, mas=MAS, tohum=1):
        n = len(z.U); bg = n / len(np.unique(z.gun)); K = np.random.default_rng(tohum).integers(int(20 * bg), int(n - 20 * bg), N); E = z.E[k]
        y, s, d = olc(z.tek(E, mas=mas), z.gun); ay, as_, ad = olc(z.tek(np.ones_like(E)), z.gun); ry, rs, rd = olc(z.tek(E, K, mas), z.gun)
        w = np.zeros_like(E, bool)
        for j in range(E.shape[1]): w[z.bas[j]:z.son[j], j] = 1
        pay = E[w].mean(); sd = olc(z.tek(np.ones_like(E)) * pay, z.gun); dev = np.abs(np.diff(E, axis=0))[w[1:] & w[:-1]].sum() / w.sum() * bg * 252
        return dict(kural=k, pay=pay, devir=dev, yil=y[0], sharpe=s[0], dusus=d[0], at_yil=ay[0], at_sh=as_[0], at_dus=ad[0], sabit_yil=sd[0][0], sabit_dus=sd[2][0], rs_med=np.median(rs), rs_95=np.quantile(rs, .975), yuzde=100 * (rs < s[0]).mean(), dus_yuzde=100 * (rd < d[0]).mean(), oran=d[0] / sd[2][0])


def tablo(X): print(pd.DataFrame(X).round(3).to_string(index=False), flush=True)


if __name__ == '__main__':
    kl, p, ne = sys.argv[1:4]; D = yukle(kl, p); pd.set_option('display.width', 260); A = pd.Timestamp('2000-01-01'); Z = pd.Timestamp('2100-01-01')
    CIFT = {'gel': ('1D', A, KES), 'gel4': ('4h', A, KES), 'sinav': ('4h', KES, Z)}
    z = Panel(D, p, *CIFT[ne]); print(p, ne, len(z.S), 'hisse', z.U[0], z.U[-1], 'bozuk', z.bozuk); tablo([z.kiyas(k) for k in z.kural])
