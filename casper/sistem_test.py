#!/usr/bin/env python3
"""Casper 2. adım: tüm sistem testi (kurallar PLAN2.md'de, dip tanımı dip_test.py'den).
  python3 casper/sistem_test.py --saatlik ../Veri-Dosyasi/ohlcv_1h --teknik <teknik-data klasörü>"""
import argparse, os, zlib
import numpy as np, pandas as pd
import dip_test as dt
from dip_test import njit

YOK = np.zeros(4)
w = lambda **k: np.array([k.get(x, 0.) for x in ("a", "b", "c", "d")])       # 0.618, 0.786, 1.00, 1.00@0.236 payları
CIKIS = {"T0": (w(c=.25), 0, 0, 0), "deger": (w(c=.25), 1, 0, 0), "buyuk_bolum": (w(c=.25), 0, 1, 0), "hedefsiz": (w(), 0, 0, 0),
         "kismi": (w(a=.25, b=.25, c=.25), 0, 0, 0), "ikinci_hedef": (w(c=.25, d=.25), 0, 0, 0), "hepsi_1.00": (w(c=1.), 0, 0, 0),
         "hizli": (w(a=.5, c=.5), 1, 0, 0), "ertesi_acilis": (w(c=.25), 0, 0, 1)}
FILTRE = ["f_endeks", "f_haftalik", "f_ko2", "f_ucu"]
NR = 200


@njit(cache=True)
def cik(o, h, l, c, e, S, D, T, W, deger, kismi, ertesi, iz):
    """e barı kapanışında (ertesi=1: e+1 açılışında) giriş. Döner: R, % getiri, çıkış barı, açık mı, yükselen dip sayısı.
    iz: uzunluğu n ise bar bar birikimli getiri (giriş fiyatına oran) yazılır."""
    n = len(c); m = dt.COST / 2; plan = c[e]; E = plan
    if ertesi:
        if e + 1 >= n: return np.nan, np.nan, e, 0, 0
        E = o[e + 1]
    kal = 1.0; k = -m; HL = S; onc = D; Pk = h[e]; fz = False; pl = np.inf; hl = 0; sat = np.zeros(4); kir = 0; bekle = 0.0
    top = E / (plan - S)
    for j in range(e + 1, n):
        if bekle > 0:                                                  # dünkü kapanış sinyali, bugünkü açılış
            k += bekle * (o[j] / E * (1 - m) - 1); kal -= bekle; bekle = 0.0
            if kal < 1e-9:
                if len(iz): iz[j:] = k
                return k * top, k, j, 0, hl
        for i in range(4):                                             # açılışta hedef üstü boşluk
            if W[i] > 0 and not sat[i] and o[j] >= T[i] and T[i] > plan:
                q = min(W[i], kal); k += q * (o[j] / E * (1 - m) - 1); kal -= q; sat[i] = 1
        if deger and l[j] <= HL and kal > 1e-9:
            k += kal * (min(o[j], HL) / E * (1 - m) - 1); kal = 0.0
        for i in range(4):
            if W[i] > 0 and not sat[i] and h[j] >= T[i] and T[i] > plan and kal > 1e-9:
                q = min(W[i], kal); k += q * (T[i] / E * (1 - m) - 1); kal -= q; sat[i] = 1
        if kal > 1e-9 and c[j] < HL:
            q = kal
            if kismi and kir == 0: q = .75 * kal; HL = onc; kir = 1
            if c[j] < HL: q = kal
            if ertesi:
                if j + 1 < n: bekle = q
            else: k += q * (c[j] / E * (1 - m) - 1); kal -= q
        if kal < 1e-9:
            if len(iz): iz[j:] = k
            return k * top, k, j, 0, hl
        if not fz:
            if h[j] > Pk: Pk = h[j]; pl = np.inf
            else:
                pl = min(pl, l[j]); fz = pl <= Pk - dt.PULL * (Pk - HL)
        else:
            pl = min(pl, l[j])
            if c[j] > Pk:
                if pl > HL: onc = HL; HL = pl; hl += 1
                Pk = h[j]; fz = False; pl = np.inf
        if len(iz): iz[j] = k + kal * (c[j] / E - 1)
    k += kal * (c[n - 1] / E * (1 - m) - 1)
    return k * top, k, n - 1, 1, hl

@njit(cache=True)
def ras(o, h, l, c, atr, B, ds, dd, dT, W, deger, kismi, ertesi):
    bos = np.empty(0); a = 0.0; b = 0.0; m = 0
    for r in B:
        S = c[r] - ds * atr[r]
        if S <= 0: continue
        x = cik(o, h, l, c, r, S, c[r] - dd * atr[r], c[r] + dT * atr[r], W, deger, kismi, ertesi, bos)
        if not np.isnan(x[0]): a += x[0]; b += x[1]; m += 1
    return (a / m, b / m) if m else (np.nan, np.nan)


def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()

def filtreler(s, S, endeks):
    """Her bar kapanışında bilinen filtre değeri (1/0/nan)."""
    tz = "Europe/Istanbul" if s.pazar == "BIST" else "America/New_York"
    g = s.b.t.dt.tz_convert(tz).dt.tz_localize(None).dt.normalize()
    def son(zaman, deger, sinir):                                      # zaman < sinir olan son değer
        if not len(deger): return np.full(len(sinir), np.nan)
        i = np.searchsorted(zaman.to_numpy(), sinir.to_numpy(), side="left") - 1
        return np.where(i >= 0, deger[np.maximum(i, 0)], np.nan)
    d = endeks[s.pazar]; dg = d.t.dt.tz_convert(tz).dt.tz_localize(None).dt.normalize()
    de = np.where(np.arange(len(d)) < 88, np.nan, d.c > ema(d.c, 89))
    gun = pd.Timedelta(days=1); ek = {"1D": gun, "1W": 7 * gun}.get(s.tf, 0 * gun)
    fe = son(dg, de, g + ek)
    W = S[s.sym, "1W"]; wg = W.t.dt.tz_convert(tz).dt.tz_localize(None).dt.normalize(); wg = wg - pd.to_timedelta(wg.dt.weekday, unit="D")
    we = np.where(np.arange(len(W)) < 20, np.nan, W.c > ema(W.c, 21))
    fw = we if s.tf == "1W" else son(wg, we, g - 6 * gun)              # yalnız tamamlanmış haftalar: pazartesi+7 <= gün
    return fe, fw


def islemler(s, N=50):
    L = []
    for d, q, p, fz, ec, sc, ei, si, dur in dt.bul(s.h, s.l, s.c, s.atr, N, 2, 2.0, 0.0):
        if ec < 0: continue
        D, P1 = s.l[d], s.h[p]; T = D + (P1 - D) * dt.KAT
        L.append(dict(sym=s.sym, pazar=s.pazar, tf=s.tf, yari=s.yari(ec), kume=s.kume[ec], zaman=s.b.t[ec], e=ec, d=d, E=s.c[ec], S=sc, D=D, P1=P1, T=T,
                      ko=(T[2] - s.c[ec]) / (s.c[ec] - sc), risk=(s.c[ec] - sc) / s.c[ec], derin=s.derin[d], f_endeks=s.fe[ec], f_haftalik=s.fw[ec]))
    return L

def uygula(s, L, rnd=True):
    bos = np.empty(0)
    for r in L:
        e = r["e"]; a = s.atr[e]; g = np.random.default_rng(zlib.crc32(f"{s.sym}{s.tf}{e}".encode()))
        v = s.havuz(r["yari"]); hav = {"": v}
        r["f_ko2"] = float(r["ko"] >= 2); f3 = [r["f_endeks"], r["f_haftalik"], r["f_ko2"]]
        r["f_ucu"] = np.nan if np.isnan(f3).any() else float(min(f3))
        hav["f_endeks"] = v[s.fe[v] == 1]; hav["f_haftalik"] = v[s.fw[v] == 1]
        secim = {k: (x if len(x) <= NR else g.choice(x, NR, replace=False)) for k, x in hav.items()}
        for ad, (W, dg, ks, er) in CIKIS.items():
            R, y, son, acik, hl = cik(s.o, s.h, s.l, s.c, e, r["S"], r["D"], r["T"], W, dg, ks, er, bos)
            r[f"{ad}_R"], r[f"{ad}_y"], r[f"{ad}_son"], r[f"{ad}_acik"], r[f"{ad}_hl"] = R, 100 * y, son, acik, hl
            if rnd and len(v) >= 20:
                geo = ((r["E"] - r["S"]) / a, (r["E"] - r["D"]) / a, (r["T"] - r["E"]) / a)
                r[f"{ad}_rR"], z = ras(s.o, s.h, s.l, s.c, s.atr, secim[""], *geo, W, dg, ks, er); r[f"{ad}_ry"] = 100 * z
                if ad == "T0":
                    for k in ("f_endeks", "f_haftalik"):
                        r[f"rR_{k}"] = ras(s.o, s.h, s.l, s.c, s.atr, secim[k], *geo, W, dg, ks, er)[0] if len(secim[k]) >= 20 else np.nan
    return L


def altut(ser, ad="T0"):
    """Hisse başına tam pay (4 porsiyon = o hissenin bütün payı), aynı anda tek işlem, bileşik."""
    W, dg, ks, er = CIKIS[ad]; out = []
    for s in ser:
        a = 49; eq = np.ones(s.n); v = 1.0; bos = a; tutma = 0; n = 0; atla = 0
        for r in s.L:
            e = r["e"]
            if e < bos: atla += 1; continue
            iz = np.zeros(s.n); R, y, son, acik, _ = cik(s.o, s.h, s.l, s.c, e, r["S"], r["D"], r["T"], W, dg, ks, er, iz)
            if acik: iz[-1] = y
            eq[bos:e + 1] = v; eq[e + 1:] = v * (1 + iz[e + 1:]); v *= 1 + y; bos = son; tutma += son - e; n += 1
        eq[bos:] = v if bos < s.n - 1 or not n else eq[bos:]
        x = eq[a:]; b = s.c[a:] / s.c[a]; yil = (s.b.t.iloc[-1] - s.b.t[a]).days / 365.25
        dd = lambda z: 100 * (z / np.maximum.accumulate(z) - 1).min()
        out.append(dict(periyot=s.tf, hisse=s.sym, yil=yil, islem=n, atlanan=atla, piyasada=100 * tutma / (s.n - 1 - a), sistem_yillik=100 * (x[-1] ** (1 / yil) - 1),
                        altut_yillik=100 * (b[-1] ** (1 / yil) - 1), sistem_dusus=dd(x), altut_dusus=dd(b), sistem_kat=x[-1], altut_kat=b[-1]))
    return pd.DataFrame(out)


def ozet(F, ad, r=None):
    R = F[f"{ad}_R"]; g = F.kume; f, t, *_ = dt.fark(R, F[f"{ad}_rR"] if r is None else F[r], g)
    return dict(n=len(F), R=R.mean(), R_med=R.median(), kazanan=100 * (R > 0).mean(), yuzde=F[f"{ad}_y"].mean(), rasR=(F[f"{ad}_rR"] if r is None else F[r]).mean(), fark=f, t=t,
                en_kotu=R.min(), en_iyi5_pay=np.sort(R)[-5:].sum(), toplamR=R.sum(), acik=int(F[f"{ad}_acik"].sum()), bar=(F[f"{ad}_son"] - F.e).median())

def main():
    a = argparse.ArgumentParser(); a.add_argument("--saatlik", default="../Veri-Dosyasi/ohlcv_1h"); a.add_argument("--teknik", required=True)
    k = a.parse_args(); c = os.path.dirname(os.path.abspath(__file__)); S = dt.yukle(k.saatlik, k.teknik)
    endeks = {"ABD": dt._j(f"{k.teknik}/ohlcv_AMEX_SPY_1D.json"), "BIST": dt._j(f"{k.teknik}/ohlcv_BIST_XU100_1D.json")}
    out, kar, al, hep = [], [], [], []
    for tf in dt.TFS:
        ser = [dt.Seri(x, tf, b) for (x, t), b in sorted(S.items()) if t == tf]
        for s in ser: s.fe, s.fw = filtreler(s, S, endeks); s.L = uygula(s, islemler(s))
        F = pd.DataFrame([r for s in ser for r in s.L]); hep.append(F)
        G = pd.DataFrame([r for s in ser for r in uygula(s, islemler(s, 100))])
        for ynm, y in (("tum", None), ("ilk60", 0), ("son40", 1)):
            Y = F if y is None else F[F.yari == y]
            for ad in CIKIS:
                out.append(dict(tf=tf, donem=ynm, secenek=ad, **ozet(Y, ad)))
                if ad != "T0":
                    f, t, n, _ = dt.fark(Y[f"{ad}_R"], Y.T0_R, Y.kume); kar.append(dict(tf=tf, donem=ynm, secenek=ad, n=n, fark=f, t=t, tur="eşli T0 farkı"))
            for ad in FILTRE:
                P, Q = Y[Y[ad] == 1], Y[Y[ad] == 0]
                if len(P): out.append(dict(tf=tf, donem=ynm, secenek=ad, **ozet(P, "T0", f"rR_{ad}" if ad in ("f_endeks", "f_haftalik") else None)))
                kar.append(dict(tf=tf, donem=ynm, secenek=ad, n=len(P), n_elenen=len(Q), **ikigrup(P, Q), tur="geçen - elenen"))
            Z = G if y is None else G[G.yari == y]
            if len(Z): out.append(dict(tf=tf, donem=ynm, secenek="N100", **ozet(Z, "T0")))
            P, Q = Y[Y.derin >= 100], Y[Y.derin < 100]; kar.append(dict(tf=tf, donem=ynm, secenek="N100", n=len(P), n_elenen=len(Q), **ikigrup(P, Q), tur="geçen - elenen"))
        for ad in ("T0",): al.append(altut(ser, ad))
    pd.DataFrame(out).round(3).to_csv(f"{c}/sistem_sonuclar.csv", index=False); pd.DataFrame(kar).round(3).to_csv(f"{c}/sistem_karsilastirma.csv", index=False)
    pd.concat(al).round(2).to_csv(f"{c}/sistem_altut.csv", index=False)
    H = pd.concat(hep); H["hedef_1.00"] = [t[2] for t in H["T"]]; H["zaman"] = H.zaman.dt.strftime("%Y-%m-%d %H:%M"); H["donem"] = H.yari.map({0: "ilk60", 1: "son40"})
    H[["tf", "sym", "donem", "zaman", "E", "S", "D", "P1", "hedef_1.00", "ko", "f_endeks", "f_haftalik", "f_ko2", "derin", "T0_hl", "T0_acik", "T0_y", "T0_rR"] + [f"{a}_R" for a in CIKIS]].round(4).to_csv(f"{c}/sistem_islemler.csv", index=False)

def ikigrup(P, Q):
    """Geçen - elenen ortalama R farkı; pazar×çeyrek kümeli regresyon t'si."""
    if len(P) < 2 or len(Q) < 2: return dict(fark=np.nan, t=np.nan)
    f = P.T0_R.mean() - Q.T0_R.mean()
    e = pd.concat([pd.DataFrame(dict(u=(P.T0_R - P.T0_R.mean()) / len(P), g=P.kume)), pd.DataFrame(dict(u=-(Q.T0_R - Q.T0_R.mean()) / len(Q), g=Q.kume))]).groupby("g").u.sum()
    G = len(e); se = np.sqrt((e ** 2).sum() * G / (G - 1)) if G > 2 else np.nan
    return dict(fark=f, t=f / se if se else np.nan)

if __name__ == "__main__":
    main()
