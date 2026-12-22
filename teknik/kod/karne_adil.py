"""Adil karne (GÖLGE, v2.8 taslağı; bağlayıcı puan.py'yi değiştirmez).

puan.py'deki iki yanlılık giderilir:
  1. Dokunma barında yalnız kapanış sayılır. puan.py o barın tepe/dibini de sayar; bunlar dokunmadan ÖNCE oluşmuş olabilir,
     uzak bölgeler bedava ✓ alır.
  2. Şans: aynı hisse, ±45 işlem günü, aynı rol, aynı genişlik ve ±0,15 ATR benzer uzaklıkta bölgeler. puan.py ±4 ATR'den
     rastgele çeker; isabet uzaklıkla değiştiği için karşılaştırma eşit değildir. Pivot (fiyat içinde) bölgeler dışarıda.
     Şans ref sonrasındaki günleri de kullanır: ölçüm içindir, işlem sinyali değildir.
Sınırı: geçmişten kurulan bölgelerde bu şans 1,5–4 puan yanlı olabilir (v28_tarama.py karıştırma sınaması); küçük farkları yorumlama.

python3 teknik/kod/karne_adil.py [--pazar abd|bist]     → gerçek − şans farkı, %95 aralık (takvim haftası blokları)
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import puan as PU

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIST = ['BIENY', 'SASA', 'SMRTG', 'MIATK', 'THYAO']
KOMSU, UZAKLIK, EN_AZ = 45, .15, 8


def vskor(h, l, c, at, r, lo, hi):
    """lo/hi dizileri için sonuç (1 ✓ · 0,5 ½ · 0 ✗ · nan dokunmadı/bekliyor) ve rol (+1 direnç, −1 destek, 0 pivot)."""
    p, a, n, K = c[r], at[r], len(c) - 1, len(lo)
    rol = np.where(lo > p, 1, np.where(hi < p, -1, 0)); v = np.full(K, np.nan)
    if r + PU.H + PU.TEPKI_BAR > n: return v, rol
    t = np.full(K, -1)
    for i in range(r + PU.H, r, -1): t[(l[i] <= hi) & (h[i] >= lo)] = i
    act = t > 0; bit = ~act; mn = np.full(K, np.inf); mx = np.full(K, -np.inf)
    for k in range(PU.TEPKI_BAR + 1):
        j = np.where(act, t + k, r)
        mn = np.minimum(mn, l[j] if k else c[j]); mx = np.maximum(mx, h[j] if k else c[j])
        dn, up = mn <= lo - PU.TEPKI_ATR * a, mx >= hi + PU.TEPKI_ATR * a
        iyi = np.where(rol == 1, dn, np.where(rol == -1, up, dn | up))
        kotu = np.where(rol == 1, c[j] > hi + PU.KIRILIM_ATR * a, np.where(rol == -1, c[j] < lo - PU.KIRILIM_ATR * a, False))
        m = ~bit & iyi; v[m] = 1; bit |= m
        m = ~bit & kotu; v[m] = 0; bit |= m
    v[~bit] = .5
    return v, rol


def sans(h, l, c, at, r, dz, w, q):
    """dz: bölge ortasının uzaklığı, w: genişlik (ATR), q: rol → komşu günlerde benzer bölgelerin ortalama isabeti."""
    s = []
    for r2 in range(max(20, r - KOMSU), min(len(c) - 1, r + KOMSU) + 1):
        if r2 == r: continue
        m = c[r2] + (dz + np.linspace(-UZAKLIK, UZAKLIK, 5)) * at[r2]
        v, qq = vskor(h, l, c, at, r2, m - w * at[r2] / 2, m + w * at[r2] / 2)
        s += list(v[(qq == q) & np.isfinite(v)])
    return float(np.mean(s)) if len(s) >= EN_AZ else np.nan


def karne(B, klasor):
    rows = []
    for hs, b in B.groupby('hisse'):
        d = PU.yukle(klasor, hs); h, l, c, at = [d[k].values for k in ('h', 'l', 'c', 'atr')]
        for z in b.itertuples():
            r = PU.ref_index(d, z.ref); v, q = vskor(h, l, c, at, r, np.array([z.alt]), np.array([z.ust]))
            if not np.isfinite(v[0]) or q[0] == 0: continue
            rows.append((hs, pd.Timestamp(z.ref), z.guc, int(q[0]), v[0],
                         sans(h, l, c, at, r, ((z.alt + z.ust) / 2 - c[r]) / at[r], (z.ust - z.alt) / at[r], q[0])))
    X = pd.DataFrame(rows, columns=['hisse', 't', 'guc', 'rol', 'v', 'sans']).dropna(); X['fark'] = X.v - X.sans
    return X


def satir(x, ad, B=2000):
    hf = x.t.dt.to_period('W').nunique()
    if len(x) < 10: return f'{ad}: örnek az (n={len(x)})'
    g = x.assign(w=x.t.dt.to_period('W').astype(str)).groupby('w').fark.agg(['sum', 'count']).values
    i = np.random.default_rng(0).integers(0, len(g), (B, len(g))); b = 100 * g[i, 0].sum(1) / g[i, 1].sum(1)
    a, u = np.quantile(b, [.025, .975]); y = 'karar için az veri' if hf < 12 or a <= 0 <= u else 'şanstan iyi' if a > 0 else 'şanstan kötü'
    return f'{ad}: isabet %{100 * x.v.mean():.0f} · şans %{100 * x.sans.mean():.0f} · fark {100 * x.fark.mean():+.0f} puan [{a:+.0f}, {u:+.0f}] → {y} (n={len(x)}, {hf} hafta)'


def rapor(B, klasor, ad):
    X = karne(B, klasor); out = ['Adil karne (gölge, karne_adil.py): ' + satir(X, ad)]
    for g in ('KRİTİK', 'ÖNEMLİ', 'İzleme'): out.append('  ' + satir(X[X.guc == g], g))
    return '\n'.join(out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--pazar', choices=['abd', 'bist']); a = ap.parse_args()
    B = pd.read_csv(os.path.join(KOK, 'veri', 'bolgeler.csv')); D = os.path.join(KOK, 'is', 'data')
    for p in [a.pazar] if a.pazar else ['abd', 'bist']: print(rapor(B[B.hisse.isin(BIST) == (p == 'bist')], D, p.upper()))
