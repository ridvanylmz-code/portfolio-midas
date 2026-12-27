"""BIST taban/tavan kilidi: açılış ≤ önceki gün kapanışı × 0,905 ise satış, ≥ × 1,095 ise alış yapılamaz, sonraki bara kayar. python3 kilit.py <veri>"""
from sina import *
D = yukle(sys.argv[1], 'bist'); X = []
for ad, b in (('2022-2026', '2100'), ('2022-2025', '2026-01-01')):
    z = Panel(D, 'bist', '4h', KES, pd.Timestamp(b)); L = np.zeros_like(z.R)
    for j, s in enumerate(z.S):
        d = D[s, '4h']; g = d.groupby(d.t.dt.normalize()).c.last().shift(); L[:, j] = pd.Series((d.o / d.t.dt.normalize().map(g)).to_numpy(), d.t).reindex(z.U).fillna(1)
    for k in ('M', 'K1', 'K2', 'A2', 'A6'):
        E = z.E[k].copy()
        for i in range(1, len(E)): E[i] = np.where(((L[i] <= .905) & (E[i] < E[i - 1])) | ((L[i] >= 1.095) & (E[i] > E[i - 1])), E[i - 1], E[i])
        z.E[k] = E; X.append(dict(d=ad, **{a: v for a, v in z.kiyas(k, 1000).items() if a in ('kural', 'pay', 'yil', 'sharpe', 'dusus', 'at_yil', 'at_sh', 'yuzde', 'oran')}))
tablo(X)
