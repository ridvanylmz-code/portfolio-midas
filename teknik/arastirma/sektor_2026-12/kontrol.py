"""Sınamanın bağımsız kontrolü: (1) ayrı yazılmış günlük nakit/pay simülasyonu, (2) bilerek geleceğe bakan sürüm, (3) keşif: sıra gruplarının sonraki 13 haftası."""
import sys, json
import numpy as np, pandas as pd
import sina as S


def simule(P, b, D, Y):
    """Gerçek pay sayılarıyla günlük; yuva açılırken özsermayenin 1/3'ü (nakit yettiği kadar), arada yeniden dengeleme yok."""
    gun = P.loc[D['t'][0]:].index; nk, pay, sec, K = 1.0, [0.] * 3, [-1] * 3, []
    plan = dict(zip(D['t'], Y)); X = P[D['ad']].ffill()
    for t in gun:
        f = X.loc[t].to_numpy()
        if t in plan:
            for k in range(3):
                if sec[k] >= 0 and plan[t][k] != sec[k]: nk += pay[k] * f[sec[k]] * (1 - S.MASRAF); pay[k], sec[k] = 0., -1
            oz = nk + sum(pay[k] * f[sec[k]] for k in range(3) if sec[k] >= 0)
            for k in range(3):
                if sec[k] < 0 <= plan[t][k]:
                    a = min(oz / 3, nk); nk -= a; sec[k] = plan[t][k]; pay[k] = a * (1 - S.MASRAF) / f[sec[k]]
        K.append(nk + sum(pay[k] * f[sec[k]] for k in range(3) if sec[k] >= 0))
    K = pd.Series(K, gun); g = K.pct_change().dropna(); bg = b.loc[gun].pct_change().dropna()
    z = lambda x: round(float(x.mean() / x.std() * 252 ** .5), 2)
    return dict(yillik=round((K.iloc[-1] ** (252 / len(K)) - 1) * 100, 1), dusus=round(float((K / K.cummax() - 1).min()) * 100, 1), sharpe=z(g), endeks_sharpe=z(bg))


for pz in ('abd', 'bist'):
    P, b = S.oku(sys.argv[1], pz); D = S.hazirla(P, b); Y = S.kural(D)
    print(pz, 'günlük simülasyon', simule(P, b, D, Y))
    F = dict(D); F['G'] = np.vstack([D['W'][:, :]]); print('  gelecek haftayı bilen (yüksek çıkmalı)', S.ozet(S.getiri(D, S.kural(F, (3, 0), (6, 0)))))
    # keşif: sonraki 13 haftanın sektör ortalamasına göre fazlası, çakışmayan pencereler
    n = len(D['B']); H = 13; R = {}
    for i in range(0, n - H, H):
        ok = np.isfinite(D['G'][i]) & np.isfinite(D['T'][i]) & np.isfinite(D['W'][i:i + H]).all(axis=0); g, t = D['G'][i][ok], D['T'][i][ok]
        f = np.prod(1 + D['W'][i:i + H][:, ok], axis=0) - 1; f = f - f.mean(); o = np.argsort(-g)
        for ad, m in (('ilk 3', o[:3]), ('son 3', o[-3:]), ('trend ≥5', np.where(t >= 5)[0]), ('trend <3', np.where(t < 3)[0])):
            if len(m): R.setdefault(ad, []).append((i, f[m].mean() * 100))
    for ad, v in R.items():
        x = np.array([a for _, a in v]); h = np.array([i < n // 2 for i, _ in v])
        print(f"  {ad:9} 13 hafta fazlası %{x.mean():+.2f} (t {x.mean() / x.std(ddof=1) * len(x) ** .5:+.1f}, {len(x)} dönem) · yarılar %{x[h].mean():+.2f} / %{x[~h].mean():+.2f}")
