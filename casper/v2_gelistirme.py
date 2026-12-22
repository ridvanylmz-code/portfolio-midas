#!/usr/bin/env python3
"""Casper v2, 1. aşama (PLAN4.md).  python3 casper/v2_gelistirme.py <genis_veri klasörü> [--yapay]
Klasörde ABD_SPY.csv ve BIST_XU100.csv endeks dosyaları da olmalı (yoksa indirilir)."""
import glob, os, sys, zlib
from multiprocessing import Pool
from types import SimpleNamespace as NS
import numpy as np, pandas as pd
import dip_test as dt, genis_test as gt, genis_veri as gv

BURA = os.path.dirname(os.path.abspath(__file__)); BAS, BIT = "2011-01-01", "2019-01-01"; KRAS, MC = 40, 200
W = np.array([0, 0, .25, 0.])

@dt.njit(cache=True)
def cik(o, h, l, c, hs, e, S, T3, haftalik, iz):
    """v1 çıkışı; haftalik=1 ise 1.00 sonrası haftalık yükselen dip (hs: haftanın son barı). iz[0..]: girişten itibaren birikimli getiri.
    Döner: R, getiri, çıkış barı, 1.00'e ulaştı mı."""
    n = len(c); m = dt.COST / 2; E = c[e]; kal = 1.0; k = -m; HL = S; Pk = h[e]; fz = False; pl = np.inf; hed = False; HH = -1.0; LL = np.inf; iz[0] = -m
    for j in range(e + 1, n):
        if not hed and T3 > E and h[j] >= T3:
            f = max(o[j], T3); k += .25 * (f / E * (1 - m) - 1); kal = .75; hed = True
            if haftalik: Pk = max(Pk, h[j]); fz = False; pl = np.inf; HH = -1.0; LL = np.inf
        hf = haftalik and hed; HH = max(HH, h[j]); LL = min(LL, l[j])
        if not hf or hs[j]:
            H, L = (HH, LL) if hf else (h[j], l[j])
            if c[j] < HL:
                k += kal * (c[j] / E * (1 - m) - 1); iz[j - e] = k; return k * E / (E - S), k, j, hed
            if not fz:
                if H > Pk: Pk = H; pl = np.inf
                else: pl = min(pl, L); fz = pl <= Pk - dt.PULL * (Pk - HL)
            else:
                pl = min(pl, L)
                if c[j] > Pk:
                    if pl > HL: HL = pl
                    Pk = H; fz = False; pl = np.inf
            HH = -1.0; LL = np.inf
        iz[j - e] = k + kal * (c[j] / E - 1)
    k += kal * (c[n - 1] / E * (1 - m) - 1); iz[n - 1 - e] = k
    return k * E / (E - S), k, n - 1, hed

def hazirla(f):
    P, _ = gt.parcalar(f); return [ozellik(s) for s in P]

def ozellik(s):
    g = s.b.t.dt.tz_localize(None); s.gun = g.to_numpy("datetime64[D]"); hf = (g - pd.to_timedelta(g.dt.weekday, unit="D")).to_numpy()
    s.hs = np.r_[hf[1:] != hf[:-1], False]                           # verinin son barında hafta bitti sayılmaz
    w = pd.Series(s.c[s.hs]); ok = np.where(w.rolling(40).count() < 40, np.nan, w > w.rolling(40).mean()); i = np.cumsum(s.hs) - s.hs - 1   # yalnız önceki haftalar
    s.haf = np.where(i >= 0, ok[np.maximum(i, 0)], np.nan) if len(ok) else np.full(s.n, np.nan)
    s.mom = np.full(s.n, np.nan); s.mom[252:] = s.c[231:-21] / s.c[:-252] - 1
    v = pd.Series(s.v); s.hac = (v / v.shift().rolling(20).mean()).to_numpy(); s.zir = pd.Series(s.h).rolling(252).max().to_numpy(); return s

def pazar_kur(P, endeks):
    """Ortak takvim, momentum sırası ve endeks filtresi."""
    gun = np.unique(np.concatenate([s.gun for s in P])); M = np.full((len(gun), len(P)), np.nan)
    for i, s in enumerate(P): s.g = np.searchsorted(gun, s.gun); M[s.g, i] = s.mom
    sira = pd.DataFrame(M).rank(axis=1, pct=True).to_numpy(); e = pd.Series(endeks.c.to_numpy(), index=endeks.t.to_numpy("datetime64[D]")); x = (e > e.rolling(200).mean()).where(e.rolling(200).count() == 200)
    ex = x.reindex(gun, method="ffill").astype(float).to_numpy(); I = np.full(M.shape, -1)
    F = {k: np.zeros(M.shape, bool) for k in ("K0", "K1", "K2", "K3", "KS")}
    for i, s in enumerate(P):
        I[s.g, i] = np.arange(s.n); k0 = np.zeros(s.n, bool); k0[252:-1] = True; k1 = k0 & (ex[s.g] == 1); k2 = k1 & (sira[s.g, i] > .7); k3 = k2 & (s.haf == 1); ks = k0 & (sira[s.g, i] > .7) & (s.haf == 1)
        for k, z in zip(F, (k0, k1, k2, k3, ks)): F[k][s.g, i] = z
    return NS(gun=gun, P=P, sira=sira, F=F, I=I)

def girisler(Z):
    L = []
    for i, s in enumerate(Z.P):
        for d, q, p, fz, e, S, *_ in dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0):
            if e < 252 or e >= s.n - 1 or str(s.gun[e]) < BAS: continue
            D, P1, E = s.l[d], s.h[p], s.c[e]; t = s.g[e]
            L.append(dict(i=i, sym=s.sym, pazar=s.pazar, t=t, zaman=str(s.gun[e]), e=e, E=E, S=S, D=D, P1=P1, T3=D + (P1 - D) / .382, ds=(E - S) / s.atr[e], dT=(D + (P1 - D) / .382 - E) / s.atr[e],
                          mom=Z.sira[t, i], hacim=s.hac[e] >= 1.5, sig=D >= .7 * s.zir[e], **{k: Z.F[k][t, i] for k in Z.F}))
    return pd.DataFrame(L)

def yol(s, e, S, T3, hft):
    iz = np.empty(s.n - e); R, y, x, hed = cik(s.o, s.h, s.l, s.c, s.hs, e, S, T3, hft, iz); return R, y, s.g[e:x + 1], iz[:x - e + 1]

def kos(Z, X, kat, hft=False, sakla=True):
    """X işlemleri + her biri için aynı gün aynı filtreden rastgele hisseler (cap) ve aynı hissede rastgele gün."""
    out = []; F = Z.F[kat]
    for r in X.to_dict("records"):
        s = Z.P[r["i"]]; g = np.random.default_rng(zlib.crc32(f"{r['sym']}{r['zaman']}".encode())); R, y, gg, iz = yol(s, r["e"], r["S"], r["T3"], hft)
        a = np.flatnonzero(F[r["t"]]); a = a[a != r["i"]]; a = g.permutation(a)[:KRAS]; alt = []
        for i in a:
            z = Z.P[i]; e = Z.I[r["t"], i]; E = z.c[e]; S = E - r["ds"] * z.atr[e]
            if S > 0: alt.append((i, (E - S) / E) + yol(z, e, S, E + r["dT"] * z.atr[e], hft))
        b = np.flatnonzero(F[s.g, r["i"]]); b = b[s.gun[b] >= np.datetime64(BAS)]; hr = []
        for e in g.permutation(b)[:KRAS]:
            S = s.c[e] - r["ds"] * s.atr[e]
            if S > 0: hr.append(yol(s, e, S, s.c[e] + r["dT"] * s.atr[e], hft)[0])
        n = lambda x: np.mean(x) if len(x) >= 5 else np.nan
        out.append({**r, "R": R, "y": y, "bar": len(iz) - 1, "rR": n([x[2] for x in alt]), "ry": n([x[3] for x in alt]), "hR": n(hr), "risk": (r["E"] - r["S"]) / r["E"], "_y": (gg, iz), "_alt": alt if sakla else None})
    return pd.DataFrame(out)

def portfoy(Z, X, g=None):
    """g verilirse her giriş aynı günün rastgele adayıyla değiştirilir."""
    N = len(Z.gun); b0 = np.searchsorted(Z.gun, np.datetime64(BAS)); nakit = 1.0; poz = []; ks = np.zeros(N); deg = np.zeros(N); alinan = 0
    def deger(p, t): k = np.searchsorted(p[0], t, side="right") - 1; return p[2] * (1 + p[1][k])
    for t, G in X:
        for p in [p for p in poz if p[0][-1] <= t]: nakit += p[2] * (1 + p[1][-1]); ks[p[0][-1]] += p[2] * (1 + p[1][-1])
        poz = [p for p in poz if p[0][-1] > t]
        for r in G:
            sec = (r["i"], r["risk"], None, None, *r["_y"])
            if g is not None:
                if not r["_alt"]: continue
                sec = r["_alt"][g.integers(len(r["_alt"]))]
            if len(poz) >= 10 or any(p[3] == sec[0] for p in poz): continue
            oz = nakit + sum(deger(p, t) for p in poz); w = min(.01 * oz / sec[1], .2 * oz, nakit)
            if w < .005 * oz: continue
            nakit -= w; ks[t] -= w; p = (sec[4], sec[5], w, sec[0]); poz.append(p); alinan += 1
            k = np.searchsorted(p[0], np.arange(p[0][0], p[0][-1]), side="right") - 1; deg[p[0][0]:p[0][-1]] += w * (1 + p[1][k])
    for p in poz: ks[p[0][-1]] += p[2] * (1 + p[1][-1])
    q = (1 + np.cumsum(ks) + deg)[b0:]; return olcu(q, Z.gun[b0:], alinan, (deg[b0:] / q).mean())

def olcu(q, gun, n=0, yat=1.0):
    r = q[1:] / q[:-1] - 1; yil = (gun[-1] - gun[0]).astype(int) / 365.25
    return dict(yillik=100 * (q[-1] ** (1 / yil) / q[0] ** (1 / yil) - 1), oynaklik=100 * r.std() * 252 ** .5, sharpe=r.mean() / r.std() * 252 ** .5, dusus=100 * (q / np.maximum.accumulate(q) - 1).min(), islem=n, yatirimda=100 * yat)

def grupla(X):
    """Gün gün, aynı günde güçlü hisse önce."""
    L = {}
    for r in X.sort_values(["t", "mom"], ascending=[True, False])[["t", "i", "risk", "_y", "_alt"]].to_dict("records"): L.setdefault(r["t"], []).append(r)
    return list(L.items())

def altut(Z):
    b0 = np.searchsorted(Z.gun, np.datetime64(BAS)); C = np.full((len(Z.gun), len(Z.P)), np.nan)
    for i, s in enumerate(Z.P): C[s.g, i] = s.c
    C = pd.DataFrame(C).ffill(limit=5).to_numpy()[b0:]; gun = Z.gun[b0:]; q = np.ones(len(gun)); ay = gun.astype("datetime64[M]"); a = 0
    for k in list(np.flatnonzero(ay[1:] != ay[:-1]) + 1) + [len(gun) - 1]:                                              # ay başı kapanışında eşit ağırlık
        ok = ~np.isnan(C[a]); x = pd.DataFrame(C[a:k + 1, ok]).ffill().to_numpy(); q[a:k + 1] = q[a] * (x / x[0]).mean(axis=1); a = k
    return olcu(q, gun)

def yil_t(X, x, y): return dt.fark(X[x], X[y] if isinstance(y, str) else np.full(len(X), y), pd.PeriodIndex(X.zaman, freq="Q").astype(str))

SIS = [(k, k, None, False) for k in ("K0", "K1", "K2", "K3")] + [("haftalik_stop", "K3", None, True), ("hacim", "K3", "hacim", False), ("sig", "K3", "sig", False),
       ("son", "KS", "sig", False), ("son+haftalik_stop", "KS", "sig", True)]      # PLAN4 kuralı uygulanınca: piyasa filtresi çıkar, sığ düzeltme eklenir

def pazar_taban(a):
    pz, P, endeks, tekrar = a; Z = pazar_kur(P, endeks); T = girisler(Z); x = endeks[(endeks.t >= max(BAS, str(Z.gun[0])))]
    return Z, T, [dict(pazar=pz, sistem="al-tut (eşit ağırlık)", **altut(Z)), dict(pazar=pz, sistem="endeks", **olcu(x.c.to_numpy() / x.c.iloc[0], x.t.to_numpy("datetime64[D]")))]

def is_kos(a):
    """ORT global'i çatallanmayla paylaşılır."""
    j, (ad, kat, m, hft) = a; pz, Z, T, tekrar = ORT[j]; X = T[T[kat]]; X = X[X[m]] if m else X
    X = kos(Z, X, kat, hft); G = grupla(X); r = portfoy(Z, G); g = np.random.default_rng(7)
    M = pd.DataFrame([portfoy(Z, G, g) for _ in range(tekrar if kat in ("K3", "KS") else max(4, tekrar // 4))])
    return j, ad, dict(pazar=pz, sistem=ad, **r, ras_sharpe=M.sharpe.median(), ras_yillik=M.yillik.median(), ras_dusus=M.dusus.median(), yuzdelik=100 * (M.sharpe < r["sharpe"]).mean()), X.drop(columns=["_y", "_alt"])

def ozet(X):
    f = yil_t(X, "R", "rR"); h = yil_t(X, "R", "hR"); fy = yil_t(X, "y", "ry"); s = np.sort(X.R)
    return dict(n=len(X), R=X.R.mean(), R_medyan=X.R.median(), kazanan=100 * (X.R > 0).mean(), yuzde=100 * X.y.mean(), R_en_iyi1_haric=s[:-max(1, len(s) // 100)].mean(), ayni_gun_R=X.rR.mean(), fark=f[0], t=f[1], fark_yuzde=100 * fy[0], t_yuzde=fy[1], ayni_hisse_R=X.hR.mean(), fark_h=h[0], t_h=h[1])

def endeks_oku(k, pz, sym):
    f = f"{k}/../endeks_{sym}.csv"
    if not os.path.exists(f):
        import shutil, tempfile; d = tempfile.mkdtemp(); print(gv.indir((pz, sym, d))); shutil.move(glob.glob(d + "/*.csv")[0], f)
    b = pd.read_csv(f).dropna(subset=["c"]); b = b[b.t < BIT]; b["t"] = pd.to_datetime(b.t); return b.reset_index(drop=True)

def yapay_seri(i, n=2268):
    g = np.random.default_rng(5000 + i); b = pd.bdate_range("2010-01-01", periods=n); v = np.clip(np.exp(np.cumsum(g.normal(0, .03, n))), .4, 2.5) * .006 if i % 2 else np.full(n, .006)
    ort = np.random.default_rng(99 + i // 90).normal(0, 1, (n, 8)); z = (.5 * ort + .87 * g.normal(0, 1, (n, 8))) * v[:, None]; x = np.exp(np.cumsum((z - v[:, None] ** 2 / 2).ravel())).reshape(n, 8) * 100; o = np.r_[100, x[:-1, -1]]
    s = NS(sym=f"S{i}", pazar="BIST" if i < 90 else "ABD", n=n, b=pd.DataFrame(dict(t=pd.to_datetime(b, utc=True))), o=o, h=np.maximum(o, x.max(1)), l=np.minimum(o, x.min(1)), c=x[:, -1], v=g.lognormal(0, .5, n)); s.atr = dt.wilder(s.h, s.l, s.c, 14); return ozellik(s)

def main():
    k = sys.argv[1]; yap = "--yapay" in sys.argv; gt.SON = BIT                                                        # 2019 sonrası hiç yüklenmez
    with Pool(4) as p:
        P = p.map(yapay_seri, range(810), chunksize=10) if yap else [s for x in p.map(hazirla2, sorted(glob.glob(f"{k}/*.csv")), chunksize=8) for s in x]
        assert max(s.gun[-1] for s in P) < np.datetime64(BIT)
        if yap: J = [(f"yapay{b}", P[b * 90:(b + 1) * 90], (lambda q: pd.DataFrame(dict(t=pd.to_datetime(q[0].gun), c=np.mean([s.c / s.c[0] for s in q], axis=0))))(P[b * 90:(b + 1) * 90]), 4) for b in range(9)]
        else: J = [(pz, [s for s in P if s.pazar == pz], endeks_oku(k, pz, e), MC) for pz, e in (("ABD", "SPY"), ("BIST", "XU100"))]
    global ORT; B = [pazar_taban(j) for j in J]; ORT = [(j[0], b[0], b[1], j[3]) for j, b in zip(J, B)]
    with Pool(4) as p: S = p.map(is_kos, [(j, x) for j in range(len(J)) for x in SIS], chunksize=1)
    port = pd.DataFrame([r for j, b in enumerate(B) for r in b[2] + [y for i, _, y, _ in S if i == j]]); isl = {x[0]: pd.concat([y for _, a, _, y in S if a == x[0]]) for x in SIS}
    if yap: isl = {a: x.assign(pazar="yapay") for a, x in isl.items()}
    O = pd.DataFrame([dict(sistem=a, pazar=z, **ozet(x if z == "hepsi" else x[x.pazar == z])) for a, x in isl.items() for z in (["hepsi"] if yap else ["hepsi", "BIST", "ABD"])]).round(3)
    print(O.to_string()); print(port.groupby("sistem", sort=False)[["sharpe", "ras_sharpe", "yuzdelik"]].mean().round(2) if yap else port.round(2).to_string())
    if yap: O.to_csv(f"{BURA}/v2_yapay.csv", index=False); return
    K = []; v = isl["K3"]
    for z in ("hepsi", "BIST", "ABD"):
        A = v if z == "hepsi" else v[v.pazar == z]; B = isl["haftalik_stop"]; B = B if z == "hepsi" else B[B.pazar == z]
        d = A.assign(R2=B.R.to_numpy()); assert (A.zaman.to_numpy() == B.zaman.to_numpy()).all(); f = yil_t(d, "R2", "R"); K.append(dict(secenek="haftalik_stop", pazar=z, n=len(A), fark=f[0], t=f[1]))
        q = lambda x: x.assign(T0_R=x.R, kume=pd.PeriodIndex(x.zaman, freq="Q").astype(str))
        import sistem_test as st
        for m in ("hacim", "sig"): K.append(dict(secenek=m, pazar=z, n=int(A[m].sum()), n_elenen=int((~A[m]).sum()), **st.ikigrup(q(A[A[m]]), q(A[~A[m]]))))
    K = pd.DataFrame(K).round(3); print(K.to_string())
    O.to_csv(f"{BURA}/v2_islem_ozeti.csv", index=False); port.round(3).to_csv(f"{BURA}/v2_portfoy.csv", index=False); K.to_csv(f"{BURA}/v2_iyilestirme.csv", index=False)
    isl["K0"].drop(columns=["i", "t", "e"]).round(4).to_csv(f"{BURA}/v2_islemler.csv", index=False)

def hazirla2(f): gt.SON = BIT; return hazirla(f)
if __name__ == "__main__":
    main()
