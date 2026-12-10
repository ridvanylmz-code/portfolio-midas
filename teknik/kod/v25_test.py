"""v2.5 salınım testi (MCP'siz): 1s veriyle "SAT çizgisinde sat, AL çizgisinde geri al" kuralları.

Kullanım: python3 teknik/kod/v25_test.py [--klasor teknik/is/test]
Girdi: <HİSSE>_1h.csv (t,o,h,l,c,v) — get-ohlcv columns çıktısından.

Model: ticaret porsiyonu ağırlığı w ∈ {0, 0.5, 1}; başta 1 (hisse elde).
SAT-1'de w −0.5, SAT-2'de w −0.5; AL-1'de +0.5, AL-2'de +0.5. Her çizgi haftada bir kez.
Seviyeler her haftanın ilk barında dünkü kapanmış günlük veriden kurulur (ileriye bakma yok).
Ölçüt: zamanlama alfası = Σ w(t−1)·r(t) − ort(w)·Σ r(t)  (log getiri, %).
  > 0 ise kural, aynı ortalama pozisyonla rastgele tutmaktan iyi. Ayrıca al-tut'a göre fark.
Eğitim = ilk %60 bar, test = son %40. Komisyon+kayma işlem başına %0,15.
"""
import argparse, glob, itertools, os
import numpy as np
import pandas as pd

MALIYET = 0.0015


def gunluk_gostergeler(df):
    g = df.groupby('gun').agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
    c, h, l = g.c, g.h, g.l
    for n in (21, 34, 89):
        g[f'e{n}'] = c.ewm(span=n, adjust=False).mean()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    g['atr'] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr_ = tr.ewm(alpha=1 / 14, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, g.index).ewm(alpha=1 / 14, adjust=False).mean() / atr_
    mdi = 100 * pd.Series(mdm, g.index).ewm(alpha=1 / 14, adjust=False).mean() / atr_
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    g['adx'], g['pdi'], g['mdi'] = dx.ewm(alpha=1 / 14, adjust=False).mean(), pdi, mdi
    d = c.diff()
    rs = d.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    g['rsi2'] = 100 - 100 / (1 + rs)
    g['mod'] = np.select(
        [(c > g.e21) & (g.e21 > g.e34) & (g.e34 > g.e89) & (g.adx > 25) & (pdi > mdi),
         (c < g.e21) & (g.e21 < g.e34) & (g.e34 < g.e89) & (g.adx > 25) & (mdi > pdi)], [1, -1], 0)
    return g


def hazirla(yol):
    df = pd.read_csv(yol)
    df['t'] = pd.to_datetime(df.t)
    df['gun'] = df.t.dt.date
    iso = df.t.dt.isocalendar()
    df['hafta'] = iso.year * 100 + iso.week
    g = gunluk_gostergeler(df)
    dun = g.shift(1)  # dünün kapanmış değerleri
    dun.columns = ['d_' + k for k in dun.columns]
    df = df.join(dun, on='gun')
    # geçen haftanın orta noktası ve kapanışı
    w = df.groupby('hafta').agg(wh=('h', 'max'), wl=('l', 'min'), wc=('c', 'last')).shift(1)
    df = df.join(w, on='hafta')
    df['wmid'] = (df.wh + df.wl) / 2
    return df.dropna(subset=['d_e89', 'd_atr', 'wmid']).reset_index(drop=True)


def simule(df, merkez='e21', k1=1.0, k2=2.0, dolum='dokunus', modfiltre=False, sigorta=None):
    o, h, l, c = (df[x].to_numpy() for x in 'ohlc')
    hafta = df.hafta.to_numpy()
    n = len(df)
    w = np.empty(n); wcur = 1.0
    islem = 0
    lv = None; kul = [False] * 4; son_satis = np.nan; atr = np.nan; mod = 0
    for i in range(n):
        if i == 0 or hafta[i] != hafta[i - 1]:
            r = df.iloc[i]
            atr = r.d_atr; mod = r.d_mod
            m = {'e21': r.d_e21, 'wmid': r.wmid, 'wc': r.wc}[merkez]
            lv = [m - k1 * atr, m - k2 * atr, m + k1 * atr, m + k2 * atr]  # AL1 AL2 SAT1 SAT2
            kul = [False] * 4
        eski = wcur
        alim_ok = not (modfiltre and mod == -1)
        satis_ok = not (modfiltre and mod == 1)
        # satışlar
        for j in (2, 3):
            L = lv[j]
            if kul[j] or not satis_ok or wcur <= 0:
                continue
            tet = h[i] >= L if dolum == 'dokunus' else (h[i] > L and c[i] < L)
            if tet:
                kul[j] = True; wcur -= 0.5; son_satis = L
        # alışlar
        for j in (0, 1):
            L = lv[j]
            if kul[j] or not alim_ok or wcur >= 1:
                continue
            tet = l[i] <= L if dolum == 'dokunus' else (l[i] < L and c[i] > L)
            if tet:
                kul[j] = True; wcur += 0.5
        # sigorta: satılan seviyenin sigorta·ATR üstünde kapanış → tamamen geri al
        if sigorta is not None and wcur < 1 and not np.isnan(son_satis) and c[i] > son_satis + sigorta * atr:
            wcur = 1.0
        wcur = min(1.0, max(0.0, wcur))
        if wcur != eski:
            islem += 1
        w[i] = wcur
    return w, islem


def rsi2_simule(df, alt=10, ust=90):
    """Connors tarzı: dünkü günlük RSI2 > ust → porsiyon sat (w=0.5), < alt → geri al (w=1)."""
    r = df.d_rsi2.to_numpy(); w = np.empty(len(df)); wc = 1.0; islem = 0
    for i in range(len(df)):
        e = wc
        if r[i] > ust: wc = 0.5
        elif r[i] < alt: wc = 1.0
        islem += wc != e; w[i] = wc
    return w, islem


def olc(df, w, islem, bas, son):
    c = df.c.to_numpy()
    r = np.diff(np.log(c))[bas:son - 1]
    ww = w[bas:son - 1]
    dw = np.abs(np.diff(np.concatenate([[ww[0]], ww])))
    sis = (ww * r).sum() - (dw * MALIYET).sum()
    bh = r.sum()
    alfa = sis - ww.mean() * bh
    return dict(alfa=100 * alfa, sis=100 * sis, bh=100 * bh, maruz=ww.mean(), islem=int((dw > 0).sum()))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--klasor', default='teknik/is/test')
    a = ap.parse_args()
    veriler = {os.path.basename(p).split('_')[0]: hazirla(p) for p in sorted(glob.glob(f'{a.klasor}/*_1h.csv'))}
    varyant = []
    for merkez, k1, dolum, mf, sg in itertools.product(['e21', 'wmid', 'wc'], [0.5, 0.75, 1.0, 1.5],
                                                       ['dokunus', 'teyit'], [False, True], [None, 1.0]):
        varyant.append((f'{merkez} k{k1} {dolum}{" mod" if mf else ""}{" sig" if sg else ""}',
                        lambda d, m=merkez, k=k1, f=dolum, x=mf, s=sg: simule(d, m, k, 2 * k, f, x, s)))
    for lo, hi in [(10, 90), (5, 95), (20, 80)]:
        varyant.append((f'rsi2 {lo}/{hi}', lambda d, lo=lo, hi=hi: rsi2_simule(d, lo, hi)))
    satirlar = []
    for ad, f in varyant:
        for hs, d in veriler.items():
            w, isl = f(d)
            n = len(d); b = int(n * 0.6)
            for donem, (s0, s1) in {'egitim': (0, b), 'test': (b, n)}.items():
                m = olc(d, w, isl, s0, s1); m.update(varyant=ad, hisse=hs, donem=donem); satirlar.append(m)
    t = pd.DataFrame(satirlar)
    t.to_csv(f'{a.klasor}/sonuc.csv', index=False)
    ozet = t.pivot_table(index='varyant', columns='donem', values='alfa', aggfunc=['mean', lambda x: (x > 0).mean()])
    ozet.columns = ['alfa_egitim', 'alfa_test', 'pozitif_egitim', 'pozitif_test']
    print(ozet.sort_values('alfa_egitim', ascending=False).round(2).to_string())


if __name__ == '__main__':
    main()
