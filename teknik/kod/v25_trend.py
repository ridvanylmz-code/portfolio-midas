"""Trend takip sistemleri taraması — 10 hisse, 1s/4s/1G, yalnız alış (trend başı = giriş, trend sonu = çıkış).

python3 teknik/kod/v25_trend.py
Sinyaller bar kapanışında, işlem SONRAKİ barın açılışında. Maliyet tek yön %0,10. Eğitim ilk %60, test son %40.
Ölçüler: işlem başına net, şans yüzdeliği (aynı sayı/süre rastgele işlem, 300 tekrar), piyasada kalma oranı,
özsermaye: yıllık getiri, Sharpe, en büyük düşüş — al-tut ile kıyas (aynı dönem).
"""
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from v25_tdseq import yukle
RNG = np.random.default_rng(9); M = 0.001
YILBAR = {'1s': 252 * 7, '4s': 252 * 2, '1G': 252}

def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def atr(d, n=14):
    tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()

def supertrend(d, n, k):
    a = atr(d, n).to_numpy(); hl = ((d.h + d.l) / 2).to_numpy(); c = d.c.to_numpy(); N = len(c)
    up = hl - k * a; dn = hl + k * a; yon = np.ones(N, bool); fu = up.copy(); fd = dn.copy()
    for i in range(1, N):
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        yon[i] = True if c[i] > fd[i - 1] else (False if c[i] < fu[i - 1] else yon[i - 1])
    return pd.Series(yon, index=d.index)

def psar(d, af0=.02, afm=.2):
    h, l = d.h.to_numpy(), d.l.to_numpy(); N = len(h); yon = np.ones(N, bool); s = l[0]; ep = h[0]; af = af0; up = True
    for i in range(1, N):
        s = s + af * (ep - s)
        if up:
            s = min(s, l[i - 1], l[max(0, i - 2)])
            if l[i] < s: up = False; s = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afm)
        else:
            s = max(s, h[i - 1], h[max(0, i - 2)])
            if h[i] > s: up = True; s = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afm)
        yon[i] = up
    return pd.Series(yon, index=d.index)

def ozellik(d):
    c = d.c; A = atr(d)
    f = {}
    for n in (9, 20, 21, 50, 55, 89): f[n] = ema(c, n)
    f['A'] = A
    for n in (10, 20, 55): f[f'hh{n}'] = d.h.rolling(n).max().shift(1); f[f'll{n}'] = d.l.rolling(n).min().shift(1)
    f['st3'] = supertrend(d, 10, 3); f['st2'] = supertrend(d, 10, 2)
    m = ema(c, 12) - ema(c, 26); f['macd'] = m; f['sig'] = ema(m, 9)
    up = d.h.diff(); dn = -d.l.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0), index=d.index).ewm(alpha=1/14, adjust=False).mean()
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0), index=d.index).ewm(alpha=1/14, adjust=False).mean()
    pdi = 100 * pdm / A; mdi = 100 * mdm / A; dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    f['pdi'], f['mdi'], f['adx'] = pdi, mdi, dx.ewm(alpha=1/14, adjust=False).mean()
    tk = (d.h.rolling(9).max() + d.l.rolling(9).min()) / 2; kj = (d.h.rolling(26).max() + d.l.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((d.h.rolling(52).max() + d.l.rolling(52).min()) / 2).shift(26)
    f['tk'], f['kj'], f['bulut'] = tk, kj, np.maximum(sa, sb)
    f['sar'] = psar(d)
    hac = (d.o + d.h + d.l + d.c) / 4; hao = hac.to_numpy().copy(); hv = hac.to_numpy()
    for i in range(1, len(hao)): hao[i] = (hao[i - 1] + hv[i - 1]) / 2
    f['ha'] = pd.Series(hv > hao, index=d.index)
    f['chand'] = d.h.rolling(22).max() - 3 * A
    return f

def sistemler(d, f):
    c = d.c; x = lambda a, b: (a > b) & (a.shift() <= b.shift())
    S = {
        'Donchian 20/10': (c > f['hh20'], c < f['ll10']),
        'Donchian 55/20 (Turtle)': (c > f['hh55'], c < f['ll20']),
        'Donchian 20 + Chandelier 3ATR': (c > f['hh20'], c < f['chand']),
        'EMA 9/21 kesişim': (x(f[9], f[21]), x(f[21], f[9])),
        'EMA 21/55 kesişim': (x(f[21], f[55]), x(f[55], f[21])),
        'Supertrend 10,3': (f['st3'] & ~f['st3'].shift(fill_value=True), ~f['st3']),
        'Supertrend 10,2': (f['st2'] & ~f['st2'].shift(fill_value=True), ~f['st2']),
        'MACD sinyal (>0)': (x(f['macd'], f['sig']) & (f['macd'] > 0), f['macd'] < f['sig']),
        'ADX>25 +DI baskın': ((f['adx'] > 25) & (f['pdi'] > f['mdi']), f['pdi'] < f['mdi']),
        'Ichimoku bulut üstü + TK': ((c > f['bulut']) & (f['tk'] > f['kj']), c < f['kj']),
        'Parabolic SAR': (f['sar'] & ~f['sar'].shift(fill_value=True), ~f['sar']),
        'Keltner kırılımı (EMA20+2ATR)': (c > f[20] + 2 * f['A'], c < f[20]),
        'Heikin-Ashi renk': (f['ha'] & ~f['ha'].shift(fill_value=True), ~f['ha']),
        'Donchian 20/10 + EMA89 filtresi': ((c > f['hh20']) & (c > f[89]), c < f['ll10']),
        'Supertrend 10,3 + EMA89 filtresi': (f['st3'] & ~f['st3'].shift(fill_value=True) & (c > f[89]), ~f['st3']),
    }
    return S

def calis(d, gir, cik):
    g = gir.fillna(False).to_numpy(); k = cik.fillna(False).to_numpy(); n = len(g); T = []; i = 0
    while i < n - 2:
        if not g[i]: i += 1; continue
        e = i + 1; j = e
        while j < n - 1 and not k[j]: j += 1
        x = min(j + 1, n - 1); T.append((e, x)); i = x
    return T

def esitlik(T, o, n):
    p = np.zeros(n); r = np.zeros(n); oo = np.r_[o[1:] / o[:-1] - 1, 0]
    for e, x in T: p[e:x] = 1; r[e] -= M; r[x] -= M
    return p * oo + r, p

def ozet(r, yb):
    if len(r) < 10 or r.std() == 0: return np.nan, np.nan, np.nan
    eq = np.cumprod(1 + r); yil = (eq[-1]) ** (yb / len(r)) - 1
    return yil, r.mean() / r.std() * np.sqrt(yb), (eq / np.maximum.accumulate(eq) - 1).min()

def sans(T, o, tekrar=300):
    n = len(o); s = np.array([x - e for e, x in T]); m = []
    for _ in range(tekrar):
        e = RNG.integers(0, n - s - 1); m.append(np.mean(o[e + s] / o[e] - 1 - 2 * M))
    return np.array(m)

def main():
    rows = []
    for tf in ('1s', '4s', '1G'):
        for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
            h = os.path.basename(p).split('_')[0]; d = yukle(p, tf); f = ozellik(d); o = d.o.to_numpy(); n = len(d)
            m = int(n * .6); yil = (d.t.iat[-1] - d.t.iat[0]).days / 365; bh = np.r_[o[1:] / o[:-1] - 1, 0]
            for ad, (gi, ci) in sistemler(d, f).items():
                T = calis(d, gi, ci); r, pz = esitlik(T, o, n)
                for dn, sl in (('eg', slice(100, m)), ('te', slice(m, n))):
                    TT = [t for t in T if sl.start <= t[0] < sl.stop]
                    if len(TT) < 2: continue
                    tr = np.array([o[x] / o[e] - 1 - 2 * M for e, x in TT]); s = sans(TT, o)
                    y, sh, dd = ozet(r[sl], YILBAR[tf]); by, bsh, bdd = ozet(bh[sl], YILBAR[tf])
                    rows.append(dict(tf=tf, ad=ad, h=h, d=dn, n=len(TT), yil_n=len(T) / yil, ort=tr.mean(), isb=(tr > 0).mean(),
                                     yuz=(s < tr.mean()).mean(), pz=pz[sl].mean(), y=y, sh=sh, dd=dd, by=by, bsh=bsh, bdd=bdd))
    R = pd.DataFrame(rows); R.to_csv('teknik/is/test/trend_sonuc.csv', index=False)
    for tf in ('1s', '4s', '1G'):
        print(f'\n=== {tf} ===  (sütunlar: işlem/yıl · net/işlem eğt/test · isabet · şanstan iyi eğt·test · piyasada % · Sharpe eğt/test (al-tut) · en büyük düşüş test (al-tut))')
        Z = []
        for ad, G in R[R.tf == tf].groupby('ad', sort=False):
            e, t = G[G.d == 'eg'], G[G.d == 'te']
            Z.append((t.sh.mean(), f"{ad:34s} {G.yil_n.mean():5.1f} | {e.ort.mean()*100:+.2f}%/{t.ort.mean()*100:+.2f}% | {G.isb.mean():.2f} | "
                      f"{int((e.yuz>.5).sum())}/{len(e)}·{int((t.yuz>.5).sum())}/{len(t)} | %{G.pz.mean()*100:3.0f} | "
                      f"{e.sh.mean():+.2f}/{t.sh.mean():+.2f} ({e.bsh.mean():+.2f}/{t.bsh.mean():+.2f}) | {t.dd.mean()*100:4.0f}% ({t.bdd.mean()*100:4.0f}%)"))
        for _, s in sorted(Z, key=lambda z: -z[0]): print(s)

if __name__ == '__main__':
    main()
