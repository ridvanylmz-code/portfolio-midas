#!/usr/bin/env python3
"""Casper 3. adım: sabit kurallarla son sınav (PLAN3.md).  python3 casper/genis_test.py <genis_veri klasörü>"""
import glob, os, sys, zlib
from multiprocessing import Pool
from types import SimpleNamespace as NS
import numpy as np, pandas as pd
import dip_test as dt, sistem_test as st

BURA = os.path.dirname(os.path.abspath(__file__)); PENC, NR, TAVAN = 250, 200, 10.0

@dt.njit(cache=True)
def ras(o, h, l, c, atr, B, ds, dd, dT, W, deger):
    """Rastgele girişlerin ortalama R, ±tavanlı R, % getiri ve 1.00'e L1'den önce ulaşma oranı."""
    bos = np.empty(0); a = np.zeros(4); m = 0; mv = 0; res = np.empty(1); R1 = np.empty(1)
    for r in B:
        S = c[r] - ds * atr[r]
        if S <= 0: continue
        T = c[r] + dT * atr[r]; x = st.cik(o, h, l, c, r, S, c[r] - dd * atr[r], T, W, deger, 0, 0, bos)
        a[0] += x[0]; a[1] += min(x[0], TAVAN); a[2] += x[1]; m += 1
        dt.yuru(o, h, l, r + 1, c[r], S, T[2:3], False, res, R1)
        if not np.isnan(res[0]): a[3] += res[0]; mv += 1
    a[:3] /= max(m, 1); a[3] = a[3] / mv if mv else np.nan
    return a

def parcalar(f):
    """Temizle, düzeltme hatasında böl (PLAN3)."""
    pazar, sym = os.path.basename(f)[:-4].split("_", 1); b = pd.read_csv(f); ham = len(b)
    b = b.dropna(subset=list("ohlc")); b = b[(b[list("ohlc")] > 0).all(axis=1)]; b = b[~((b.v.fillna(0) == 0) & (b.h == b.l))]
    b = b.drop_duplicates("t", keep="last"); b = b[b.t < SON].reset_index(drop=True); bozuk = int(((b.h < b[["o", "c"]].max(axis=1) * .9999) | (b.l > b[["o", "c"]].min(axis=1) * 1.0001)).sum())
    b["h"] = b[["o", "h", "l", "c"]].max(axis=1); b["l"] = b[["o", "h", "l", "c"]].min(axis=1)
    g = (b.c / b.c.shift()).fillna(1); kes = ((g - 1).abs() > .22) if pazar == "BIST" else ((g > 3) | (g < 1 / 3)); p = kes.cumsum(); L = []
    for _, x in b.groupby(p):
        if len(x) < 300: continue
        x = x.reset_index(drop=True); s = NS(sym=sym, pazar=pazar, tf="1D", n=len(x), b=pd.DataFrame(dict(t=pd.to_datetime(x.t, utc=True))), **{k: x[k].to_numpy(float) for k in "ohlcv"})
        s.atr = dt.wilder(s.h, s.l, s.c, 14); L.append(s)
    return L, dict(sym=sym, pazar=pazar, ham=ham, kalan=sum(s.n for s in L), bolunme=int(kes.sum()), bozuk=bozuk)

SON = "2026-12-22"                                  # indirme günü ve sonrası atılır

def hisse(f):
    P, bilgi = parcalar(f); out, al = [], []
    for s in P:
        s.L = []; q4 = s.b.t.dt.year.astype(str) + "Q" + s.b.t.dt.quarter.astype(str)
        for d, q, p, fz, e, S, *_ in dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0):
            if e < 0: continue
            D, P1, E, a = s.l[d], s.h[p], s.c[e], s.atr[e]; T = D + (P1 - D) * dt.KAT; bos = np.empty(0)
            r = dict(sym=s.sym, pazar=s.pazar, zaman=str(s.b.t[e])[:10], kume=q4[e], e=e, E=E, S=S, D=D, P1=P1, T=T)
            res, R1 = np.empty(1), np.empty(1); dt.yuru(s.o, s.h, s.l, e + 1, E, S, T[2:3], False, res, R1); r["vur"] = res[0]; r["sur"] = (E - S) / (T[2] - S)
            g = np.random.default_rng(zlib.crc32(f"{s.sym}{r['zaman']}".encode())); geo = ((E - S) / a, (E - D) / a, (T - E) / a)
            v = np.arange(max(49, e - PENC), min(s.n - 1, e + PENC + 1)); v = v[v != e]; k = int(s.n * .6)
            y = np.arange(49, k) if e < k else np.arange(k, s.n - 1)
            B, B2 = (g.choice(x, min(NR, len(x)), replace=False) for x in (v, y))
            for ad in ("T0", "deger"):
                W, dg, ks, er = st.CIKIS[ad]; x = st.cik(s.o, s.h, s.l, s.c, e, S, D, T, W, dg, ks, er, bos)
                r[f"{ad}_R"], r[f"{ad}_y"], r[f"{ad}_acik"], r[f"{ad}_bar"] = x[0], 100 * x[1], x[3], x[2] - e
                z = ras(s.o, s.h, s.l, s.c, s.atr, B, *geo, W, dg); r[f"{ad}_rR"], r[f"{ad}_rRt"], r[f"{ad}_ry"] = z[0], z[1], 100 * z[2]
                if ad == "T0": r["rvur"] = z[3]; r["T0_rR_yari"] = ras(s.o, s.h, s.l, s.c, s.atr, B2, *geo, W, dg)[0]
            s.L.append(r)
        out += s.L
    if P: al.append(st.altut([max(P, key=lambda s: s.n)]).assign(pazar=bilgi["pazar"]))
    return out, bilgi, al

def satir(F, ad="T0"):
    R = F[f"{ad}_R"]; f, t, n, G = dt.fark(R, F[f"{ad}_rR"], F.kume); ft, tt, *_ = dt.fark(R.clip(upper=TAVAN), F[f"{ad}_rRt"], F.kume); s = np.sort(R)
    fv, tv, nv, _ = dt.fark(F.vur, F.rvur, F.kume); fy, ty, *_ = dt.fark(F[f"{ad}_y"], F[f"{ad}_ry"], F.kume)
    return dict(n=n, ceyrek=G, R=R.mean(), rasR=F[f"{ad}_rR"].mean(), fark=f, t=t, saptanabilir=2.8 * abs(f / t) if t else np.nan, fark_tavanli=ft, t_tavanli=tt, R_medyan=R.median(), kazanan=100 * (R > 0).mean(),
                R_en_iyi1_haric=s[:-max(1, round(.01 * len(s)))].mean(), yuzde=F[f"{ad}_y"].mean(), ras_yuzde=F[f"{ad}_ry"].mean(), t_yuzde=ty, tR=dt.fark(R, np.zeros(len(R)), F.kume)[1],
                vur=F.vur.mean(), rvur=F.rvur.mean(), sur=F.sur.mean(), t_vur=tv, bar=F[f"{ad}_bar"].median(), acik=int(F[f"{ad}_acik"].sum()))

def main():
    with Pool(4) as p: S = p.map(hisse, sorted(glob.glob(f"{sys.argv[1]}/*.csv")), chunksize=8)
    F = pd.DataFrame([r for x, _, _ in S for r in x]); B = pd.DataFrame([b for _, b, _ in S]); A = pd.concat([a for *_, al in S for a in al])
    U = pd.read_csv(f"{BURA}/genis_uyeler.csv"); gir = dict(zip(U.sym[U.pazar == "ABD"], U.endekse_giris[U.pazar == "ABD"]))
    F["eski"] = F.zaman < "2019-01-01"; F["uye"] = [p == "ABD" and isinstance(gir.get(s), str) and z >= gir[s] for p, s, z in zip(F.pazar, F.sym, F.zaman)]
    G = {"hepsi": F, "BIST": F[F.pazar == "BIST"], "ABD": F[F.pazar == "ABD"], "2019 öncesi": F[F.eski], "2019 sonrası": F[~F.eski], "ABD, yalnız endeks üyesiyken": F[F.uye]}
    for p in ("BIST", "ABD"):
        for e, ad in ((True, "2019 öncesi"), (False, "2019 sonrası")): G[f"{p} {ad}"] = F[(F.pazar == p) & (F.eski == e)]
    O = pd.DataFrame([dict(grup=k, sistem=ad, **satir(x, ad)) for ad in ("T0", "deger") for k, x in G.items()])
    y = [dict(grup=k, sistem="T0, eski taban (yarı dönem)", n=len(x), R=x.T0_R.mean(), rasR=x.T0_rR_yari.mean(), **dict(zip(("fark", "t"), dt.fark(x.T0_R, x.T0_rR_yari, x.kume)))) for k, x in G.items()]
    pd.concat([O, pd.DataFrame(y)]).round(3).to_csv(f"{BURA}/genis_sonuclar.csv", index=False)
    F["hedef_1.00"] = [t[2] for t in F["T"]]; F.drop(columns=["T", "kume", "e"]).round(3).to_csv(f"{BURA}/genis_islemler.csv", index=False)
    A.drop(columns=["periyot"]).round(2).to_csv(f"{BURA}/genis_altut.csv", index=False); B.to_csv(f"{BURA}/genis_veri_kalitesi.csv", index=False)
    o = O[O.sistem == "T0"].set_index("grup"); K = {"1 birlikte fark>0 ve t>=2": o.fark["hepsi"] > 0 and o.t["hepsi"] >= 2, "2 iki pazarda fark>0": (o.fark[["BIST", "ABD"]] > 0).all(),
        "3 iki dönemde fark>0": (o.fark[["2019 öncesi", "2019 sonrası"]] > 0).all(), "4 tavanlı fark>0": o.fark_tavanli["hepsi"] > 0, "5 ortalama R>0": o.R["hepsi"] > 0}
    print(*[f"{k}: {'EVET' if v else 'HAYIR'}" for k, v in K.items()], "PLAN3 KÂĞIT ÜSTÜ KARARI: " + ("GEÇTİ" if all(K.values()) else "GEÇMEDİ"),
          "UYARI: ±250 bar tabanı Casper lehine yanlı (genis_taban_kontrol.py); geçerli karar için GENIS.md'ye bak.", sep="\n")

if __name__ == "__main__":
    main()
