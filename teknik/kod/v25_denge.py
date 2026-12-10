"""v2.5 taslağı: moda göre hedef porsiyon + dengeleme bandı (MCP'siz, günlük kapanış).

python3 teknik/kod/v25_denge.py [--klasor teknik/is/test]

Her gün kapanışta, DÜNKÜ moda (Trend/Bant/Savunma) göre hedef hisse oranı T alınır.
Hisse oranı w, |w − T| > bant olunca T'ye dengelenir (bant 0 = her mod değişiminde doğrudan geçiş).
'trend_satma': Trend modunda w hedefin üstüne çıksa da satılmaz (kâr koşsun).
Sermaye simülasyonu (hisse + nakit, nakit getirisi 0), işlem tutarının %0,3'ü maliyet.
Ölçütler: toplam getiri, en büyük düşüş (MDD), günlük Sharpe (yıllık), ortalama oran, işlem/yıl.
Kıyas: al-tut (w=1) ve sabit %50 + %10 bant dengeleme. Seçim eğitimde (ilk %60), ölçüm testte.
"""
import argparse, glob, itertools, os
import numpy as np
import pandas as pd
import v25_yontemler as v

MALIYET = 0.003


def olc(esk, w):
    r = np.diff(np.log(esk))
    tepe = np.maximum.accumulate(esk)
    return dict(getiri=100 * (esk[-1] / esk[0] - 1), mdd=100 * (esk / tepe - 1).min(),
                sharpe=r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else 0, w_ort=w.mean())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--klasor', default='teknik/is/test'); a = ap.parse_args()
    hedefler = {'1/.5/0': (1, .5, 0), '1/.5/.25': (1, .5, .25), '1/.75/.25': (1, .75, .25),
                '.75/.5/.25': (.75, .5, .25), '1/.5/.5': (1, .5, .5), '1/1/.5': (1, 1, .5), '1/1/0': (1, 1, 0)}
    varyant = {'AL-TUT': ((1, 1, 1), 1.0, False), 'Sabit %50 bant10': ((.5, .5, .5), .10, False)}
    for (hn, h), b, ts in itertools.product(hedefler.items(), (0.0, 0.05, 0.10, 0.20), (False, True)):
        varyant[f'{hn} bant{int(b*100)}{" trend-satma" if ts else ""}'] = (h, b, ts)
    satir = []
    for p in sorted(glob.glob(f'{a.klasor}/*_1h.csv')):
        hs = os.path.basename(p).split('_')[0]
        g = v.gostergeler(v.gunluk(p)).iloc[60:]
        c = g.c.to_numpy(); m = g['mod'].to_numpy()
        # mod: 1 Trend, 0 Bant, -1 Savunma → hedef dizisi indeksi: Trend 0, Bant 1, Savunma 2
        mi = np.where(m == 1, 0, np.where(m == 0, 1, 2)).astype(float); mi[np.isnan(m)] = np.nan
        n = len(c); b = int(n * .6)
        for ad, (h, bant, ts) in varyant.items():
            for don, sl in (('egitim', slice(0, b)), ('test', slice(b, n))):
                cc, mm = c[sl], mi[sl]
                esk, w, isl = sim2(cc, mm, h, bant, ts)
                s = olc(esk, w); s.update(hisse=hs, varyant=ad, donem=don, islem_yil=isl / len(cc) * 252)
                satir.append(s)
    t = pd.DataFrame(satir); t.to_csv(f'{a.klasor}/denge_sonuc.csv', index=False)
    rapor(t)


def sim2(c, mi, h, bant, ts):
    """mi: 0 Trend, 1 Bant, 2 Savunma (dünkü mod)."""
    n = len(c); hisse = 1.0 / c[0]; nakit = 0.0; esk = np.empty(n); wl = np.empty(n); isl = 0
    for i in range(n):
        eq = hisse * c[i] + nakit; w = hisse * c[i] / eq
        if i > 0 and not np.isnan(mi[i]):
            k = int(mi[i]); T = h[k]; fark = w - T
            if abs(fark) > bant + 1e-12 and not (ts and k == 0 and fark > 0):
                yeni = T * eq / c[i]; tutar = abs(yeni - hisse) * c[i]
                hisse = yeni; nakit = eq - hisse * c[i] - tutar * MALIYET; isl += 1
                eq = hisse * c[i] + nakit; w = hisse * c[i] / eq
        esk[i] = eq; wl[i] = w
    return esk, wl, isl


def rapor(t):
    bh = t[t.varyant == 'AL-TUT'].set_index(['hisse', 'donem'])
    t = t.join(bh[['getiri', 'mdd', 'sharpe']], on=['hisse', 'donem'], rsuffix='_bh')
    t['dSharpe'] = t.sharpe - t.sharpe_bh
    t['dMDD'] = t.mdd - t.mdd_bh  # artı = daha az düşüş
    o = t.groupby(['varyant', 'donem']).agg(getiri=('getiri', 'mean'), mdd=('mdd', 'mean'), sharpe=('sharpe', 'mean'),
                                            dSharpe=('dSharpe', 'mean'), sharpe_iyi=('dSharpe', lambda x: int((x > 0).sum())),
                                            dMDD=('dMDD', 'mean'), w_ort=('w_ort', 'mean'), islem_yil=('islem_yil', 'mean')).unstack()
    o.columns = [f'{a}_{b[:2]}' for a, b in o.columns]
    kol = ['dSharpe_eg', 'sharpe_iyi_eg', 'dSharpe_te', 'sharpe_iyi_te', 'getiri_te', 'mdd_te', 'dMDD_te', 'w_ort_te', 'islem_yil_te']
    pd.set_option('display.width', 250)
    print('Sıralama: eğitimde al-tut\'a göre Sharpe farkı (ilk 15 + kıyaslar)')
    s = o.sort_values('dSharpe_eg', ascending=False)
    print(pd.concat([s.head(15), o.loc[['AL-TUT', 'Sabit %50 bant10']]])[kol].round(2).to_string())
    en = s.index[0]
    print(f'\nEğitimde en iyi: {en}')
    print(t[(t.varyant == en)].pivot(index='hisse', columns='donem', values='dSharpe').round(2).T.to_string())
    gr = o[['dSharpe_eg', 'dSharpe_te']]
    print(f'\nEğitim→test sıra korelasyonu (dSharpe): {gr.dSharpe_eg.rank().corr(gr.dSharpe_te.rank()):.2f}')


if __name__ == '__main__':
    main()
