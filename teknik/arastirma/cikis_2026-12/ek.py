"""Bilgi ölçümleri ve sağlamlık. python3 ek.py <veri> abd|bist"""
from sina import *
D = yukle(*sys.argv[1:3]); p = sys.argv[2]; pd.set_option('display.width', 260); Z = pd.Timestamp('2100'); ILG = ['M', 'K1', 'K2', 'A2', 'A7', 'A8', 'A5', 'A6']
kis = lambda r, ad='': {'ad': ad, **{k: r[k] for k in ('kural', 'pay', 'yil', 'sharpe', 'dusus', 'at_yil', 'at_sh', 'at_dus', 'sabit_yil', 'yuzde', 'oran')}}
z = Panel(D, p, '4h', KES, Z); X = []
for k in ILG[:4] + ['A8', 'A6']:
    X.append(kis(z.kiyas(k, 1000, .003), 'masraf 0,30')); e = z.E[k]; z.E[k] = np.vstack([e[:1], e[:-1]]); X.append(kis(z.kiyas(k, 1000), '1 bar geç')); z.E[k] = e
f = Panel(D, p, '4h', KES, Z, faiz=.25 if p == 'bist' else .04)
X += [kis(f.kiyas(k, 1000), 'faiz (nakit üstü getiri)') for k in ILG[:4] + ['A8', 'A6']]; tablo(X)
X = []
for y in range(2022, 2027):
    g = Panel(D, p, '4h', pd.Timestamp(f'{y}-01-01'), pd.Timestamp(f'{y+1}-01-01'))
    for k in ('M', 'A2', 'A6', 'A8'): X.append(kis(g.kiyas(k, 500), y))
print('yıl yıl'); tablo(X)
# 1 saatlik kademe: iki yarı
q = Panel(D, p, '1h', KES, Z); orta = q.U[len(q.U) // 2].normalize(); X = []
for ad, a, b in (('hepsi', KES, Z), ('1. yarı', KES, orta), ('2. yarı', orta, Z)):
    g = q if ad == 'hepsi' else Panel(D, p, '1h', a, b)
    for k in ('M1', 'M', 'S1', 'K1', 'K2', 'A2', 'A7', 'A8', 'A6'): X.append(dict(kis(g.kiyas(k, 1000 if ad == 'hepsi' else 500), ad), devir=round(np.abs(np.diff(g.E[k], axis=0)).sum() / g.E[k].size * len(g.U) / len(np.unique(g.gun)) * 252, 1)))
print('1 saatlik dönem', q.U[0], q.U[-1], 'orta', orta, len(q.S)); tablo(X)
# 5 hisselik portföyler
tam = [j for j in range(len(z.S)) if z.son[j] - z.bas[j] > .9 * len(z.U)]; rng = np.random.default_rng(3); X = []
B = [rng.choice(tam, 5, replace=False) for _ in range(1000)]; yil = {}
for k in ['al-tut', 'M', 'A2', 'A7', 'A8', 'A6', 'A5']:
    E = np.ones_like(z.R) if k == 'al-tut' else z.E[k]; N = E * z.R - (np.abs(np.diff(E, axis=0, prepend=E[:1])) * MAS); y, s, d = olc(np.stack([N[:, b].mean(1) for b in B]), z.gun); yil[k] = (y, s, d); pay = E[:, tam].mean()
    y0, s0, d0 = yil['al-tut']; X.append(dict(kural=k, pay=pay, yil_med=np.median(y), kotu10=np.quantile(y, .1), iyi90=np.quantile(y, .9), sharpe=np.median(s), dusus_med=np.median(d), dusus_kotu10=np.quantile(d, .1), altuttan_iyi_getiri=100 * (y > y0).mean(), altuttan_iyi_sh=100 * (s > s0).mean()))
print('5 hisselik 1000 portföy', len(tam)); tablo(X)
# sinyal sonrası getiri: haftalık EMA10 kırılımı, evren ortalamasına göre
nb = len(z.U) / len(np.unique(z.gun)); L = np.log1p(z.R); C = np.vstack([np.zeros(L.shape[1]), np.cumsum(L, 0)]); w = np.zeros_like(z.R, bool)
for j in range(w.shape[1]): w[z.bas[j]:z.son[j], j] = 1
for k in ('K1', 'K2', 'A2'):
    for hf in (4, 8):
        H = int(hf * 5 * nb); F = np.full_like(L, np.nan); F[:len(L) - H + 1] = C[H:] - C[:-H]; F[~w] = np.nan; F = np.expm1(F); ev = np.nanmean(F, 1); s = np.vstack([np.zeros((1, w.shape[1]), bool), (np.diff(z.E[k], axis=0) < 0) & w[1:] & w[:-1]])
        d = pd.DataFrame(dict(t=np.repeat(z.U.to_period('M').astype(str), w.shape[1]).to_numpy(), f=(F - ev[:, None]).ravel(), h=F.ravel()))[s.ravel()].dropna(); a = d.groupby('t').f.mean(); print(f'{k} kırılım sonrası {hf} hafta: n {len(d)} ham %{100*d.h.mean():.1f} evrene göre %{100*d.f.mean():+.2f} (aylık t {a.mean()/a.std()*len(a)**.5:+.1f})')
# Rıdvan'ın hisseleri: SECIM / VARSAYILAN; seçim verisi 2024-01…2025-12 dışı = 2024 öncesi
ON = [s for s in {s for s, _ in D} if s.split(':')[1] in M.SECIM]; X = []
for ad, a, b in (('2024 öncesi (seçimde yok)', pd.Timestamp('2016'), pd.Timestamp('2024-01-01')), ('2024+ (seçim dönemi dahil)', pd.Timestamp('2024-01-01'), Z)):
    for sec in (0, 1):
        try: g = Panel(D, p, '4h', a, b, secimli=sec, semboller=sorted(ON))
        except ValueError: continue
        X.append(dict(kis(g.kiyas('M', 1000), ad), cizgi='SECIM' if sec else 'VARSAYILAN', hisse=len(g.S)))
print('kendi hisseleri'); tablo(X)
