"""v2.5 pivot türleri taraması — 1s barlarla, olay sırası korunarak (gün içi ileriye bakma yok).

python3 teknik/kod/v25_pivot.py [--klasor teknik/is/test]

Seviyeler önceki günün (günlük) ya da önceki haftanın (haftalık) H/L/C'sinden; dönem boyunca sabit.
Her 1s barda: değilen seviyeler barın açılışına yakınlık sırasıyla işlenir; açılış seviyenin ötesindeyse
dolum açılıştan. Her seviye dönem başına bir kez.
KIRILIM: üst aşılınca 0.5 al, alt kırılınca 0.5 sat · TERS: üstte 0.5 sat, altta 0.5 al. Başta w = 1.
Ölçüt: zamanlama alfası (%) = Σ getiri − ort(w)·Σ al-tut − maliyet·Σ|Δw| (log, 1s).
Eğitim ilk %60 bar, test son %40. Not: aynı 1s bar içinde iki seviye değerse sıra varsayımdır.
"""
import argparse, glob, os
import numpy as np
import pandas as pd


def seviyeler(H, L, C, O):
    R = H - L; P = (H + L + C) / 3; Pw = (H + L + 2 * C) / 4
    X = np.where(C < O, H + 2 * L + C, np.where(C > O, 2 * H + L + C, H + L + 2 * C))
    return {
        'Klasik R1/S1': (2 * P - L, 2 * P - H),
        'Klasik R2/S2': (P + R, P - R),
        'Camarilla H2/L2': (C + 1.1 * R / 6, C - 1.1 * R / 6),
        'Camarilla H3/L3': (C + 1.1 * R / 4, C - 1.1 * R / 4),
        'Camarilla H4/L4': (C + 1.1 * R / 2, C - 1.1 * R / 2),
        'Woodie R1/S1': (2 * Pw - L, 2 * Pw - H),
        'Fibonacci R1/S1': (P + 0.382 * R, P - 0.382 * R),
        'Fibonacci R2/S2': (P + 0.618 * R, P - 0.618 * R),
        'DeMark R1/S1': (X / 2 - L, X / 2 - H),
        'Önceki yüksek/düşük': (H, L),
    }


def hazirla(yol):
    d = pd.read_csv(yol); d['t'] = pd.to_datetime(d.t)
    d['gun'] = d.t.dt.normalize()
    iso = d.t.dt.isocalendar(); d['hafta'] = (iso.year * 100 + iso.week).astype(int)
    per = {}
    for ad, k in (('günlük', 'gun'), ('haftalık', 'hafta')):
        a = d.groupby(k).agg(O=('o', 'first'), H=('h', 'max'), L=('l', 'min'), C=('c', 'last')).shift(1)
        x = a.reindex(d[k]).reset_index(drop=True)
        per[ad] = (d[k].to_numpy(), seviyeler(x.H.to_numpy(), x.L.to_numpy(), x.C.to_numpy(), x.O.to_numpy()))
    return d, per


def sim(o, h, l, c, donem, U, L, kirilim):
    n = len(c); w = np.ones(n); ret = np.zeros(n); dw = np.zeros(n); wp = 1.0
    kU = kL = False
    for i in range(1, n):
        if donem[i] != donem[i - 1]:
            kU = kL = False
        u, lo = U[i], L[i]
        olay = []
        if not np.isnan(u) and not kU and h[i] >= u: olay.append(('U', abs(o[i] - u)))
        if not np.isnan(lo) and not kL and l[i] <= lo: olay.append(('L', abs(o[i] - lo)))
        olay.sort(key=lambda e: e[1])
        fiyat, r, d = c[i - 1], 0.0, 0.0
        for e, _ in olay:
            if e == 'U':
                kU = True; f = max(o[i], u); yeni = wp + 0.5 if kirilim else wp - 0.5
            else:
                kL = True; f = min(o[i], lo); yeni = wp - 0.5 if kirilim else wp + 0.5
            if 0 <= yeni <= 1:
                r += wp * np.log(f / fiyat); fiyat = f; d += abs(yeni - wp); wp = yeni
        r += wp * np.log(c[i] / fiyat)
        ret[i], dw[i], w[i] = r, d, wp
    return w, ret, dw


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--klasor', default='teknik/is/test'); a = ap.parse_args()
    satir = []
    for p in sorted(glob.glob(f'{a.klasor}/*_1h.csv')):
        hs = os.path.basename(p).split('_')[0]
        d, per = hazirla(p)
        o, h, l, c = (d[x].to_numpy() for x in 'ohlc')
        r = np.zeros(len(c)); r[1:] = np.log(c[1:] / c[:-1])
        n = len(c); b = int(n * 0.6); idx = np.arange(n); yil = d.t.dt.year.to_numpy()
        gun_sayisi = d.gun.nunique()
        for pad, (donem, sv) in per.items():
            for sad, (U, L) in sv.items():
                for tip in ('KIRILIM', 'TERS'):
                    w, ret, dw = sim(o, h, l, c, donem, U, L, tip == 'KIRILIM')
                    wp = np.concatenate([[1.0], w[:-1]])
                    for M in (0.0015, 0.003, 0.005):
                        maskeler = [('egitim', idx < b), ('test', idx >= b)] + [(f'y{y}', yil == y) for y in np.unique(yil)]
                        for don, m in maskeler:
                            alfa = 100 * (ret[m].sum() - wp[m].mean() * r[m].sum() - M * dw[m].sum())
                            satir.append(dict(hisse=hs, yontem=f'{pad} {sad} · {tip}', M=M, donem=don, alfa=alfa,
                                              islem_yil=dw.sum() / 0.5 / gun_sayisi * 252))
    t = pd.DataFrame(satir); t.to_csv(f'{a.klasor}/pivot_sonuc.csv', index=False)
    oz = []
    for yon, x in t.groupby('yontem'):
        s = dict(yontem=yon, islem_yil=x.islem_yil.mean())
        for M in (0.0015, 0.003, 0.005):
            for don in ('egitim', 'test'):
                v = x[(x.M == M) & (x.donem == don)].alfa
                s[f'{don[:2]}{M*100:.2f}'] = v.mean(); s[f'+{don[:2]}{M*100:.2f}'] = int((v > 0).sum())
        yy = x[(x.M == 0.003) & x.donem.str.startswith('y')].groupby('donem').alfa.mean()
        s['artı_yıl'] = f'{int((yy > 0).sum())}/{len(yy)}'
        oz.append(s)
    pd.set_option('display.width', 250)
    print(pd.DataFrame(oz).set_index('yontem').sort_values('te0.30', ascending=False).round(1).to_string())


if __name__ == '__main__':
    main()
