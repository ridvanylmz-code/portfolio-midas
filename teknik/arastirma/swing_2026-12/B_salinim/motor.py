"""B görevi motoru: günlük bar, yalnız alış, işlem getirisi (% net). Karar r kapanışı -> r+1 açılışı ya da r+1 limit emri."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from numba import njit
from ortak import yukle, liste, atr, ON
def maliyet(s, g): return 0.05 if g == 'SP' else 0.15      # tek yön %
def oku(s, sinav=False):
    """Hacimsiz (tatil/bayat) barlar atılır; düz barı %10'dan çok olan ya da <260 barlı seri kullanılmaz."""
    d = yukle(s, 'd1', sinav); d = d[d.v > 0]
    d = d[d.c.pct_change().ne(0) | (d.h > d.l)].reset_index(drop=True)
    if len(d) < 260 or (d.h == d.l).mean() > .1: return None
    return d
def yapay_g(d, tohum=0):
    """Günlük barların (boşluk+şekil) sırası karışık: avantaj sıfır olmalı."""
    n = len(d); p = np.random.default_rng(tohum).permutation(np.arange(1, n)); pc = d.c.values[:-1]
    X = d[['o', 'h', 'l', 'c']].values[1:] / pc[:, None]; X = X[p-1]; lv = d.c.values[0]*np.r_[1, np.cumprod(X[:, 3])[:-1]]
    y = d.iloc[1:].copy(); y[['o', 'h', 'l', 'c']] = X*lv[:, None]; y['v'] = d.v.values[p]; return y.reset_index(drop=True)
def yuruyus(d, tohum=0, m=60):
    """Gerçek sıfır: gün içi de rastgele yürüyüş (gece payı ve oynaklık karışık günlerden). yapay_g gün içi dönüşü SAKLAR, bu saklamaz."""
    q = np.random.default_rng(tohum); n = len(d); p = q.permutation(np.arange(1, n)); pc = d.c.values[:-1]
    gece = np.log(d.o.values[1:]/pc)[p-1]; gun = np.log(d.h.values[1:]/d.l.values[1:])[p-1]/1.6
    gece = gece*q.choice([-1, 1], n-1); Z = q.standard_normal((n-1, m))*(gun/np.sqrt(m))[:, None]-(gun**2/2/m)[:, None]; Y = np.cumsum(Z, 1)
    gece -= np.log(np.cosh(gece)); lo = np.log(d.c.values[0])+np.r_[0, np.cumsum(gece+Y[:, -1])[:-1]]+gece
    y = d.iloc[1:].copy(); y['o'] = np.exp(lo); y['h'] = np.exp(lo+np.maximum(0, Y.max(1))); y['l'] = np.exp(lo+np.minimum(0, Y.min(1))); y['c'] = np.exp(lo+Y[:, -1]); y['v'] = d.v.values[p]; return y.reset_index(drop=True)
def ema(x, n): return x.ewm(span=n, adjust=False).mean()
def rsi(c, n):
    f = c.diff(); u = f.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); a = (-f).clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    return 100*u/(u+a).replace(0, np.nan)
def gost(d):
    c, h, l = d.c, d.h, d.l; G = {}
    G['A'] = atr(d); G['r2'] = rsi(c, 2); G['r3'] = rsi(c, 3); G['ibs'] = ((c-l)/(h-l).replace(0, np.nan)).fillna(.5)
    dn = (c < c.shift()).astype(int); G['dus'] = dn.groupby((dn == 0).cumsum()).cumsum()
    G['z'] = (c-c.rolling(20).mean())/c.rolling(20).std(); G['s200'] = c.rolling(200).mean()
    for n in (5, 10, 21, 34, 50): G[f'e{n}'] = ema(c, n)
    G['kij'] = (h.rolling(26).max()+l.rolling(26).min())/2
    H = h.rolling(20).max(); L = l.rolling(60).min(); yeni = h.rolling(20).apply(np.argmax, raw=True) > 9   # tepe son 10 barda
    for f in (38, 50, 62): G[f'f{f}'] = (H-(H-L)*f/100).where(yeni & ((H-L) > 4*G['A']))
    G['t20'] = H.shift(); G['t55'] = h.rolling(55).max().shift(); G['vo'] = d.v/d.v.rolling(20).mean().shift(); G['d10'] = c.rolling(10).min().shift()
    G['para'] = (c*d.v).rolling(20).median(); G['yuk'] = (c > G['s200']) & (G['e50'] > G['s200'])
    return pd.DataFrame(G)
# --- çıkışlar: (tip, azami gün, hedef ATR, stop ATR)
CIK = {'ilkyukselen': (1, 10, 0, 0), 'EMA5ustu': (2, 10, 0, 0), 'EMA10ustu': (3, 15, 0, 0), 'hedef1A_5g': (0, 5, 1, 0), 'hedef1A_stop2A_10g': (0, 10, 1, 2),
       'sure5g': (0, 5, 0, 0), 'EMA5_stop3A': (2, 10, 0, 3), 'hedef2A_stop2A_10g': (0, 10, 2, 2), 'dip10_40g': (4, 40, 0, 3), 'sure20g': (0, 20, 0, 0)}
@njit(cache=True)
def cik(o, h, l, c, e5, e10, d10, f, g, A, tip, az, hed, st):
    """f günü g fiyatından alınmış; çıkış fiyatı ve günü. Kapanış kararları ertesi açılışta; hedef f+1'den; stop f günü de (limitin altındaki dip dolumdan sonradır)."""
    n = len(c); T = g+hed*A if hed > 0 else 1e18; S = g-st*A if st > 0 else -1.
    for i in range(f, n):
        if i > f:
            if o[i] <= S: return o[i], i
            if o[i] >= T: return o[i], i
        if l[i] <= S: return S, i
        if i > f and h[i] >= T: return T, i
        y = (tip == 1 and i > 0 and c[i] > c[i-1]) or (tip == 2 and c[i] > e5[i]) or (tip == 3 and c[i] > e10[i]) or (tip == 4 and c[i] < d10[i])
        if y or i-f+1 >= az: return (o[i+1], i+1) if i+1 < n else (c[i], i)
    return c[n-1], n-1
@njit(cache=True)
def taban(o, h, l, c, e5, e10, d10, A, tip, az, hed, st):
    """Her r için r+1 açılışından alış getirisi % (brüt)."""
    n = len(c); R = np.full(n, np.nan)
    for r in range(n-1-az):
        if A[r] > 0: R[r] = 100*(cik(o, h, l, c, e5, e10, d10, r+1, o[r+1], A[r], tip, az, hed, st)[0]/o[r+1]-1)
    return R
@njit(cache=True)
def islem(o, h, l, c, e5, e10, d10, A, sin, lim, gec, tip, az, hed, st, ustuste):
    """sin[r]: r kapanışında aday. lim[r]>0 ise ertesi gün limit (gec×ATR geçme şartı), 0 ise açılış. Hissede aynı anda tek pozisyon."""
    n = len(c); out = []; r = 0
    while r < n-1-az:
        if sin[r] and A[r] > 0:
            f = r+1; L = lim[r]; g = o[f] if L == 0 else (min(o[f], L) if (o[f] <= L or l[f] <= L-gec*A[r]) else 0.)
            if g > 0:
                x, e = cik(o, h, l, c, e5, e10, d10, f, g, A[r], tip, az, hed, st); out.append((r, e, g, x))
                if not ustuste: r = max(e-1, r); r += 1; continue
        r += 1
    return out
# --- girişler: ad -> (sinyal, limit dizisi ya da 0)
def giris(ad, d, G):
    c, A = d.c, G.A; s, *k = ad.split('+'); T = {'rsi2<10': G.r2 < 10, 'rsi2<5': G.r2 < 5, 'rsi3<15': G.r3 < 15, 'ibs<.2': G.ibs < .2, 'dus3': G.dus >= 3, 'dus4': G.dus >= 4, 'z<-2': G.z < -2,
        'her': c > 0, 'kirilim20': c > G.t20, 'kirilim20v': (c > G.t20) & (G.vo > 1.5), 'kirilim55v': (c > G.t55) & (G.vo > 1.5)}
    if s in T: return T[s].values, (c-float(k[0])*A).values if k else np.zeros(len(c))
    L = G[s]; return ((c > L) & ((c-L) < 2*A)).values, L.fillna(0).values      # geri çekilme seviyesi: fiyat üstünde, 2 ATR içinde
FIL = {'yok': lambda G, R: np.ones(len(G), bool), 'trend': lambda G, R: G.yuk.values.astype(bool), 'dususte': lambda G, R: ~G.yuk.values.astype(bool) & G.s200.notna().values,
       'rejim': lambda G, R: R.up.values, 'rejimkotu': lambda G, R: ~R.up.values, 'trend+rejim': lambda G, R: G.yuk.values.astype(bool) & R.up.values,
       'vix<25': lambda G, R: (R.vix < 25).values, 'vix>25': lambda G, R: (R.vix >= 25).values}
def rejim(pz, sinav):
    x = yukle('BIST_XU100' if pz == 'BIST' else 'ABD_SPY', 'd1', sinav); v = yukle('ABD_^VIX', 'd1', sinav)
    return pd.DataFrame({'t': x.t, 'up': x.c > ema(x.c, 200)}), pd.DataFrame({'t': v.t, 'vix': v.c})
def bagla(d, pz, sinav):
    a, v = rejim(pz, sinav); q = pd.merge_asof(d[['t']], a, on='t')
    if pz == 'BIST': v = v.assign(t=v.t+pd.Timedelta(days=1))    # ABD kapanışı BIST'ten sonra
    q = pd.merge_asof(q, v, on='t'); q['up'] = q.up.fillna(False).astype(bool); return q
def calis(s, g, kurallar, sinav=False, bas=None, yap=None, gec=0.0, mal=None, ustuste=False, azpara=None):
    """kurallar: [(giris, filtre, çıkış)] -> işlem tablosu. bas: ilk işlem günü (sınavda KES)."""
    d = oku(s, sinav)
    if d is None: return None
    if yap is not None: d = yuruyus(d, -yap) if yap < 0 else yapay_g(d, yap)
    G = gost(d); R = bagla(d, s[:4].strip('_'), sinav); m = maliyet(s, g) if mal is None else mal
    ok = G.s200.notna().values & (G.A/d.c < .25).values & (np.arange(len(d)) >= 210)
    if s.startswith('ABD'): ok &= (G.para > (2e6 if azpara is None else azpara)).values
    if bas: ok &= (d.t >= bas).values
    P = [d[x].values for x in 'ohlc']+[G.e5.values, G.e10.values, G.d10.values, G.A.values]; TB = {}; out = []
    for j, (gi, fi, ck) in enumerate(kurallar):
        F = ok & FIL[fi](G, R); s_, L = giris(gi, d, G)
        if (fi, ck) not in TB:
            b = taban(*P, *CIK[ck]); b[~F] = np.nan; TB[fi, ck] = (pd.Series(b).groupby(d.t.dt.year.values).transform('mean').values, b)   # aynı hisse, aynı takvim yılı, aynı filtre: rastgele gün
        w = islem(*P, s_ & F, L, gec, *CIK[ck], ustuste)
        if not w: continue
        w = np.array(w); r = w[:, 0].astype(int); e = w[:, 1].astype(int)
        out.append(pd.DataFrame(dict(k=j, s=s, r=r, t=d.t.values[r+1], e=d.t.values[e], sure=e-r, g=w[:, 2], x=w[:, 3], net=100*(w[:, 3]/w[:, 2]-1)-2*m, rast=TB[fi, ck][0][r]-2*m, atrp=(100*G.A/d.c).values[r])))
    if not out: return None
    X = pd.concat(out); X.attrs = {}; return X
def boot(X, kol, B=400):
    """haftalık blok bootstrap t."""
    w = X.t.dt.to_period('W').cat.codes if False else pd.factorize(X.t.dt.to_period('W'))[0]; q = pd.DataFrame({'w': w, 'v': X[kol].values}).dropna().groupby('w').v.agg(['sum', 'count']).values
    if len(q) < 8: return np.nan
    i = np.random.default_rng(0).integers(0, len(q), (B, len(q))); b = q[i, 0].sum(1)/np.maximum(1, q[i, 1].sum(1)); return q[:, 0].sum()/q[:, 1].sum()/b.std()
def tablo(X, kurallar):
    S = []
    for k, x in X.groupby('k'):
        x = x.assign(fark=x.net-x.rast); yil = (x.t.max()-x.t.min()).days/365.25 or 1
        # aynı takvim ayı bileşeni: dönem yarıları
        o = x.t.median(); q = x.t.dt.year
        S.append((*kurallar[k], len(x), x.net.mean(), x.net.median(), 100*(x.net > 0).mean(), x.sure.mean(), len(x)/yil/x.s.nunique(), x.rast.mean(), x.fark.mean(), boot(x, 'fark'), boot(x, 'net'), x.fark[q <= 2015].mean(), x.fark[q > 2015].mean(), x.net.quantile(.05)))
    return pd.DataFrame(S, columns='giris filtre cikis n net medyan isabet sure yilda rast fark t_fark t_net f_eski f_yeni kotu5'.split())
