"""TD Sequential (TRP) ve benzer dönüş göstergeleri testi — 10 hisse, 1s/4s/1G, yalnız alış yönü.

python3 teknik/kod/v25_tdseq.py
Kurallar (Kıvanç Özbilgiç kartı): Kurulum 9 = 9 ardışık kapanış < 4 bar önceki kapanış (fiyat dönüşüyle başlar);
mükemmel = 8. veya 9. barın dibi ≤ 6. ve 7. barın dibi. Sayım 13 = kurulumdan sonra (ardışık olmayan) 13 bar
kapanış ≤ 2 bar önceki dip; nitelik: 13. bar dibi ≤ 8. sayım barının kapanışı; iptal: ters 9 ya da TDST (kurulumun
en yüksek tepesi) üstünde kapanış. Giriş sinyal barından SONRAKİ barın açılışında. Çıkışlar: sabit H bar, ya da
TD tarzı (ters kurulum 9 / kurulum dibi altında kapanış = stop, en çok 40 bar).
Satış sinyalleri (sat 9 / sat 13) ayrıca "elde olanı sat" diye ölçülür: sonraki H bar getirisi (eksi = işe yarıyor).
Şans: aynı sayıda/sürede rastgele işlem 300 tekrar. Eğitim ilk %60 zaman, test son %40. Maliyet tek yön %0,10.
"""
import glob, os
import numpy as np, pandas as pd
RNG = np.random.default_rng(5); M = 0.001

def yukle(p, tf):
    d = pd.read_csv(p); d['t'] = pd.to_datetime(d.t); d['gun'] = d.t.dt.normalize()
    if tf == '1s': return d[['t', 'o', 'h', 'l', 'c']].reset_index(drop=True)
    if tf == '4s': key = [d.gun, d.groupby('gun').cumcount() // 4]
    else: key = [d.gun]
    g = d.groupby(key, sort=True).agg(t=('t', 'first'), o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
    return g.sort_values('t').reset_index(drop=True)

def td(d):
    """Alış/satış kurulum ve sayım sinyalleri (bar kapanışında bilinir)."""
    o, h, l, c = (d[x].to_numpy() for x in 'ohlc'); n = len(c)
    b9 = np.zeros(n, bool); b9p = np.zeros(n, bool); s9 = np.zeros(n, bool); s9p = np.zeros(n, bool)
    b13 = np.zeros(n, bool); s13 = np.zeros(n, bool); tdst_r = np.full(n, np.nan); tdst_s = np.full(n, np.nan)
    bk = sk = 0; setup_low = np.full(n, np.nan)
    bcd = scd = -1; b8c = s8c = np.nan; bTD = sTD = np.nan; R = S = np.nan; slo = np.nan
    for i in range(5, n):
        # kurulum sayaçları (fiyat dönüşüyle başlar)
        if c[i] < c[i - 4]: bk = bk + 1 if (bk > 0 or c[i - 1] >= c[i - 5]) else 0
        else: bk = 0
        if c[i] > c[i - 4]: sk = sk + 1 if (sk > 0 or c[i - 1] <= c[i - 5]) else 0
        else: sk = 0
        if bk == 9:
            b9[i] = True; b9p[i] = min(l[i], l[i - 1]) <= min(l[i - 2], l[i - 3])
            R = h[i - 8:i + 1].max(); slo = l[i - 8:i + 1].min()          # TDST direnç = alış kurulumunun en yükseği
            bcd = 0; b8c = np.nan; scd = -1                                # alış sayımı başlar, satış sayımı iptal
        if sk == 9:
            s9[i] = True; s9p[i] = max(h[i], h[i - 1]) >= max(h[i - 2], h[i - 3])
            S = l[i - 8:i + 1].min(); scd = 0; s8c = np.nan; bcd = -1
        tdst_r[i] = R; tdst_s[i] = S; setup_low[i] = slo
        # sayımlar (kurulum tamamlandığı bar dahil sayılabilir)
        if bcd >= 0:
            if not np.isnan(R) and c[i] > R: bcd = -1                     # TDST üstü kapanış → iptal
            elif c[i] <= l[i - 2]:
                bcd += 1
                if bcd == 8: b8c = c[i]
                if bcd >= 13:
                    if l[i] <= b8c: b13[i] = True; bcd = -1               # nitelikli 13
                    # nitelik yoksa sayım 13'te bekler, sonraki uygun barda tekrar denenir
        if scd >= 0:
            if not np.isnan(S) and c[i] < S: scd = -1
            elif c[i] >= h[i - 2]:
                scd += 1
                if scd == 8: s8c = c[i]
                if scd >= 13:
                    if h[i] >= s8c: s13[i] = True; scd = -1
        if bk >= 9: bk = 0 if bk > 9 else bk                              # 9'dan sonra sayaç yeniden
        if sk >= 9: sk = 0 if sk > 9 else sk
    d = d.assign(b9=b9, b9p=b9p, s9=s9, s9p=s9p, b13=b13, s13=s13, R=tdst_r, S=tdst_s, slo=setup_low)
    # 9-13-9: nitelikli 13'ten sonra 20 bar içinde yeni alış 9
    son13 = pd.Series(np.where(b13, np.arange(n), np.nan)).ffill().to_numpy()
    d['b9139'] = b9 & ~np.isnan(son13) & (np.arange(n) - son13 <= 20) & (np.arange(n) - son13 > 0)
    # TDST kırılımı (trend devamı): kapanış TDST direncini yukarı keser
    Rs = pd.Series(tdst_r); d['tdst_up'] = (d.c > Rs) & (d.c.shift() <= Rs.shift())
    # benzerleri
    dn = (d.c < d.c.shift()).astype(int); grp = (dn == 0).cumsum(); seri = dn.groupby(grp).cumsum()
    d['seri5'] = seri == 5
    dd = d.c.diff(); rs = dd.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-dd.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    r14 = 100 - 100 / (1 + rs); d['rsi30'] = (r14 > 30) & (r14.shift() <= 30)
    hac = (d.o + d.h + d.l + d.c) / 4; hao = hac.copy()
    for i in range(1, n): hao.iat[i] = (hao.iat[i - 1] + hac.iat[i - 1]) / 2
    ye = hac > hao; d['ha_y'] = ye & ~ye.shift(fill_value=True)
    d['ha_k'] = ~ye & ye.shift(fill_value=False)
    return d

def islemler(d, sinyal, cikis, H=None):
    o, l, c = d.o.to_numpy(), d.l.to_numpy(), d.c.to_numpy(); n = len(c); sg = d[sinyal].to_numpy()
    T = []; i = 0
    while i < n - 2:
        if not sg[i]: i += 1; continue
        g = i + 1
        if cikis == 'H':
            x = min(g + H, n - 1)
        else:   # TD: ters 9 kapanışında / kurulum dibi altı kapanış / HA kırmızı → sonraki açılış
            stop = d.slo.iat[i] if sinyal.startswith('b') else l[max(0, i - 8):i + 1].min()
            ters = d['ha_k' if sinyal == 'ha_y' else 's9'].to_numpy()
            x = None
            for k in range(g, min(g + 40, n - 1)):
                if ters[k] or c[k] < stop: x = k + 1; break
            if x is None: x = min(g + 40, n - 1)
        T.append((g, x)); i = x
    return T

def olc(T, o):
    return np.array([o[x] / o[g] - 1 - 2 * M for g, x in T])

def sans(T, o, tekrar=300):
    n = len(o); sure = np.array([x - g for g, x in T]); m = []
    for _ in range(tekrar):
        g = RNG.integers(0, n - sure - 1); m.append(np.mean(o[g + sure] / o[g] - 1 - 2 * M))
    return np.array(m)

SIS = [('TD alış 9', 'b9'), ('TD mükemmel alış 9', 'b9p'), ('TD alış 13 (nitelikli)', 'b13'), ('TD 9-13-9', 'b9139'),
       ('TDST kırılımı (devam)', 'tdst_up'), ('5 ardışık düşüş', 'seri5'), ('RSI14 30 yukarı', 'rsi30'), ('Heikin-Ashi yeşile dönüş', 'ha_y')]

def main():
    sat_rows = []; rows = []
    for tf in ('1s', '4s', '1G'):
        for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
            h = os.path.basename(p).split('_')[0]; d = td(yukle(p, tf)); o = d.o.to_numpy(); n = len(d)
            yil = (d.t.iat[-1] - d.t.iat[0]).days / 365; m = int(n * .6)
            for ad, sg in SIS:
                for cik, H in (('H', 5), ('H', 13), ('TD', None)):
                    T = islemler(d, sg, cik, H)
                    for dn, TT in (('eg', [t for t in T if t[0] < m]), ('te', [t for t in T if t[0] >= m])):
                        if len(TT) < 3: continue
                        r = olc(TT, o); s = sans(TT, o)
                        rows.append(dict(tf=tf, ad=ad, cik=cik + (str(H) if H else ''), h=h, d=dn, n=len(TT), yil=yil,
                                         ort=r.mean(), isb=(r > 0).mean(), yuz=(s < r.mean()).mean()))
            # satış sinyalleri: sonraki 5 / 13 bar getirisi, tüm barların ortalamasına göre
            for ad, sg in (('TD satış 9', 's9'), ('TD mükemmel satış 9', 's9p'), ('TD satış 13', 's13')):
                idx = np.where(d[sg].to_numpy())[0]; idx = idx[idx < n - 14]
                for H in (5, 13):
                    if len(idx) < 3: continue
                    f = o[idx + 1 + H] / o[idx + 1] - 1; base = np.nanmean(o[1 + H:] / o[1:-H] - 1)
                    sat_rows.append(dict(tf=tf, ad=ad, H=H, h=h, fark=f.mean() - base, n=len(idx)))
    R = pd.DataFrame(rows); R.to_csv('teknik/is/test/tdseq_sonuc.csv', index=False)
    print('ALIŞ SİSTEMLERİ — işlem başına net, şans yüzdeliği (0,5 = rastgele); "şanstan iyi" = yüzdelik > 0,5 olan hisse')
    for (tf, ad, cik), G in R.groupby(['tf', 'ad', 'cik'], sort=False):
        e, t = G[G.d == 'eg'], G[G.d == 'te']
        if len(e) == 0 or len(t) == 0: continue
        isl = (G.groupby('h').n.sum() / G.groupby('h').yil.first()).mean()
        print(f"{tf:3s} {ad:26s} {cik:4s} işlem/yıl/hisse {isl:5.1f} | net eğt {e.ort.mean()*100:+.2f}% test {t.ort.mean()*100:+.2f}% | "
              f"isabet {G.isb.mean():.2f} | şans yüzd. {e.yuz.mean():.2f}/{t.yuz.mean():.2f} | şanstan iyi {int((e.yuz>.5).sum())}/{len(e)} · {int((t.yuz>.5).sum())}/{len(t)}")
    S = pd.DataFrame(sat_rows)
    print('\nSATIŞ SİNYALLERİ — sonraki H bar getirisi, ortalama bara göre fark (eksi = sat sinyali işe yarıyor)')
    for (tf, ad, H), G in S.groupby(['tf', 'ad', 'H'], sort=False):
        print(f"{tf:3s} {ad:22s} H={H:2d}  fark {G.fark.mean()*100:+.2f}%  eksi olan hisse {int((G.fark<0).sum())}/{len(G)}  sinyal/hisse {G.n.mean():.0f}")

if __name__ == '__main__':
    main()
