#!/usr/bin/env python3
"""Casper v3: haftalık / günlük / 4 saat / 1 saat için ortak veri, sinyal ve özellik kodu + iyileştirme testi (PLAN5.md).
  python3 casper/v3.py <günlük klasör> <saatlik klasör>"""
import glob, os, sys, zlib
from multiprocessing import Pool
from types import SimpleNamespace as NS
import numpy as np, pandas as pd
import dip_test as dt, v2_gelistirme as v2

BURA = os.path.dirname(os.path.abspath(__file__)); TFS = ["1W", "1D", "4h", "1h"]; UST = {"1W": "1M", "1D": "1W", "4h": "1D", "1h": "1D"}
OZ = ["mom", "mom3", "hafta", "piyasa", "zirve", "sig", "ralli", "ko", "hacim", "guc", "hiz", "uzama"]; IKILI = {"hafta", "piyasa"}
KRAS = 40; ENDEKS = {"ABD": "SPY", "BIST": "XU100"}

def oku(f, son=None, seans=False):
    pazar, sym = os.path.basename(f)[:-4].split("_", 1); b = pd.read_csv(f).dropna(subset=list("ohlc")); b = b[(b[list("ohlc")] > 0).all(axis=1)]
    b = (b if seans else b[~((b.v.fillna(0) == 0) & (b.h == b.l))]).drop_duplicates("t", keep="last"); b["t"] = pd.to_datetime(b.t).astype("datetime64[ns]")
    if son is not None: b = b[b.t < son]
    b = b.reset_index(drop=True); b["h"] = b[["o", "h", "l", "c"]].max(axis=1); b["l"] = b[["o", "h", "l", "c"]].min(axis=1); return pazar, sym, b

def kes(b, pazar):
    """Düzeltme hatasından sonraki son temiz parça(lar)."""
    if not len(b): return []
    g = (b.c / b.c.shift()).fillna(1); k = ((g - 1).abs() > .22) if pazar == "BIST" else ((g > 3) | (g < 1 / 3)); return [x.reset_index(drop=True) for _, x in b.groupby(k.cumsum())]

def anahtar(t, tf):
    g = t.dt.normalize()
    if tf == "1M": return g - pd.to_timedelta(g.dt.day - 1, unit="D")
    if tf == "1W": return g - pd.to_timedelta(g.dt.weekday, unit="D")
    if tf == "1D": return g
    return g + pd.to_timedelta(570 + ((t.dt.hour * 60 + t.dt.minute - 570).clip(lower=0) // 240) * 240, unit="m") if tf == "4h" else t

def topla(b, tf):
    if tf == "1h": return b
    k = anahtar(b.t, tf); x = b.groupby(k).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")); x.index.name = "t"; return x.reset_index()

def seri(sym, pazar, tf, b, d):
    """b: sinyal periyodu barları, d: günlük barlar (seçim özellikleri; yalnız önceki tamamlanmış günler)."""
    s = NS(sym=sym, pazar=pazar, tf=tf, n=len(b), gun=b.t.to_numpy("datetime64[m]"), **{k: b[k].to_numpy(float) for k in "ohlcv"}); s.atr = dt.wilder(s.h, s.l, s.c, 14)
    u = anahtar(b.t, UST[tf]).to_numpy(); s.hs = np.r_[u[1:] != u[:-1], False]; v = pd.Series(s.v); s.hac = (v / v.shift().rolling(20).mean()).to_numpy()
    c, h = d.c, d.h; G = pd.DataFrame(dict(mom=c.shift(21) / c.shift(252) - 1, mom3=c / c.shift(63) - 1, zirve=h.rolling(252).max()))
    w = topla(d, "1W"); ok = (w.c > w.c.rolling(40).mean()).where(w.c.rolling(40).count() == 40).astype(float)
    son = {"1W": pd.Timedelta(days=7), "1D": pd.Timedelta(days=1)}.get(tf, pd.Timedelta(0)); z = b.t.dt.normalize() + son               # bu andan önceki günler bilinir
    i = np.searchsorted(d.t.to_numpy(), z.to_numpy()) - 1; al = lambda x: np.where(i >= 0, x.to_numpy(float)[np.maximum(i, 0)], np.nan)
    s.mom, s.mom3, s.zir = al(G.mom), al(G.mom3), al(G.zirve)
    j = np.searchsorted((w.t + pd.Timedelta(days=7)).to_numpy(), z.to_numpy(), side="right") - 1; s.haf = np.where(j >= 0, ok.to_numpy()[np.maximum(j, 0)], np.nan) if len(w) else np.full(s.n, np.nan)
    return s

def yukle(a):
    f, fs, sg = a; pazar, sym, d = oku(f, sg); L = []; P = kes(d, pazar)
    if not P: return L
    for i, x in enumerate(P):
        for tf in ("1W", "1D"):
            b = topla(x, tf)
            if len(b) >= 120: L.append(seri(sym, pazar, tf, b, x))
    if fs and os.path.exists(fs):
        *_, h = oku(fs); x = P[-1]
        for y in kes(h, pazar)[-1:]:
            y = y[y.t >= x.t.iloc[0]].reset_index(drop=True)
            for tf in ("4h", "1h"):
                b = topla(y, tf)
                if len(b) >= 300: L.append(seri(sym, pazar, tf, b, x))
    return L

def pazar_kur(P, e):
    """Ortak bar takvimi, kesitsel sıralar, piyasa filtresi."""
    gun = np.unique(np.concatenate([s.gun for s in P])); I = np.full((len(gun), len(P)), -1, np.int32); M = np.full((2, len(gun), len(P)), np.nan)
    for i, s in enumerate(P): s.g = np.searchsorted(gun, s.gun); I[s.g, i] = np.arange(s.n); M[0, s.g, i] = s.mom; M[1, s.g, i] = s.mom3
    r = [pd.DataFrame(m).rank(axis=1, pct=True).to_numpy() for m in M]; x = (e.c > e.c.rolling(200).mean()).where(e.c.rolling(200).count() == 200).astype(float); tf = P[0].tf
    z = pd.Series(gun).dt.normalize() + {"1W": pd.Timedelta(days=7), "1D": pd.Timedelta(days=1)}.get(tf, pd.Timedelta(0)); k = np.searchsorted(e.t.to_numpy(), z.to_numpy()) - 1
    return NS(gun=gun, P=P, I=I, mom=r[0], mom3=r[1], piy=np.where(k >= 0, x.to_numpy()[np.maximum(k, 0)], np.nan), pazar=P[0].pazar, tf=tf)

def ozellikler(Z, i, d, p, e, S):
    s = Z.P[i]; t = s.g[e]; D, P1, E = s.l[d], s.h[p], s.c[e]; T = D + (P1 - D) / .382; bant = s.h[e] - s.l[e]
    return dict(mom=Z.mom[t, i], mom3=Z.mom3[t, i], hafta=s.haf[e], piyasa=Z.piy[t], zirve=E / s.zir[e] if s.zir[e] > 0 else np.nan, sig=-(P1 - S) / (P1 - D), ralli=(P1 - D) / s.atr[d],
                ko=(T - E) / (E - S) if E > S else np.nan, hacim=s.hac[e] if np.isfinite(s.hac[e]) else np.nan, guc=(E - s.l[e]) / bant if bant > 0 else np.nan, hiz=-float(e - d), uzama=-(E - P1) / s.atr[e])

def sinyaller(Z, bas, dilim=(0, 1)):
    L = []
    for i, s in enumerate(Z.P):
        if i % dilim[1] != dilim[0]: continue
        for d, q, p, fz, e, S, *_ in dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0):
            if e < 0 or e >= s.n - 1 or s.gun[e] < bas: continue
            D, P1, E = s.l[d], s.h[p], s.c[e]; T = D + (P1 - D) / .382; r = dict(sym=s.sym, pazar=s.pazar, tf=s.tf, i=i, e=e, zaman=s.gun[e], E=E, S=S, D=D, P1=P1, T3=T, **ozellikler(Z, i, d, p, e, S))
            ds, dT, t = (E - S) / s.atr[e], (T - E) / s.atr[e], s.g[e]; g = np.random.default_rng(zlib.crc32(f"{s.sym}{s.gun[e]}".encode())); a = np.flatnonzero((Z.I[t] >= 49)); a = g.permutation(a[a != i])[:KRAS]
            for ad, hft in (("kendi", False), ("ust", True)):
                r[f"R_{ad}"], r[f"y_{ad}"], gg, _ = v2.yol(s, e, S, T, hft); X = []
                for m in a:
                    z = Z.P[m]; k = Z.I[t, m]; F = z.c[k] - ds * z.atr[k]
                    if F > 0 and k < z.n - 1: X.append(v2.yol(z, k, F, z.c[k] + dT * z.atr[k], hft)[0])
                r[f"r_{ad}"] = np.mean(X) if len(X) >= 5 else np.nan; r[f"bar_{ad}"] = len(gg) - 1
            L.append(r)
    return L

def kume(z): return pd.PeriodIndex(pd.to_datetime(z), freq="Q" if (z.max() - z.min()) > np.timedelta64(1500, "D") else "M").astype(str)

def ikigrup(P, Q, k="x"):
    f = P[k].mean() - Q[k].mean(); e = pd.concat([(P[k] - P[k].mean()).div(len(P)).groupby(P.kume).sum(), -(Q[k] - Q[k].mean()).div(len(Q)).groupby(Q.kume).sum()], axis=1).sum(axis=1); G = len(e)
    se = np.sqrt((e ** 2).sum() * G / (G - 1)) if G > 2 else np.nan; return f, f / se if se else np.nan

def isle(j): return pd.DataFrame(sinyaller(ORT[j[0]], *j[1:]))

def puanla(F, sec):
    """sec: {özellik: (yön, eşik)}"""
    return sum(((F[o] > x) if y > 0 else (F[o] <= x)).astype(int) for o, (y, x) in sec.items()) if sec else pd.Series(0, index=F.index)

def main():
    global ORT; gd, sd = sys.argv[1:3]; fs = sorted(glob.glob(f"{gd}/*.csv"))
    with Pool(4) as p: S = [s for x in p.map(yukle, [(f, f"{sd}/{os.path.basename(f)}", None) for f in fs], chunksize=8) for s in x]
    E = {pz: oku(f"{gd}/../endeks_{s}.csv")[2] for pz, s in ENDEKS.items()}; print('veri tamam', len(S), file=sys.stderr, flush=True); ORT = {(tf, pz): pazar_kur([s for s in S if s.tf == tf and s.pazar == pz], E[pz]) for tf in TFS for pz in E}
    J = [(k, np.datetime64("2011-01-01"), (m, 8)) for m in range(8) for k in sorted(ORT, key=lambda k: -len(ORT[k].gun) * len(ORT[k].P))]
    with Pool(4) as p: F = pd.concat(p.map(isle, J, chunksize=1), ignore_index=True)
    F.to_pickle(f"{gd}/../v3_sinyal.pkl"); rapor(F)

def rapor(F):
    O, D, K = [], [], []
    for tf in TFS:
        X = F[F.tf == tf].copy(); X["kume"] = kume(X.zaman); sinir = np.datetime64("2019-01-01") if tf in ("1W", "1D") else X.zaman.sort_values().iloc[int(len(X) * .6)].normalize(); A, B = X[X.zaman < sinir], X[X.zaman >= sinir]
        f, t, *_ = dt.fark(A.R_ust, A.R_kendi, A.kume); g = dt.fark(B.R_ust, B.R_kendi, B.kume); ad = "ust" if t >= 2 else "kendi"
        K.append(dict(tf=tf, sinir=str(sinir)[:10], gel_fark=f, gel_t=t, dog_fark=g[0], dog_t=g[1], secilen=ad)); sec = {}
        for q in (A, B, X): q["x"] = q[f"R_{ad}"].clip(upper=20) - q[f"r_{ad}"].clip(upper=20)
        for o in OZ:
            a, b = (q[q[o].notna() & q.x.notna()] for q in (A, B)); es = .5 if o in IKILI else a[o].median(); w = [ikigrup(q[q[o] > es], q[q[o] <= es]) if min((q[o] > es).sum(), (q[o] <= es).sum()) >= 30 else (np.nan, np.nan) for q in (a, b)]
            if abs(w[0][1]) >= 2: sec[o] = (int(np.sign(w[0][1])), float(es))
            D.append(dict(tf=tf, ozellik=o, esik=es, gel_fark=w[0][0], gel_t=w[0][1], dog_fark=w[1][0], dog_t=w[1][1], puanda=o in sec))
        for nm, q in (("geliştirme", A), ("doğrulama", B)):
            q = q.copy(); q["puan"] = puanla(q, sec); yari = (len(sec) + 1) // 2
            for gr, z in [("hepsi", q)] + ([("yüksek puan", q[q.puan > len(sec) / 2]), ("düşük puan", q[q.puan <= len(sec) / 2])] if sec else []) + [(p, q[q.pazar == p]) for p in ("BIST", "ABD")]:
                if len(z) < 5: continue
                h = dt.fark(z[f"R_{ad}"], z[f"r_{ad}"], z.kume); O.append(dict(tf=tf, donem=nm, grup=gr, n=len(z), R=z[f"R_{ad}"].mean(), medyan=z[f"R_{ad}"].median(), kazanan=100 * (z[f"R_{ad}"] > 0).mean(), yuzde=100 * z[f"y_{ad}"].mean(), ras=z[f"r_{ad}"].mean(), fark=h[0], t=h[1], bar=z[f"bar_{ad}"].median()))
            if sec: h = ikigrup(q[q.puan > len(sec) / 2], q[q.puan <= len(sec) / 2]); K[-1][nm + "_puan_fark"], K[-1][nm + "_puan_t"] = h
        K[-1]["puan"] = "; ".join(f"{o} {'>' if y > 0 else '<='} {x:.3g}" for o, (y, x) in sec.items())
    for n, x in (("ozet", O), ("ozellik", D), ("karar", K)): x = pd.DataFrame(x).round(3); x.to_csv(f"{BURA}/v3_{n}.csv", index=False); print(x.to_string())

if __name__ == "__main__":
    main()
