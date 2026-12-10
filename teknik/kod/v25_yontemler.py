"""v2.5 geniş yöntem taraması (MCP'siz, günlük bar; 1s veriden üretilir).

python3 teknik/kod/v25_yontemler.py [--klasor teknik/is/test]

Her yöntem ticaret porsiyonu ağırlığı w ∈ {0, 0.5, 1} üretir (başta 1).
 - Seviye yöntemleri (Bollinger, Keltner, pivot, Fibonacci): seviyeler DÜNE kadarki veriden;
   gün içinde üst seviyeye değerse 0.5 sat, alt seviyeye değerse 0.5 al (dolum = seviye ya da açılış).
 - Kapanış yöntemleri (Donchian/Darvas, Ichimoku, Supertrend, EMA, MACD, RSI, Stokastik): kapanışta karar.
 - Rastgele: aynı sıklıkta rastgele değişen w (şans kıyası).
Ölçüt: zamanlama alfası (%) = Σ getiri − ort(w)·Σ al-tut getirisi (log, maliyet %0,15 düşülmüş).
Seçim deneyleri: ortak · hisse başına · moda göre (Trend/Bant/Savunma). Eğitim ilk %60 gün, test son %40.
Elliott otomatik test edilmez (sayım yoruma dayalı).
UYARI: seviye_sim/kirilim_sim günlük barda iki seviyeye birden değilen günü atlar = gün içi ileriye bakma.
Seviye yöntemleri için doğru sonuç v25_pivot.py (1s, olay sırası korunur). Kapanış yöntemleri etkilenmez.
"""
import argparse, glob, os
import numpy as np
import pandas as pd

MALIYET = 0.0015


def gunluk(yol):
    df = pd.read_csv(yol); df['t'] = pd.to_datetime(df.t); df['gun'] = df.t.dt.date
    g = df.groupby('gun').agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
    g.index = pd.to_datetime(g.index)
    return g


def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def rma(s, n): return s.ewm(alpha=1 / n, adjust=False).mean()


def gostergeler(g):
    o, h, l, c = g.o, g.h, g.l, g.c
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    g['atr'] = rma(tr, 14)
    for n in (9, 21, 34, 50, 55, 89):
        g[f'e{n}'] = ema(c, n)
    up, dn = h.diff(), -l.diff()
    pdi = 100 * rma(pd.Series(np.where((up > dn) & (up > 0), up, 0.0), g.index), 14) / g.atr
    mdi = 100 * rma(pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), g.index), 14) / g.atr
    adx = rma(100 * (pdi - mdi).abs() / (pdi + mdi), 14)
    g['mod'] = np.select([(c > g.e21) & (g.e21 > g.e34) & (g.e34 > g.e89) & (adx > 25) & (pdi > mdi),
                          (c < g.e21) & (g.e21 < g.e34) & (g.e34 < g.e89) & (adx > 25) & (mdi > pdi)], [1, -1], 0)
    g['mod'] = g['mod'].shift(1)  # dünkü mod
    return g


def rsi(c, n):
    d = c.diff()
    return 100 - 100 / (1 + rma(d.clip(lower=0), n) / rma(-d.clip(upper=0), n))


# ---------- seviye yöntemleri: (üst, alt) dünden ----------
def seviye_yontemleri(g):
    c, h, l = g.c, g.h, g.l
    Y = {}
    for n, k in [(20, 2.0), (20, 1.5), (10, 1.5)]:
        m, s = c.rolling(n).mean(), c.rolling(n).std()
        Y[f'Bollinger {n},{k}'] = ((m + k * s).shift(), (m - k * s).shift())
    for k in (1.5, 2.0):
        Y[f'Keltner 20,{k}'] = ((ema(c, 20) + k * g.atr).shift(), (ema(c, 20) - k * g.atr).shift())
    # günlük ve haftalık klasik pivot R1/S1
    P = (h + l + c) / 3
    Y['Pivot günlük R1/S1'] = ((2 * P - l).shift(), (2 * P - h).shift())
    wk = g.resample('W-FRI').agg({'h': 'max', 'l': 'min', 'c': 'last'})
    Pw = (wk.h + wk.l + wk.c) / 3
    # bu haftanın seviyeleri = geçen haftanın H/L/C'sinden
    wkey = g.index.to_period('W-FRI').to_timestamp('D', how='end').normalize()
    lv = pd.DataFrame({'r1': (2 * Pw - wk.l).shift(), 's1': (2 * Pw - wk.h).shift()})
    lv.index = lv.index.normalize()
    Y['Pivot haftalık R1/S1'] = (pd.Series(lv.r1.reindex(wkey).to_numpy(), g.index), pd.Series(lv.s1.reindex(wkey).to_numpy(), g.index))
    for n in (20, 55):
        H, L = h.rolling(n).max().shift(), l.rolling(n).min().shift()
        for al, sat in [(0.618, 0.236), (0.5, 0.236), (0.786, 0.382)]:
            Y[f'Fib {n}g al%{int(al*1000)/10} sat%{int(sat*1000)/10}'] = (H - sat * (H - L), H - al * (H - L))
    return Y


def seviye_sim(g, ust, alt):
    o, h, l, c = (g[x].to_numpy() for x in 'ohlc')
    U, L = np.asarray(ust, float), np.asarray(alt, float)
    n = len(g); w = np.ones(n); ret = np.zeros(n); wp = 1.0
    for t in range(1, n):
        wn, fill = wp, None
        su = not np.isnan(U[t]) and h[t] >= U[t] and wp > 0
        al = not np.isnan(L[t]) and l[t] <= L[t] and wp < 1
        if su and not al:
            wn, fill = wp - 0.5, max(o[t], U[t])
        elif al and not su:
            wn, fill = wp + 0.5, min(o[t], L[t])
        if fill is None:
            ret[t] = wp * np.log(c[t] / c[t - 1])
        else:
            ret[t] = wp * np.log(fill / c[t - 1]) + wn * np.log(c[t] / fill) - abs(wn - wp) * MALIYET
        w[t] = wp = wn
    return w, ret


def kirilim_sim(g, ust, alt):
    """Ters seviye: üst seviye kırılınca 0.5 AL (stop emri), alt kırılınca 0.5 SAT."""
    o, h, l, c = (g[x].to_numpy() for x in 'ohlc')
    U, L = np.asarray(ust, float), np.asarray(alt, float)
    n = len(g); w = np.ones(n); ret = np.zeros(n); wp = 1.0
    for t in range(1, n):
        wn, fill = wp, None
        al = not np.isnan(U[t]) and h[t] >= U[t] and wp < 1
        su = not np.isnan(L[t]) and l[t] <= L[t] and wp > 0
        if al and not su:
            wn, fill = wp + 0.5, max(o[t], U[t])
        elif su and not al:
            wn, fill = wp - 0.5, min(o[t], L[t])
        if fill is None:
            ret[t] = wp * np.log(c[t] / c[t - 1])
        else:
            ret[t] = wp * np.log(fill / c[t - 1]) + wn * np.log(c[t] / fill) - abs(wn - wp) * MALIYET
        w[t] = wp = wn
    return w, ret


# ---------- kapanış yöntemleri: hedef w dizisi (kapanışta) ----------
def histerezis(on, off, kapali=0.0):
    w = np.ones(len(on)); s = 1.0
    for i in range(len(on)):
        if on[i]: s = 1.0
        elif off[i]: s = kapali
        w[i] = s
    return w


def adimli(sat, al):
    w = np.ones(len(sat)); s = 1.0
    for i in range(len(sat)):
        if sat[i]: s = max(0.0, s - 0.5)
        elif al[i]: s = min(1.0, s + 0.5)
        w[i] = s
    return w


def kapanis_yontemleri(g, rng):
    c, h, l = g.c, g.h, g.l
    Y = {}
    for n, m in [(20, 10), (55, 20)]:
        Y[f'Donchian/Darvas {n}/{m}'] = histerezis((c > h.rolling(n).max().shift()).to_numpy(), (c < l.rolling(m).min().shift()).to_numpy())
    ten = (h.rolling(9).max() + l.rolling(9).min()) / 2
    kij = (h.rolling(26).max() + l.rolling(26).min()) / 2
    sa = ((ten + kij) / 2).shift(26); sb = ((h.rolling(52).max() + l.rolling(52).min()) / 2).shift(26)
    Y['Ichimoku bulut+TK'] = histerezis(((c > np.maximum(sa, sb)) & (ten > kij)).to_numpy(), (c < np.minimum(sa, sb)).to_numpy())
    Y['Ichimoku TK kesişimi'] = np.where(ten > kij, 1.0, 0.0)
    for k in (2.0, 3.0):  # Supertrend(10,k)
        a = rma(pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1), 10)
        hl2 = (h + l) / 2; ub0, lb0 = (hl2 + k * a).to_numpy(), (hl2 - k * a).to_numpy(); cc = c.to_numpy()
        ub, lb = ub0.copy(), lb0.copy(); yon = np.ones(len(cc))
        for i in range(1, len(cc)):
            ub[i] = ub0[i] if (ub0[i] < ub[i - 1] or cc[i - 1] > ub[i - 1]) else ub[i - 1]
            lb[i] = lb0[i] if (lb0[i] > lb[i - 1] or cc[i - 1] < lb[i - 1]) else lb[i - 1]
            yon[i] = 1 if cc[i] > ub[i - 1] else (-1 if cc[i] < lb[i - 1] else yon[i - 1])
        Y[f'Supertrend 10,{k}'] = np.where(yon > 0, 1.0, 0.0)
    for f, s in [(9, 21), (21, 55), (50, 0)]:
        Y[f'EMA {f}/{s}' if s else 'Kapanış>EMA50'] = np.where((g[f'e{f}'] > g[f'e{s}']) if s else (c > g.e50), 1.0, 0.0)
    macd = ema(c, 12) - ema(c, 26)
    Y['MACD>sinyal'] = np.where(macd > ema(macd, 9), 1.0, 0.0)
    r14 = rsi(c, 14); r2 = rsi(c, 2)
    Y['RSI14 70/30'] = adimli((r14 > 70).to_numpy(), (r14 < 30).to_numpy())
    Y['RSI2 90/10'] = adimli((r2 > 90).to_numpy(), (r2 < 10).to_numpy())
    st = 100 * (c - l.rolling(14).min()) / (h.rolling(14).max() - l.rolling(14).min())
    k_ = st.rolling(3).mean()
    Y['Stokastik 80/20'] = adimli((k_ > 80).to_numpy(), (k_ < 20).to_numpy())
    for i in range(20):  # şans kıyası
        p = rng.uniform(0.05, 0.2); s = 1.0; w = np.ones(len(c))
        for t in range(len(c)):
            if rng.random() < p: s = rng.choice([0.0, 0.5, 1.0])
            w[t] = s
        Y[f'~Rastgele {i:02d}'] = w
    return Y


def kapanis_sim(g, w):
    c = g.c.to_numpy(); r = np.zeros(len(c)); r[1:] = np.log(c[1:] / c[:-1])
    w = np.nan_to_num(np.asarray(w, float), nan=1.0)
    wp = np.concatenate([[1.0], w[:-1]])
    ret = wp * r - np.abs(np.diff(np.concatenate([[1.0], w]))) * MALIYET
    return w, ret


def alfa(ret, w, r, maske):
    # w: gün sonu ağırlığı; günün getirisini taşıyan ağırlık ≈ önceki gün w
    wp = np.concatenate([[1.0], w[:-1]])[maske]
    return 100 * (ret[maske].sum() - wp.mean() * r[maske].sum()) if maske.sum() > 5 else np.nan


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--klasor', default='teknik/is/test'); a = ap.parse_args()
    rng = np.random.default_rng(7)
    satir = []
    for p in sorted(glob.glob(f'{a.klasor}/*_1h.csv')):
        hs = os.path.basename(p).split('_')[0]
        g = gostergeler(gunluk(p)).iloc[60:]  # ısınma
        c = g.c.to_numpy(); r = np.zeros(len(c)); r[1:] = np.log(c[1:] / c[:-1])
        n = len(g); b = int(n * 0.6); idx = np.arange(n); mod = g['mod'].to_numpy()
        sonuc = {}
        for ad, (u, l_) in seviye_yontemleri(g).items():
            sonuc[ad] = seviye_sim(g, u, l_)
            if ad.startswith('Pivot'):
                sonuc[ad + ' KIRILIM'] = kirilim_sim(g, u, l_)
        for ad, w in kapanis_yontemleri(g, rng).items():
            sonuc[ad] = kapanis_sim(g, w)
        for ad, (w, ret) in sonuc.items():
            for donem, dm in (('egitim', idx < b), ('test', idx >= b)):
                satir.append(dict(hisse=hs, yontem=ad, donem=donem, mod='tum', alfa=alfa(ret, w, r, dm), w_ort=w[dm].mean()))
                for mk, mv in (('Trend', 1), ('Bant', 0), ('Savunma', -1)):
                    satir.append(dict(hisse=hs, yontem=ad, donem=donem, mod=mk, alfa=alfa(ret, w, r, dm & (mod == mv))))
    t = pd.DataFrame(satir); t.to_csv(f'{a.klasor}/yontem_sonuc.csv', index=False)
    rapor(t)


def rapor(t):
    tum = t[t['mod'] == 'tum']
    pv = tum.pivot_table(index='yontem', columns='donem', values='alfa', aggfunc='mean')
    poz = tum.assign(p=tum.alfa > 0).pivot_table(index='yontem', columns='donem', values='p', aggfunc='mean')
    o = pd.DataFrame({'egitim': pv.egitim, 'test': pv.test, 'poz_eg': poz.egitim, 'poz_test': poz.test})
    o['rastgele'] = o.index.str.startswith('~')
    print('== 1) Ortak yöntem (10 hisse ortalaması), eğitime göre sıralı ==')
    print(o.sort_values('egitim', ascending=False).round(2).to_string())
    gercek = o[~o.rastgele]; rast = o[o.rastgele]
    print(f'\nEğitim-test sıra korelasyonu (gerçek yöntemler): {gercek.egitim.rank().corr(gercek.test.rank()):.2f}')
    print(f'Rastgele stratejiler: eğitim en iyi {rast.egitim.max():.1f}, test ort {rast.test.mean():.1f}, test %95 aralığı {rast.test.quantile(.025):.1f}…{rast.test.quantile(.975):.1f}')

    print('\n== 2) Hisse başına seçim: eğitimde en iyi gerçek yöntem → testte ==')
    gt = tum[~tum.yontem.str.startswith('~')]
    sec = []
    for hs, d in gt.groupby('hisse'):
        e = d[d.donem == 'egitim'].set_index('yontem').alfa; ts = d[d.donem == 'test'].set_index('yontem').alfa
        en = e.idxmax()
        sec.append(dict(hisse=hs, secilen=en, egitim=e[en], test=ts[en], test_tum_ort=ts.mean(), test_sira=int((ts > ts[en]).sum()) + 1, n=len(ts)))
    s = pd.DataFrame(sec); print(s.round(1).to_string(index=False))
    print(f'Seçilenin test ort: {s.test.mean():.1f} · tüm yöntemlerin test ort: {s.test_tum_ort.mean():.1f}')

    print('\n== 3) Moda göre seçim (10 hisse birlikte): eğitimde en iyi → testte ==')
    gm = t[(t['mod'] != 'tum') & ~t.yontem.str.startswith('~')]
    for mk, d in gm.groupby('mod'):
        pv = d.pivot_table(index='yontem', columns='donem', values='alfa', aggfunc='mean').dropna()
        en = pv.egitim.idxmax()
        top = pv.sort_values('egitim', ascending=False).head(3)
        print(f'{mk:8s} seçilen: {en:28s} eğitim {pv.egitim[en]:6.1f} → test {pv.test[en]:6.1f} | tüm yöntem test ort {pv.test.mean():5.1f} | sıra korelasyonu {pv.egitim.rank().corr(pv.test.rank()):.2f}')
        print('          ilk 3 (eğitim→test): ' + ' · '.join(f'{i} {r.egitim:.1f}→{r.test:.1f}' for i, r in top.iterrows()))


if __name__ == '__main__':
    main()
