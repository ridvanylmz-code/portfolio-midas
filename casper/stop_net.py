#!/usr/bin/env python3
"""Casper stopu (23.12.2026): yalnız net yükselen dip, önceki tepe şartı yok.
Net dip: (1) düşüş, son stoptan tepeye yükselişin en az %38,2'si, (2) düşüş en az 2 ATR, (3) kapanış düşüşün yarısını geri almış, (4) dip mevcut stopun üstünde.
  python3 casper/stop_net.py <günlük klasör> <saatlik klasör>   -> stop_net.csv (eski ve yeni stop)"""
import glob, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
import dip_test as dt, v2_gelistirme as v2, v3

DUS, KAT, DON = .382, 2.0, .5; HASSAS = (1 / 3, 1.25, .5)  # 1 porsiyonun stopu, her periyotta: Rıdvan'ın kararı, 23.12.2026; stop_net.csv karşılaştırması tek (normal) eşikle
BURA = os.path.dirname(os.path.abspath(__file__))

@dt.njit(cache=True)
def cik(o, h, l, c, hs, atr, ua, e, S, T3, ust, iz, oran=DUS, kat=KAT, don=DON):
    """ust: 1.00 sonrası üst periyot barları (hs: üst periyodun son barı, ua: o barın üst periyot ATR'si). iz: stop çizgisi. Döner: R, çıkış barı, 1.00 görüldü mü."""
    n = len(c); m = dt.COST / 2; E = c[e]; kal = 1.0; k = -m; HL = S; Pk = h[e]; pl = np.inf; hed = False; HH = -1.0; LL = np.inf; iz[0] = S
    for j in range(e + 1, n):
        if not hed and T3 > E and h[j] >= T3:
            k += .25 * (max(o[j], T3) / E * (1 - m) - 1); kal = .75; hed = True
            if ust: Pk = max(Pk, h[j]); pl = np.inf; HH = -1.0; LL = np.inf
        hf = ust and hed; HH = max(HH, h[j]); LL = min(LL, l[j])
        if not hf or hs[j]:
            H, L = (HH, LL) if hf else (h[j], l[j]); A = ua[j] if hf else atr[j]
            if c[j] < HL: iz[j - e] = HL; k += kal * (c[j] / E * (1 - m) - 1); return k * E / (E - S), j, hed
            if H <= Pk: pl = min(pl, L)
            d = Pk - pl
            if pl > HL and pl < 1e300 and d >= oran * (Pk - HL) and (np.isnan(A) or d >= kat * A) and c[j] >= pl + don * d: HL = pl; Pk = H; pl = np.inf
            elif H > Pk: Pk = H; pl = np.inf
            HH = -1.0; LL = np.inf
        iz[j - e] = HL
    return (k + kal * (c[n - 1] / E * (1 - m) - 1)) * E / (E - S), n - 1, hed

def kademe(o, h, l, c, hs, atr, ua, e, S, T3, ust, es=HASSAS):
    """İki kademe: hassas stop altında kapanışta 1 porsiyon (bir kez, grafiğin kendi periyodunda), normal stop altında kapanışta kalanlar. Döner: R, hassas çıkış barı, son çıkış barı."""
    iz = np.empty(len(c) - e); R, j, _ = cik(o, h, l, c, hs, atr, ua, e, S, T3, ust, iz)
    j2 = min(cik(o, h, l, c, hs, atr, ua, e, S, T3, False, iz, *es)[1], j)
    return R + .25 * (c[j2] - c[j]) * (1 - dt.COST / 2) / (c[e] - S), j2, j

def ust_atr(s):
    k = np.flatnonzero(s.hs); a = np.full(s.n, np.nan)
    if len(k) > 14:
        b = np.r_[0, k[:-1] + 1]; H, L = (np.array([f(x[i:j + 1]) for i, j in zip(b, k)]) for x, f in ((s.h, np.max), (s.l, np.min))); a[k] = dt.wilder(H, L, s.c[k], 14)
    return a

def seri_test(s):
    ua = ust_atr(s); R = []; ust = s.tf in ("1W", "1D")
    for d, _, p, fz, e, S, *_ in dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0):
        if e < 0 or e >= s.n - 1 or s.gun[e] < np.datetime64("2011-01-01"): continue
        D, P1 = s.l[d], s.h[p]; T = D + (P1 - D) / .382; iz = np.empty(s.n - e); a = v2.cik(s.o, s.h, s.l, s.c, s.hs, e, S, T, ust, np.empty(s.n - e)); y, x, _ = cik(s.o, s.h, s.l, s.c, s.hs, s.atr, ua, e, S, T, ust, iz)
        R.append((s.pazar, s.tf, s.gun[e], (P1 - S) / (P1 - D), a[0], y, a[2] - e, x - e))
    return R

def main():
    gd, sd = sys.argv[1:3]; fs = sorted(glob.glob(f"{gd}/*.csv"))
    with Pool(4) as p: R = [r for x in p.map(_dosya, [(f, f"{sd}/{os.path.basename(f)}", None) for f in fs], chunksize=8) for r in x]
    F = pd.DataFrame(R, columns=["pazar", "tf", "z", "oran", "eski", "yeni", "eski_bar", "yeni_bar"]); F["z"] = pd.to_datetime(F.z); F[["eski", "yeni"]] = F[["eski", "yeni"]].clip(upper=20); L = []
    for tf in v3.TFS:
        x = F[F.tf == tf]; o = x.z.median(); k = x.z.dt.to_period("Q" if tf in ("1W", "1D") else "M").astype(str)
        for g, q in (("hepsi", x), ("ilk yarı", x[x.z <= o]), ("son yarı", x[x.z > o]), ("ABD", x[x.pazar == "ABD"]), ("BIST", x[x.pazar == "BIST"])):
            f, t, *_ = dt.fark(q.yeni, q.eski, k[q.index]); L.append(dict(tf=tf, grup=g, n=len(q), eski_R=q.eski.mean(), yeni_R=q.yeni.mean(), fark=f, t=t, eski_kazanan=100 * (q.eski > 0).mean(), yeni_kazanan=100 * (q.yeni > 0).mean(), eski_medyan=q.eski.median(), yeni_medyan=q.yeni.median(), eski_bar=q.eski_bar.median(), yeni_bar=q.yeni_bar.median(), eski_bar_ort=q.eski_bar.mean(), yeni_bar_ort=q.yeni_bar.mean()))
    L = pd.DataFrame(L).round(3); L.to_csv(f"{BURA}/stop_net.csv", index=False); print(L.to_string())

def _dosya(a): return [r for s in v3.yukle(a) for r in seri_test(s)]

if __name__ == "__main__":
    main()
