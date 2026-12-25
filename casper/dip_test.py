#!/usr/bin/env python3
"""Casper - "dip" tanımı testi (yalnız araştırma; reponun bağlayıcı kurallarına dokunmaz).

  python3 casper/dip_test.py --saatlik ../Veri-Dosyasi/ohlcv_1h --teknik <teknik-data klasörü> [--tam-gecmis]

Tanımlar README.md'de. Bütün kurallar yalnız o ana kadar kapanmış barları kullanır;
aynı barda iki olay varsa kötü olanın önce olduğu varsayılır.
"""
import argparse, json, os, sys, zlib
import numpy as np, pandas as pd
try:
    from numba import njit
except ImportError:                       # numba yoksa da çalışır, yalnız çok yavaş
    def njit(*a, **k):
        return a[0] if a and callable(a[0]) else (lambda f: f)

BIST = ["BIENY", "MIATK", "SASA", "SMRTG", "THYAO"]
US = {"RKLB": "NASDAQ", "SGML": "NASDAQ", "UAMY": "NYSE"}
US_YENI = ["CRWV", "WYFI"]
TFS = ["1W", "1D", "4h", "1h"]
NS = [20, 50, 100, 200]
CONFS = ["yok", "kapanis1", "kapanis2", "kapanis3", "yapi1", "yapi2", "yapi3"]
PRIORS = [0, 5, 10]
HS = [20, 50, 100]
VARSAYILAN = (50, "yapi2", 0)            # sonuçlara bakmadan sabitlenen başlangıç tanımı
PULL, COST, WARM, NRAND = 0.236, 0.002, 50, 300
HEDEF = ["0.618", "0.786", "1.00", "1.00@0.236"]
KAT = np.array([0.618 / 0.382, 0.786 / 0.382, 1 / 0.382, 1 / 0.236])
KOTU_BAS = {("RKLB", "1D"): "2021-08-25", ("SGML", "1D"): "2021-09-13"}   # SPAC kabuğu / Nasdaq öncesi seyrek işlem


# ---------------------------------------------------------------- veri
def _j(p):
    b = pd.DataFrame(json.load(open(p))["bars"])
    b["t"] = pd.to_datetime(b.t, unit="s", utc=True)
    return b[["t", "o", "h", "l", "c"]]

def _csv(p):
    b = pd.read_csv(p); b["t"] = pd.to_datetime(b.t, utc=True)
    return b[["t", "o", "h", "l", "c"]]

def topla(b, key):
    g = b.groupby(key, sort=True)
    return g.agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)

def gunluk(b, tz):
    return topla(b, b.t.dt.tz_convert(tz).dt.strftime("%Y-%m-%d").to_numpy())

def haftalik(d, tz):
    """Pazartesi başlangıçlı hafta. Son hafta cuma kapanışını içermiyorsa atılır."""
    g = d.t.dt.tz_convert(tz).dt.tz_localize(None).dt.normalize()
    pzt = g - pd.to_timedelta(g.dt.weekday, unit="D")
    w = topla(d, pzt.to_numpy())
    return w.iloc[:-1].reset_index(drop=True) if g.iloc[-1].weekday() < 4 else w

def yukle(saatlik, teknik, tam=False):
    S = {}
    for s in BIST:
        h = _csv(f"{saatlik}/{s}_1h.csv")
        gun = h.t.dt.tz_convert("Europe/Istanbul").dt.strftime("%Y-%m-%d")
        S[s, "1h"] = h[gun < "2026-12-10"].reset_index(drop=True)      # son gün yarım
        S[s, "4h"] = _j(f"{teknik}/ohlcv_BIST_{s}_4h.json")
        S[s, "1D"] = gunluk(S[s, "4h"], "Europe/Istanbul")
    for s in list(US) + US_YENI:
        S[s, "1h"] = _csv(f"{saatlik}/{s}_1h.csv")
        S[s, "1D"] = _j(f"{teknik}/ohlcv_{US[s]}_{s}_1D.json") if s in US else gunluk(S[s, "1h"], "America/New_York")
    for (s, tf), b in list(S.items()):
        if not tam and (s, tf) in KOTU_BAS:
            S[s, tf] = b[b.t >= pd.Timestamp(KOTU_BAS[s, tf], tz="UTC")].reset_index(drop=True)
        if tf == "1D":
            S[s, "1W"] = haftalik(S[s, tf], "Europe/Istanbul" if s in BIST else "America/New_York")
    for b in S.values():
        assert b.t.is_monotonic_increasing and b.t.is_unique
    return S


# ---------------------------------------------------------------- hesap
@njit(cache=True)
def wilder(h, l, c, n):
    a = np.empty(len(c)); a[0] = h[0] - l[0]
    for i in range(1, len(c)):
        tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        a[i] = a[i - 1] + (tr - a[i - 1]) / min(i + 1, n)
    return a

@njit(cache=True)
def bul(h, l, c, atr, N, tip, k, X, PULL=PULL):
    """Tek geçişli durum makinesi. tip: 0 onay yok, 1 kapanış D+k*ATR, 2 yapısal (P1+L1, k*ATR ralli).
    Çıktı satırı: D, onay, P1, donma(P1/L1 oluştu), giriş_kapanış, L1_kapanış, giriş_içi, L1_içi, durum
    durum: 0 açık, 1 giriş, 2 D kırıldı, 3 yeni N-dip yerini aldı."""
    out = []; n = len(c)
    d = -1; q = p = fz = ec = ei = -1; H = pl = sc = si = 0.0
    kilit = False; kl = 0.0; ka = 0.0          # 'onay yok': aynı düşüşte tek olay
    for j in range(max(N, WARM) - 1, n):
        # 1) bar içi giriş, D kırılımından önce gerçekleşmiş sayılır (kötü sıra: gir, sonra stop)
        if d >= 0 and fz >= 0 and ei < 0 and ec < 0 and h[j] > H:
            ei = j; si = pl
        lo = l[j - N + 1:j].min(); hi = h[j - N + 1:j].max()
        yeni = l[j] <= lo and hi - l[j] >= X * atr[j]
        if kilit:
            if l[j] <= kl: kl = l[j]; ka = atr[j]
            elif c[j] >= kl + ka: kilit = False
            yeni = False
        kir = d >= 0 and l[j] <= l[d]
        if kir or yeni:
            if d >= 0 and q >= 0:
                out.append((d, q, p, fz, ec, sc, ei, si, 1 if ec >= 0 else (2 if kir else 3)))
            d = -1
        if yeni:
            d = j; q = j if tip == 0 else -1; p = fz = ec = ei = -1; H = pl = -1.0; sc = si = np.nan
            if tip == 0: kilit = True; kl = l[j]; ka = atr[j]
            continue
        if d < 0 or ec >= 0: continue
        D = l[d]; A = atr[d]
        if tip == 1 and q < 0 and c[j] >= D + k * A: q = j
        if fz < 0:
            if h[j] > H: H = h[j]; p = j; pl = np.inf
            else:
                pl = min(pl, l[j])
                if H - D >= k * A and pl <= H - PULL * (H - D) and (tip == 2 or q >= 0):
                    fz = j
                    if tip == 2: q = j
        else:
            pl = min(pl, l[j])
            if c[j] > H: ec = j; sc = pl
    if d >= 0 and q >= 0: out.append((d, q, p, fz, ec, sc, ei, si, 1 if ec >= 0 else 0))
    return out

@njit(cache=True)
def yuru(o, h, l, s0, E, S, T, ayni, res, R):
    """E'den girişten sonra her hedef için: res 1 hedef, 0 stop, nan açık/geçersiz. ayni: giriş barı da sayılır."""
    n = len(o); K = len(T); r = E - S; m = COST * E / r; kalan = 0
    for k in range(K):
        res[k] = np.nan; R[k] = np.nan
        if T[k] > E: kalan += 1
    for j in range(s0, n):
        ilk = ayni and j == s0
        if kalan == 0: return
        for k in range(K):                                      # açılış boşluğu hedefin üstünde
            if T[k] > E and np.isnan(res[k]) and not ilk and o[j] >= T[k]:
                res[k] = 1; R[k] = (o[j] - E) / r - m; kalan -= 1
        if l[j] <= S:
            f = S if ilk else min(o[j], S)
            for k in range(K):
                if T[k] > E and np.isnan(res[k]): res[k] = 0; R[k] = (f - E) / r - m
            return
        for k in range(K):
            if T[k] > E and np.isnan(res[k]) and h[j] >= T[k]:
                res[k] = 1; R[k] = (T[k] - E) / r - m; kalan -= 1

@njit(cache=True)
def rastgele(o, h, l, c, atr, bars, ds, dt):
    """Aynı ATR uzaklıklı stop ve hedefle rastgele bar kapanışından giriş: hedef oranı ve ortalama R."""
    K = len(dt); a = np.zeros(K); b = np.zeros(K); m = np.zeros(K); res = np.empty(K); R = np.empty(K)
    for r in bars:
        S = c[r] - ds * atr[r]
        if S <= 0: continue
        yuru(o, h, l, r + 1, c[r], S, c[r] + dt * atr[r], False, res, R)
        for k in range(K):
            if not np.isnan(res[k]): a[k] += res[k]; b[k] += R[k]; m[k] += 1
    for k in range(K):
        if m[k] == 0: a[k] = np.nan; b[k] = np.nan
        else: a[k] /= m[k]; b[k] /= m[k]
    return a, b


class Seri:
    def __init__(s, sym, tf, b):
        s.sym, s.tf, s.b = sym, tf, b
        s.o, s.h, s.l, s.c = (b[k].to_numpy(float) for k in "ohlc")
        s.n = len(b); s.atr = wilder(s.h, s.l, s.c, 14)
        s.oran = np.log(np.maximum(s.atr, 1e-12) / np.maximum(wilder(s.h, s.l, s.c, 100), 1e-12))
        s.kes = int(s.n * 0.6); s.pazar = "BIST" if sym in BIST else "ABD"
        yil = b.t.dt.year.to_numpy(); s.kume = [f"{s.pazar}{y}Q{q}" for y, q in zip(yil, b.t.dt.quarter)]
        s.fmin = {H: np.array([s.l[i + 1:i + 1 + H].min() if i + H < s.n else np.nan for i in range(s.n)]) for H in HS}
        # her bar için: kaç bardır bundan düşük/eşit dip yok
        s.derin = np.zeros(s.n, int)
        for i in range(s.n):
            j = i - 1
            while j >= 0 and s.l[j] >= s.l[i]: j -= 1
            s.derin[i] = i - j if j >= 0 else 10 ** 6      # 10**6: veri başından beri en düşük
        s.cache = {}

    def yari(s, i): return 0 if i < s.kes else 1

    def havuz(s, y, H=0):
        a, b = (WARM - 1, s.kes) if y == 0 else (max(s.kes, WARM - 1), s.n)
        return np.arange(a, min(b, s.n - max(H, 1)))

    def tutma_taban(s, i, D):
        """Onay barıyla aynı ATR uzaklığı için taban: aynı yarıdaki bütün barlar + oynaklığı benzer %20."""
        a = (s.c[i] - D) / s.atr[i]; out = []
        for H in HS:
            v = s.havuz(s.yari(i), H)
            if i + H >= s.n or len(v) < 20: out += [np.nan] * 3; continue
            ok = s.fmin[H][v] > s.c[v] - a * s.atr[v]
            yakin = np.argsort(np.abs(s.oran[v] - s.oran[i]), kind="stable")[:max(20, len(v) // 5)]
            out += [float(s.fmin[H][i] > D), ok.mean(), ok[yakin].mean()]
        return out

    def islem(s, e, E, S, D, P1, ayni):
        key = (e, E, S, D, P1, ayni)
        if key in s.cache: return s.cache[key]
        T = D + (P1 - D) * KAT; res = np.empty(4); R = np.empty(4)
        yuru(s.o, s.h, s.l, e if ayni else e + 1, E, S, T, ayni, res, R)
        a = s.atr[e - 1 if ayni else e]; v = s.havuz(s.yari(e)); y = [np.full(4, np.nan)] * 4
        if len(v) >= 20:
            g = np.random.default_rng(zlib.crc32(f"{s.sym}{s.tf}{e}{ayni}".encode()))
            yakin = v[np.argsort(np.abs(s.oran[v] - s.oran[e]), kind="stable")[:max(20, len(v) // 5)]]
            y = []
            for w in (v, yakin):
                w = w if len(w) <= NRAND else g.choice(w, NRAND, replace=False)
                y += rastgele(s.o, s.h, s.l, s.c, s.atr, w, (E - S) / a, (T - E) / a)
        gec = T <= E; surukl = np.where(gec, np.nan, (E - S) / (T - S))
        s.cache[key] = r = (res, R, surukl, *y, gec)
        return r


def olaylar(s, N, conf, X):
    tip = 0 if conf == "yok" else (1 if conf.startswith("kap") else 2); k = 0.0 if tip == 0 else float(conf[-1])
    rows = []
    for d, q, p, fz, ec, sc, ei, si, dur in bul(s.h, s.l, s.c, s.atr, N, tip, k, float(X)):
        D = s.l[d]
        r = dict(sym=s.sym, pazar=s.pazar, tf=s.tf, d=d, q=q, yari=s.yari(q), kume=s.kume[q], D=D,
                 bekle_atr=(s.c[q] - D) / s.atr[d], bekle_yuzde=100 * (s.c[q] / D - 1), bekle_bar=q - d,
                 derin=s.derin[d], durum=dur, p=p, fz=fz, P1=s.h[p] if fz >= 0 else np.nan,
                 ec=ec, sc=sc, ei=ei, si=si)
        t = s.tutma_taban(q, D)
        for i, H in enumerate(HS): r[f"tut{H}"], r[f"tab{H}"], r[f"tabv{H}"] = t[3 * i:3 * i + 3]
        for ad, e, S, ayni in (("k", ec, sc, False), ("i", ei, si, True)):
            if e < 0: continue
            E = max(s.o[e], r["P1"]) if ayni else s.c[e]
            res, R, su, a, b, av, bv, gec = s.islem(e, E, S, D, r["P1"], ayni)
            r[f"{ad}_E"] = E; r[f"{ad}_yari"] = s.yari(e); r[f"{ad}_kume"] = s.kume[e]
            r[f"{ad}_risk_atr"] = (E - S) / s.atr[e - 1 if ayni else e]
            for h in range(4):
                z = f"{ad}{h}_"
                r[z + "vur"], r[z + "R"], r[z + "sur"], r[z + "ras"], r[z + "rasR"], r[z + "rasv"], r[z + "rasvR"], r[z + "gec"] = \
                    res[h], R[h], su[h], a[h], b[h], av[h], bv[h], float(gec[h])
        rows.append(r)
    return rows


def fark(x, y, g):
    """Ortalama (x-y), pazar×çeyrek kümeli standart hata ile t; ayrıca n ve küme sayısı."""
    x, y = np.asarray(x, float), np.asarray(y, float); m = ~(np.isnan(x) | np.isnan(y)); n = int(m.sum())
    if n < 2: return np.nan, np.nan, n, 0
    z = x[m] - y[m]; o = z.mean(); _, ix = np.unique(np.asarray(g, str)[m], return_inverse=True); G = ix.max() + 1
    if G < 3: return o, np.nan, n, G
    se = np.sqrt((np.bincount(ix, z - o) ** 2).sum() * G / (G - 1)) / n
    return o, (o / se if se > 0 else np.nan), n, G


def ozet(E, yil):
    r = dict(n=len(E), dip_yil=len(E) / yil if yil else np.nan)
    if not len(E): return r
    for H in HS:
        m = E[f"tut{H}"].notna() & E[f"tab{H}"].notna(); r[f"n{H}"] = int(m.sum()); r[f"eksik{H}"] = int((~m).sum())
        r[f"tut{H}"] = E.loc[m, f"tut{H}"].mean(); r[f"taban{H}"] = E.loc[m, f"tab{H}"].mean()
        r[f"fark{H}"], r[f"t{H}"], _, r[f"kume{H}"] = fark(E[f"tut{H}"], E[f"tab{H}"], E.kume)
        r[f"farkoyn{H}"], r[f"toyn{H}"], *_ = fark(E[f"tut{H}"], E[f"tabv{H}"], E.kume)
    for a in ("bekle_atr", "bekle_yuzde", "bekle_bar"): r[a] = E[a].median()
    r["yapi_n"] = int((E.fz >= 0).sum())
    return r

def ozet_giris(E, ad):
    r = {}
    if f"{ad}_E" not in E: return {f"{ad}_giris": 0}
    E = E[E[f"{ad}_E"].notna()]; r[f"{ad}_giris"] = len(E)
    if not len(E): return r
    r[f"{ad}_risk_atr"] = E[f"{ad}_risk_atr"].median()
    for h, isim in enumerate(HEDEF):
        z = f"{ad}{h}_"; m = E[z + "vur"].notna() & E[z + "ras"].notna(); F = E[m]; y = f"{ad}_{isim}_"
        r[y + "n"] = len(F); r[y + "gecilmis"] = int(E[z + "gec"].sum()); r[y + "acik"] = len(E) - int(E[z + "vur"].notna().sum()) - r[y + "gecilmis"]
        if not len(F): continue
        r[y + "oran"], r[y + "surukl"], r[y + "ras"], r[y + "R"], r[y + "rasR"] = (F[z + k].mean() for k in ("vur", "sur", "ras", "R", "rasR"))
        g = F[f"{ad}_kume"]
        for nm, x, t in (("surukl", "vur", "sur"), ("ras", "vur", "ras"), ("rasoyn", "vur", "rasv"), ("Rras", "R", "rasR"), ("Rrasoyn", "R", "rasvR")):
            r[y + "fark_" + nm], r[y + "t_" + nm], *_ = fark(F[z + x], F[z + t], g)
        r[y + "tR"] = fark(F[z + "R"], np.zeros(len(F)), g)[1]
    return r


def yillar(ser, N, y=None):
    """Tanımın çalışabildiği toplam hisse-yıl."""
    t = 0.0
    for s in ser:
        a, b = max(N, WARM) - 1, s.n - 1
        if y == 0: b = min(b, s.kes - 1)
        if y == 1: a = max(a, s.kes)
        if b > a: t += (s.b.t[b] - s.b.t[a]).total_seconds() / 86400 / 365.25
    return t

def izgara(S, tfs=TFS, ns=NS, confs=CONFS, priors=PRIORS):
    ser = {tf: [Seri(sy, tf, b) for (sy, t), b in sorted(S.items()) if t == tf] for tf in tfs}
    out, ev, kucuk = [], {}, []
    for tf in tfs:
        for N in ns:
            for conf in confs:
                for X in priors:
                    E = pd.DataFrame([r for s in ser[tf] for r in olaylar(s, N, conf, X)])
                    if not len(E): continue
                    ev[tf, N, conf, X] = E
                    for pz in ("hepsi", "BIST", "ABD"):
                        F = E if pz == "hepsi" else E[E.pazar == pz]; sr = [s for s in ser[tf] if pz in ("hepsi", s.pazar)]
                        if not len(F): continue
                        for ynm, y in (("tum", None), ("ilk60", 0), ("son40", 1)):
                            r = dict(tf=tf, N=N, onay=conf, dusus_atr=X, pazar=pz, donem=ynm)
                            r.update(ozet(F if y is None else F[F.yari == y], yillar(sr, N, y)))
                            for ad in "ki":
                                if f"{ad}_yari" in F: r.update(ozet_giris(F if y is None else F[F[f"{ad}_yari"] == y], ad))
                            out.append(r)
                    # yalnız küçük N'in bulduğu dipler (D, büyük N için N-bar dibi değil)
                    i = ns.index(N)
                    if i + 1 < len(ns):
                        B = ns[i + 1]; yeter = E.d >= B - 1
                        for nm, F in ((f"yalniz_N{N}", E[yeter & (E.derin < B)]), (f"N{B}_de_de", E[yeter & (E.derin >= B)])):
                            for ynm, y in (("tum", None), ("ilk60", 0), ("son40", 1)):
                                r = dict(tf=tf, N=N, buyuk_N=B, grup=nm, onay=conf, dusus_atr=X, donem=ynm)
                                G = F if y is None else F[F.yari == y]
                                r.update(ozet(G, np.nan))
                                if "k_yari" in F: r.update(ozet_giris(F if y is None else F[F.k_yari == y], "k"))
                                kucuk.append(r)
        print(tf, "bitti", file=sys.stderr, flush=True)
    return pd.DataFrame(out), pd.DataFrame(kucuk), ev, ser


def olay_csv(ev, ser, tanim):
    """Önerilen tanımın okunur olay listesi."""
    L = []
    for tf, (N, conf, X) in tanim.items():
        E = ev.get((tf, N, conf, X)); T = {s.sym: s.b.t for s in ser[tf]}
        if E is None: continue
        for r in E.to_dict("records"):
            z = lambda i: T[r["sym"]][int(i)].strftime("%Y-%m-%d %H:%M") if i >= 0 else ""
            f = lambda v: "" if v is None or pd.isna(v) else round(float(v), 4)
            S = lambda k: {1.0: "hedef", 0.0: "stop"}.get(r.get(k), "")
            vk = r["ec"] >= 0; vi = r["ei"] >= 0
            L.append({"periyot": tf, "hisse": r["sym"], "N": N, "onay": conf, "donem": ["ilk60", "son40"][r["yari"]],
                "D_zaman_utc": z(r["d"]), "D": f(r["D"]), "P1_zaman_utc": z(r["p"]), "P1": f(r["P1"]), "onay_zaman_utc": z(r["q"]),
                "bekleme_atr": f(r["bekle_atr"]), "bekleme_yuzde": f(r["bekle_yuzde"]), "dip_kac_bardir_en_dusuk": "veri_basi" if r["derin"] == 10 ** 6 else r["derin"],
                "tuttu20": f(r["tut20"]), "tuttu50": f(r["tut50"]), "tuttu100": f(r["tut100"]),
                "durum": ["acik", "giris", "D_kirildi", "yeni_dip"][r["durum"]],
                "giris_kapanis_zaman_utc": z(r["ec"]), "giris_kapanis": f(r.get("k_E")) if vk else "", "stop_L1": f(r["sc"]) if vk else "",
                **{f"sonuc_{h}": (("gecilmis" if r.get(f"k{i}_gec") else S(f"k{i}_vur") or "acik") if vk else "") for i, h in enumerate(HEDEF)},
                "R_1.00": f(r.get("k2_R")) if vk else "",
                "giris_bar_ici_zaman_utc": z(r["ei"]), "giris_bar_ici": f(r.get("i_E")) if vi else "", "stop_bar_ici": f(r["si"]) if vi else "",
                "sonuc_bar_ici_1.00": (S("i2_vur") or "acik") if vi else "", "R_bar_ici_1.00": f(r.get("i2_R")) if vi else ""})
    return pd.DataFrame(L)


def main():
    a = argparse.ArgumentParser(); a.add_argument("--saatlik", default="../Veri-Dosyasi/ohlcv_1h"); a.add_argument("--teknik", required=True)
    a.add_argument("--cikti", default=os.path.dirname(os.path.abspath(__file__))); a.add_argument("--tam-gecmis", action="store_true")
    k = a.parse_args()
    out, kucuk, ev, ser = izgara(yukle(k.saatlik, k.teknik, k.tam_gecmis))
    out.round(3).to_csv(f"{k.cikti}/sonuclar.csv", index=False)
    kucuk.round(3).to_csv(f"{k.cikti}/sonuclar_yalniz_kucuk_N.csv", index=False)
    olay_csv(ev, ser, {tf: VARSAYILAN for tf in TFS}).to_csv(f"{k.cikti}/olaylar.csv", index=False)
    print("tanım sayısı (periyot×N×onay×düşüş):", len(TFS) * len(NS) * len(CONFS) * len(PRIORS), "| olay satırı:", sum(map(len, ev.values())))

if __name__ == "__main__":
    main()
