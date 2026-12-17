"""v2.7 stop merdiveni araştırması: her hisse × periyot (15dk, 1s, 4s, 1H) için çıkış yöntemlerini olay çalışmasıyla sınar.
Veri: teknik/is/test/*_1h.csv (Veri-Dosyasi), teknik/is/test15/*_15m.csv, teknik/is/ham (teknik-data dalı: ABD 1G, BIST 4s).
Sinyal = kapanış çizginin altına İNİYOR (geçiş barı). Ölçüt: sinyalden sonra ufuk boyunca getiri, al-tut tabanına göre fark.
python3 teknik/kod/v27_stop_test.py  → teknik/is/test/v27_stop.csv + özet"""
import sys as _s
if __name__ != '__main__' and 'pytest' in _s.modules:   # pytest *_test.py diye toplamasın
    import pytest; pytest.skip('v27 araştırma betiği, elle çalıştırılır', allow_module_level=True)
import glob, json, os
import numpy as np, pandas as pd
np.seterr(divide='ignore', invalid='ignore')

HISSE = ['RKLB', 'CRWV', 'SGML', 'WYFI', 'UAMY', 'BIENY', 'SASA', 'SMRTG', 'MIATK', 'THYAO']
BIST = {'BIENY', 'SASA', 'SMRTG', 'MIATK', 'THYAO'}
ABD_BORSA = {'RKLB': 'NASDAQ', 'CRWV': 'NASDAQ', 'SGML': 'NASDAQ', 'WYFI': 'NASDAQ', 'UAMY': 'NYSE'}


def csv(p):
    d = pd.read_csv(p); d['t'] = pd.to_datetime(d.t); return d[['t', 'o', 'h', 'l', 'c']].sort_values('t').reset_index(drop=True)


def jsn(p):
    j = json.load(open(p)); d = pd.DataFrame(j if isinstance(j, list) else j['bars'])
    d['t'] = pd.to_datetime(d.t, unit='s'); return d[['t', 'o', 'h', 'l', 'c']]


def agg(d, key):
    return d.groupby(key, sort=True).agg(t=('t', 'first'), o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last')).reset_index(drop=True)


def dort_saat(d1):
    """1s → 4s: gün içinde ilk 4 bar, kalan barlar (TradingView seans hizası)."""
    gun = d1.t.dt.date; sira = d1.groupby(gun).cumcount() // 4
    return agg(d1, [gun, sira])


def haftalik(d):
    return agg(d, d.t.dt.to_period('W-FRI'))


def veri(h):
    V = {}
    V['15dk'] = csv(f'teknik/is/test15/{h}_15m.csv').iloc[:-1]           # son bar yarım olabilir
    d1 = csv(f'teknik/is/test/{h}_1h.csv'); V['1s'] = d1
    if h in BIST:
        d4 = jsn(f'teknik/is/ham/ohlcv_BIST_{h}_4h.json').iloc[:-1]; V['4s'] = d4; V['1H'] = haftalik(d4)
    else:
        V['4s'] = dort_saat(d1)
        g = f'teknik/is/ham/ohlcv_{ABD_BORSA[h]}_{h}_1D.json'
        V['1H'] = haftalik(jsn(g).iloc[:-1] if os.path.exists(g) else d1)
    return V


def rma(x, n): return x.ewm(alpha=1 / n, adjust=False).mean()


def atr(d, n=14):
    pc = d.c.shift(); tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1); return rma(tr, n)


def supertrend(d, n, m):
    a = atr(d, n).to_numpy(); hl = ((d.h + d.l) / 2).to_numpy(); c = d.c.to_numpy()
    up = hl - m * a; dn = hl + m * a; line = np.full(len(d), np.nan); yon = 1
    for i in range(1, len(d)):
        if np.isnan(a[i]): continue
        if c[i - 1] > up[i - 1]: up[i] = max(up[i], up[i - 1])
        if c[i - 1] < dn[i - 1]: dn[i] = min(dn[i], dn[i - 1])
        if yon == 1 and c[i] < up[i]: yon = -1
        elif yon == -1 and c[i] > dn[i]: yon = 1
        line[i] = up[i] if yon == 1 else dn[i]
    return pd.Series(np.where(c >= line, line, np.nan), index=d.index), pd.Series(up, index=d.index)


def psar(d, af0=.02, mx=.2):
    h, l = d.h.to_numpy(), d.l.to_numpy(); s = np.full(len(d), np.nan); up = True; ep = h[0]; af = af0; sar = l[0]
    for i in range(1, len(d)):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar: up = False; sar = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, mx)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar: up = True; sar = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, mx)
        s[i] = sar
    return pd.Series(s, index=d.index)


def pivot_dip(d, n):
    """Son onaylı dip (sol n, sağ n bar); onay n bar sonra gelir → ileriye bakmaz."""
    l = d.l; pv = (l == l.rolling(2 * n + 1, center=True).min())
    return l.where(pv).shift(n).ffill()


def yontemler(d, tf):
    c = d.c; A = atr(d); M = {}
    emas = (9, 21, 34, 50, 89, 200) if tf != '1H' else (10, 20, 30, 40)
    for n in emas: M[f'EMA{n}'] = c.ewm(span=n, adjust=False).mean()
    for k in (2, 3, 4, 5): M[f'Chandelier 22·{k}'] = d.h.rolling(22).max() - k * A
    for n, m in ((10, 2), (10, 3), (14, 3), (20, 4)): M[f'Supertrend {n},{m}'] = supertrend(d, n, m)[1]
    for n in ((3, 5, 10, 20) if tf != '1H' else (2, 3, 5)): M[f'Dip kırılımı n{n}'] = pivot_dip(d, n)
    for n in ((10, 20, 55, 100) if tf != '1H' else (4, 8, 13)): M[f'Donchian {n}'] = d.l.rolling(n).min().shift()
    M['PSAR'] = psar(d)
    M['Kijun 26'] = (d.h.rolling(26).max() + d.l.rolling(26).min()) / 2
    return M, A


UFUK_GUN = {'15dk': 1, '1s': 5, '4s': 10, '1H': 40}   # sinyalden sonra bakılan süre (işlem günü)


def bar_gun(d, tf):
    if tf == '1H': return 1 / 5
    return d.groupby(d.t.dt.date).size().median()


def olay(d, tf, cizgi, A):
    c = d.c.to_numpy(); L = cizgi.to_numpy(); n = len(d)
    H = max(2, int(round(UFUK_GUN[tf] * bar_gun(d, tf))))
    alt = c < L; sig = np.zeros(n, bool); sig[1:] = alt[1:] & ~alt[:-1] & ~np.isnan(L[1:]) & ~np.isnan(L[:-1])
    bas = 250 if tf != '1H' else 60
    sig[:bas] = False; sig[n - H:] = False
    fwd = np.full(n, np.nan); fwd[:n - H] = c[H:] / c[:n - H] - 1
    # geri dönüş: 3 bar içinde çizginin üstüne kapanış (testere)
    geri = np.array([np.any(c[i + 1:i + 4] > L[i]) if i + 4 < n else False for i in range(n)])   # sinyal seviyesinin üstüne dönüş
    # ufuk içinde en derin kapanış (kaçınılan düşüş) ve en yüksek kapanış (pişmanlık), ATR biriminde
    lo = pd.Series(c[::-1]).rolling(H, min_periods=1).min().to_numpy()[::-1]
    hi = pd.Series(c[::-1]).rolling(H, min_periods=1).max().to_numpy()[::-1]
    a = A.to_numpy()
    lo1 = np.r_[lo[1:], np.nan]; hi1 = np.r_[hi[1:], np.nan]
    return sig, fwd, geri, (c - lo1) / a, (hi1 - c) / a, H


RNG = np.random.default_rng(7)


def calis():
    rows = []
    for h in HISSE:
        for tf, d in veri(h).items():
            d = d.dropna().reset_index(drop=True); M, A = yontemler(d, tf)
            yil = max((d.t.iat[-1] - d.t.iat[0]).days / 365, .1); m = int(len(d) * .6)
            for ad, L in M.items():
                sig, fwd, geri, kac, pis, H = olay(d, tf, L, A)
                gec = np.where(~np.isnan(fwd))[0]; gec = gec[gec >= (250 if tf != '1H' else 60)]; k = int(sig.sum())
                p_sans = (RNG.choice(fwd[gec], (500, k)).mean(axis=1) <= fwd[sig].mean()).mean() if k > 2 else np.nan
                for dn, sl in (('eg', slice(0, m)), ('te', slice(m, len(d)))):
                    base = np.nanmean(fwd[sl]); s = sig[sl]; f = fwd[sl][s]
                    if len(f) == 0:
                        rows.append(dict(h=h, tf=tf, ad=ad, d=dn, n=0)); continue
                    rows.append(dict(h=h, tf=tf, ad=ad, d=dn, n=len(f), yil=s.sum() / (yil * (.6 if dn == 'eg' else .4)),
                                     ort=f.mean(), base=base, edge=base - f.mean(), isab=(f < 0).mean(),
                                     testere=geri[sl][s].mean(), kac=np.nanmean(kac[sl][s]), pis=np.nanmean(pis[sl][s]),
                                     t=(base - f.mean()) / (f.std(ddof=1) / np.sqrt(len(f))) if len(f) > 2 else np.nan, H=H, p=p_sans))
    return pd.DataFrame(rows)


TAVAN = {'15dk': 120, '1s': 50, '4s': 25, '1H': 6}   # yılda en fazla sinyal (15dk ≈ haftada 2, 1s ≈ haftada 1)


def sec(R):
    """Hisse × periyot için en iyi yöntem: eğitimde kenar t-değeri, testte kenar > 0 ve isabet ≥ %50 şartı.
    Yeterli sinyal: eğitimde ≥ 6 (haftalıkta ≥ 4)."""
    P = R.pivot_table(index=['h', 'tf', 'ad'], columns='d', values=['p', 'n', 'edge', 't', 'isab', 'testere', 'yil', 'kac', 'pis'])
    P.columns = [f'{a}_{b}' for a, b in P.columns]; P = P.reset_index()
    P['min_n'] = np.where(P.tf == '1H', 4, 6)
    P['tavan'] = P.tf.map(TAVAN)
    ok = (P.n_eg >= P.min_n) & (P.n_te >= P.min_n / 2) & (P[['yil_eg', 'yil_te']].mean(axis=1) <= P.tavan)
    P['gecer'] = ok & (P.edge_eg > 0) & (P.edge_te > 0) & (P.isab_te >= .5) & (P.p_eg <= .1)   # p: tam dönem, rastgele sinyale göre şans
    P['puan'] = P.t_eg.fillna(-9) + P.t_te.fillna(-9)
    return P


if __name__ == '__main__':
    R = calis(); R.to_csv('teknik/is/test/v27_stop.csv', index=False)
    P = sec(R); P.to_csv('teknik/is/test/v27_stop_secim.csv', index=False)
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
    for (h, tf), G in P.groupby(['h', 'tf'], sort=False):
        G = G.sort_values(['gecer', 'puan'], ascending=False).head(3)
        print(h, tf); print(G[['ad', 'gecer', 'puan', 'n_eg', 'n_te', 'yil_te', 'edge_eg', 'edge_te', 'isab_eg', 'isab_te', 'testere_te', 'kac_te', 'pis_te']].round(3).to_string(index=False))
