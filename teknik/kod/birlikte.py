"""Birlikte hareket eden hisseler: günlük getirilerin korelasyonu (bilgi satırı; emir, stop ve puana girmez)."""
import itertools
import pandas as pd

ESIK = 0.6      # bu ve üstü: iki hisse büyük ölçüde aynı hareketi yapıyor
YIL, CEYREK, EN_AZ = 252, 63, 60


def ciftler(kapanis):
    """{hisse: kapanış serisi} → [(a, b, 1 yıllık, son 3 aylık korelasyon)], yüksekten düşüğe. Ortak günü EN_AZ'dan kısa çift atlanır."""
    out = []
    for a, b in itertools.combinations(kapanis, 2):
        g = pd.concat([kapanis[a], kapanis[b]], axis=1, join='inner').dropna().pct_change().dropna().tail(YIL)
        if len(g) < EN_AZ: continue
        y, c = g.corr().iloc[0, 1], g.tail(CEYREK).corr().iloc[0, 1]
        if y == y and c == c: out.append((a, b, float(y), float(c)))
    return sorted(out, key=lambda x: -x[2])


def metin(C):
    if not C: return ''
    f = lambda x: f'{x:.2f}'.replace('.', ',')
    y = [x for x in C if max(x[2], x[3]) >= ESIK]
    if not y:
        a, b, r, q = C[0]
        return f'**Birlikte hareket:** güçlü çift yok; en yakını {a}–{b} {f(r)} (son 3 ay {f(q)}).'
    return ('**Birlikte hareket (1 yıl / son 3 ay):** ' + ' · '.join(f'{a}–{b} {f(r)} / {f(q)}' for a, b, r, q in y[:3]) +
            ' → genelde birlikte yükselip düşerler; ayrı ayrı risk sayma.')
