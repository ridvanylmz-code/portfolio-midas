"""v2.7 stop merdiveni: hisse başına 4 periyot çıkış çizgisi (15dk → 1 porsiyon, 1s → 2, 4s → 3, 1H → hepsi).
python3 teknik/kod/v27_merdiven.py  → (1) son bir yılda merdiven vs al-tut, (2) bugünkü stop seviyeleri.
Seçimler v27_stop_test.py sonucundan (teknik/is/test/v27_stop_secim.csv); geçmeyen hissede periyot varsayılanı."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
import warnings; warnings.filterwarnings('ignore')
from v27_stop_test import HISSE, BIST, ABD_BORSA, veri, yontemler, csv, jsn, agg, haftalik

VARSAYILAN = {'15dk': 'EMA200', '1s': 'EMA89', '4s': 'Dip kırılımı n10', '1H': 'EMA10'}
SECIM = {   # yalnız şans testini (p ≤ 0,10) ve iki dönemi geçenler; diğerleri varsayılan
    'RKLB': {'15dk': 'Dip kırılımı n20', '4s': 'EMA89'},
    'CRWV': {'4s': 'Chandelier 22·2'},
    'SGML': {'15dk': 'EMA200', '1s': 'Dip kırılımı n10', '4s': 'Chandelier 22·2'},
    'WYFI': {'1s': 'EMA50'},
    'UAMY': {'15dk': 'EMA200', '1s': 'EMA89', '4s': 'Chandelier 22·5', '1H': 'EMA40'},
    'BIENY': {'4s': 'Dip kırılımı n10'},
    'SASA': {'4s': 'Dip kırılımı n10', '1H': 'Kijun 26'},
    'SMRTG': {'4s': 'Dip kırılımı n10', '1H': 'EMA10'},
    'MIATK': {'4s': 'EMA50', '1H': 'EMA10'},
    'THYAO': {'4s': 'EMA89'},
}
KALAN = {'15dk': 3, '1s': 2, '4s': 1, '1H': 0}   # o periyodun stopu kapanışla kırılınca elde kalan porsiyon (4 üzerinden)


def kapanis_zamani(d):
    t = d.t.shift(-1); son = d.t.iat[-1] + (d.t.iat[-1] - d.t.iat[-2]); return t.fillna(son).astype('datetime64[ns]')


def secim(h, tf): return SECIM.get(h, {}).get(tf, VARSAYILAN[tf])


def merdiven(h, V):
    """15dk zaman çizgisinde: her periyodun en son KAPANMIŞ barına göre 'çizgi altında mı'."""
    b = V['15dk'].copy(); b['kz'] = kapanis_zamani(b); out = b[['kz', 'c']].copy()
    for tf, d in V.items():
        d = d.dropna().reset_index(drop=True); M, _ = yontemler(d, tf); L = M[secim(h, tf)]
        s = pd.DataFrame({'kz': kapanis_zamani(d), tf: (d.c < L).astype(float).where(L.notna())})
        out = pd.merge_asof(out.sort_values('kz'), s.sort_values('kz'), on='kz')
    return out


def simule(h, kalan=KALAN):
    V = veri(h); m = merdiven(h, V).dropna()
    son_1s = V['1s'].t.iat[-1]; m = m[m.kz <= son_1s + pd.Timedelta('1h')]
    kal = np.full(len(m), 4.0)
    for tf, k in kalan.items(): kal = np.where(m[tf] == 1, np.minimum(kal, k), kal)
    r = m.c.pct_change().fillna(0).to_numpy(); poz = np.r_[4, kal[:-1]] / 4
    def ozet(x):
        e = np.cumprod(1 + x); return e[-1] - 1, (e / np.maximum.accumulate(e) - 1).min()
    (mg, md), (bg, bd) = ozet(r * poz), ozet(r)
    return dict(h=h, bas=m.kz.iat[0].date(), son=m.kz.iat[-1].date(), merdiven=mg, al_tut=bg, dd_m=md, dd_at=bd,
                piyasada=poz.mean(), degisim=int((np.diff(kal) != 0).sum()))


def guncel(h):
    """Bugünkü seviyeler: 15dk ham; 1s ve 4s 15dk'dan toplanır (1 yıllık, güncel); 1H uzun veriden."""
    d15 = csv(f'teknik/is/test15/{h}_15m.csv')
    gun = d15.t.dt.date; i = d15.groupby(gun).cumcount()
    V = {'15dk': d15, '1s': agg(d15, [gun, i // 4]), '4s': agg(d15, [gun, i // 16])}
    if h in BIST: V['1H'] = haftalik(jsn(f'teknik/is/ham/ohlcv_BIST_{h}_4h.json'))
    else:
        g = f'teknik/is/ham/ohlcv_{ABD_BORSA[h]}_{h}_1D.json'
        V['1H'] = haftalik(jsn(g) if os.path.exists(g) else pd.concat([csv(f'teknik/is/test/{h}_1h.csv'), jsn(f'teknik/is/ham/ohlcv_{ABD_BORSA[h]}_{h}_1h.json')]).drop_duplicates('t').sort_values('t'))
    sat = []
    for tf, d in V.items():
        M, A = yontemler(d, tf); ad = secim(h, tf); L = M[ad]
        sat.append(dict(h=h, tf=tf, yontem=ad, seviye=L.iat[-1], fiyat=d.c.iat[-1], alti=d.c.iat[-1] < L.iat[-1],
                        uzak_atr=(d.c.iat[-1] - L.iat[-1]) / A.iat[-1], bar=d.t.iat[-1]))
    return sat


if __name__ == '__main__':
    pd.set_option('display.width', 250)
    S = pd.DataFrame([simule(h) for h in HISSE]); print(S.round(3).to_string(index=False))
    print('ortalama: merdiven %+.1f%% (düşüş %.1f%%) · al-tut %+.1f%% (düşüş %.1f%%)' % (S.merdiven.mean() * 100, S.dd_m.mean() * 100, S.al_tut.mean() * 100, S.dd_at.mean() * 100))
    for ad, K in (('yalnız 4s+1H', {'4s': 1, '1H': 0}), ('1s+4s+1H', {'1s': 2, '4s': 1, '1H': 0}), ('yalnız 1H', {'1H': 0})):
        T = pd.DataFrame([simule(h, K) for h in HISSE])
        print('%-14s getiri %+.1f%% · düşüş %.1f%% · piyasada %%%.0f · değişim/yıl %.0f' % (ad, T.merdiven.mean() * 100, T.dd_m.mean() * 100, T.piyasada.mean() * 100, T.degisim.mean()))
    G = pd.DataFrame([x for h in HISSE for x in guncel(h)]); G.to_csv('teknik/is/test/v27_guncel.csv', index=False)
    print(G.round(3).to_string(index=False))
