#!/usr/bin/env python3
"""Casper taraması: BIST100 + S&P 500 + izlenen 10 hisse; haftalık, günlük, 4 saat, 1 saat. Banka ve alkol yok.
  python3 casper/tarama.py <çalışma klasörü> [--indirme]     -> casper/tarama/son.md, son.csv
Yalnız tamamlanmış barlar. İzleme amaçlıdır; botun kurallarına, planına ve alarmlarına dokunmaz."""
import os, sys
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
import dip_test as dt, genis_veri as gv, stop_net as sn, v3

BURA = os.path.dirname(os.path.abspath(__file__)); TZ = {"BIST": "Europe/Istanbul", "ABD": "America/New_York"}; KAPANIS = {"BIST": 18 * 60 + 10, "ABD": 16 * 60}
IZLE = [("BIST", s) for s in dt.BIST] + [("ABD", s) for s in list(dt.US) + dt.US_YENI]; GECIKME = pd.Timedelta(minutes=20); CEKILME = .382      # Yahoo gecikmesi
TAZE = {"1W": 1, "1D": 2, "4h": 2, "1h": 3}                                                                                    # kaç bar öncesine kadar "yeni giriş"
AD = {"1W": "Haftalık", "1D": "Günlük", "4h": "4 saat", "1h": "1 saat"}; UADI = {"1W": "aylık", "1D": "haftalık", "4h": "4 saatlik", "1h": "1 saatlik"}
PUAN = {"1W": [("52h zirveye yakın", lambda r: r["zirve"] > .866), ("güçlü ilk yükseliş (≥3 ATR)", lambda r: r["ralli"] > 2.957)],     # PLAN5: geliştirmede t>=2, doğrulamada aynı yön
        "1D": [("derin geri çekilme (≥%50)", lambda r: r["sig"] <= -.5), ("1.00 yakın (K/R ≤2,3)", lambda r: r["ko"] <= 2.315), ("güçlü kapanış", lambda r: r["guc"] > .854)]}

def liste():
    U = gv.uyeler(); U = U[U.neden_disarida != "banka/alkol"]; return list(dict.fromkeys(IZLE + list(zip(U.pazar, U.sym))))

def tamam(b, pazar, tf, simdi):
    """Kapanmamış son bar(lar)ı at. simdi: borsanın yerel saati."""
    g = b.t.dt.normalize(); kap = pd.Timedelta(minutes=KAPANIS[pazar])
    son = {"1W": g + pd.Timedelta(days=4) + kap, "1D": g + kap}.get(tf)
    if son is None: son = np.minimum(b.t + pd.Timedelta(hours=4 if tf == "4h" else 1), g + kap)
    return b[(son + GECIKME <= simdi).to_numpy()].reset_index(drop=True)

def dort(y):
    """BIST 4 saat: 09:00, 13:00, 17:00 (TradingView ile aynı)."""
    k = y.t.dt.normalize() + pd.to_timedelta(9 + ((y.t.dt.hour - 9).clip(lower=0) // 4) * 4, unit="h"); return y.groupby(k).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).rename_axis("t").reset_index()

def seriler(a):
    pazar, sym, gd, sd, simdi = a; f = f"{pazar}_{sym.replace('/', '-')}.csv"; L = []
    if not os.path.exists(f"{gd}/{f}"): return L
    d = v3.oku(f"{gd}/{f}")[2]; h = v3.oku(f"{sd}/{f}")[2] if os.path.exists(f"{sd}/{f}") else None
    if h is not None and len(h):                                                                          # günlük dosyada eksik kalan son günler saatlikten tamamlanır
        e = v3.topla(h[h.t.dt.normalize() > d.t.iloc[-1]], "1D") if len(d) else h[:0]; d = pd.concat([d, e], ignore_index=True)
    P = v3.kes(tamam(d, pazar, "1D", simdi), pazar)
    if not P: return L
    x = P[-1]
    f30 = f"{sd}30/{f}"
    if pazar == "BIST":                                                                                  # Yahoo saatliği 09:30'da başlar; TradingView tam saatte, açılış/kapanış seansı ayrı bar -> 30 dk'dan hizala
        h = v3.oku(f30, seans=True)[2] if os.path.exists(f30) else None
        if h is not None and len(h): h = h.groupby(h.t.dt.floor("h")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).rename_axis("t").reset_index()
    if h is not None and len(h): y = v3.kes(h, pazar)[-1]; y = y[y.t >= x.t.iloc[0]].reset_index(drop=True)
    for tf in v3.TFS:
        if tf in ("4h", "1h") and h is None: continue
        b = tamam(dort(y) if tf == "4h" and pazar == "BIST" else v3.topla(x if tf in ("1W", "1D") else y, tf), pazar, tf, simdi)
        if len(b) >= 60: s = v3.seri(sym, pazar, tf, b, x); s.son = b.t.iloc[-1]; s.hs[-1] = ust_bitti(s.son, tf); L.append(s)
    return L

def ust_bitti(t, tf):
    """t, üst periyodunun (haftanın, ayın) son barı mı? Tatille kısalan haftada bilinemez, sonraki barda anlaşılır."""
    n = pd.Series([t, t + pd.Timedelta(days=7 if tf == "1W" else 3 if t.weekday() == 4 else 1)]); u = v3.anahtar(n, v3.UST[tf]); return tf in ("1W", "1D") and bool(u[0] != u[1])

def tekrar(h, l, c, atr, N, d, p, e, S, X=0.0, k=2.0):
    """Kırılım başarısız olur (ilk stop altında kapanış) ama dip kırılmazsa aynı dip yeni tepeyle yeniden kurulum sayılır.
    e'deki ilk girişten sonrasını yürütür. Çıktı: girişler [(p, e, S)] ve son durum (p, giriş barı ya da -1, S, kurulum hazır mı)."""
    n = len(c); D = l[d]; G = [(p, e, S)]; H = h[p]; bitti = fz = True
    if e >= n - 1: return G, (p, e, S, True)
    y = np.lib.stride_tricks.sliding_window_view; a = e + 1; lo = y(l, N - 1)[a - N + 1:n - N + 1].min(1); hi = y(h, N - 1)[a - N + 1:n - N + 1].max(1); yeni = (l[a:] <= lo) & (hi - l[a:] >= X * atr[a:])
    mp = d + 1 + int(np.argmax(h[d + 1:a])); ml = l[mp + 1:a].min(initial=np.inf)
    for j in range(a, n):
        if l[j] <= D or yeni[j - a]: break
        if h[j] > h[mp]: mp = j; ml = np.inf
        else: ml = min(ml, l[j])
        if bitti:
            if c[j] < S: p, H, S, bitti, e = mp, h[mp], ml, False, -1; fz = ml <= H - CEKILME * (H - D)
        elif not fz:
            if h[j] > H: H = h[j]; p = j; S = np.inf
            else: S = min(S, l[j]); fz = H - D >= k * atr[d] and S <= H - CEKILME * (H - D)
        else:
            S = min(S, l[j])
            if c[j] > H: bitti = True; e = j; G.append((p, e, S))
    else: return G, (p, e, S, fz)
    return G, (p, e, S, fz and e >= 0)

def acik_plan(s, O):
    """Göstergenin izlediği plan: açık plan varken yeni kırılım yeni plan açmaz. O: dt.bul çıktısı. Döner: son barda açık planın (giriş barı, giriş, güncel stop, 1.00 görüldü mü) ya da None."""
    G = []
    for d, _, p, _, e, S, *_ in O:
        if e >= 0: G += [(b, s.h[t], S2, s.l[d]) for t, b, S2 in tekrar(s.h, s.l, s.c, s.atr, 50, d, p, e, S)[0]]
    ua = sn.ust_atr(s); ust = s.tf in ("1W", "1D"); bos = 0; n = s.n - 1
    for e, H, S, D in sorted(G):
        if e < bos: continue
        iz = np.empty(s.n - e); _, j, hed = sn.cik(s.o, s.h, s.l, s.c, s.hs, s.atr, ua, e, S, D + (H - D) / .382, ust, iz)
        if j == n and not (e < n and s.c[n] < iz[-1] and (not (ust and hed) or s.hs[n])): return e, H, iz[-1], hed
        bos = j
    return None

def durumlar(Z):
    L = []; sonbar = Z.gun[-1]
    for i, s in enumerate(Z.P):
        O = dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0, CEKILME); n = s.n - 1
        if not O or (sonbar - s.gun[-1]) > np.timedelta64({"1W": 8, "1D": 4}.get(s.tf, 4), "D"): continue                       # verisi eski kalmış hisse
        d, q, p, fz, e, S, ei, si, dur = O[-1]
        if dur == 1:
            p, e, S, hazir = tekrar(s.h, s.l, s.c, s.atr, 50, d, p, e, S)[1]
            if not hazir: continue
            dur = 1 if e >= 0 else 0
        D, P1 = s.l[d], s.h[p] if p >= 0 else np.nan; f = s.c[n]
        if dur == 0 and fz >= 0: dr, g, S = "Kırılım bekliyor", n, s.l[p + 1:].min(); giris = P1
        elif dur == 1 and n - e < TAZE[s.tf] and s.c[e:].min() >= S: dr, g = "Yeni giriş", e; giris = P1          # giriş kırılan tepedir, kapanış onu kaydırmaz
        else: continue
        F = v3.ozellikler(Z, i, d, p, g, S); B = lambda x: D + (P1 - D) * x / .382
        if dr != "Yeni giriş": F["ko"] = (B(1) - P1) / (P1 - S); F["guc"] = np.nan; F["zirve"] = P1 / s.zir[n] if s.zir[n] > 0 else np.nan
        elif s.h[e + 1:].max(initial=0) >= B(1): continue
        r = dict(periyot=s.tf, pazar=s.pazar, hisse=s.sym, durum=dr, son_bar=str(s.son)[:16], fiyat=f, giris=giris, stop=S, risk_yuzde=100 * (giris / S - 1) * S / giris, uzaklik_yuzde=100 * (giris / f - 1), uzaklik_atr=(giris - f) / s.atr[n],
                 h618=B(.618), h786=B(.786), h100=B(1), h1618=D + (P1 - D) / .236, kr=(B(1) - P1) / (P1 - S), dip=D, dip_zaman=str(s.gun[d])[:16].replace("T", " "), ilk_tepe=P1, guc_sirasi=100 * F["mom"], haftalik_yon={1.0: "yukarı", 0.0: "aşağı"}.get(F["hafta"], "bilinmiyor"))
        a = acik_plan(s, O); eski = a is not None and not (dr == "Yeni giriş" and a[0] == g); r["eski_giris"], r["eski_stop"] = (a[1], a[2]) if eski else (np.nan, np.nan)
        k = [(a, bool(t(F))) for a, t in PUAN.get(s.tf, []) if not (a == "güçlü kapanış" and dr != "Yeni giriş")]; r["puan"] = sum(v for _, v in k) if k else np.nan; r["puan_max"] = len(k); r["artilar"] = ", ".join(a for a, v in k if v)
        r["agirlik_ust"] = min(20., 100 / r["risk_yuzde"]) if r["risk_yuzde"] > 0 else np.nan; L.append(r)
    return L

def _dur(j): return durumlar(v3.pazar_kur(*j))

def tara(gd, sd, L, an=None):
    an = an or datetime.now(timezone.utc); s = {p: pd.Timestamp(an.astimezone(ZoneInfo(z)).replace(tzinfo=None)) for p, z in TZ.items()}
    with Pool(4) as pl: S = [x for y in pl.map(seriler, [(p, y, gd, sd, s[p]) for p, y in L], chunksize=8) for x in y]
    E = {p: tamam(v3.oku(f"{gd}/{p}_{e}.csv")[2], p, "1D", s[p]) for p, e in v3.ENDEKS.items()}; J = []
    for tf in v3.TFS:
        for p in TZ:
            P = [x for x in S if x.tf == tf and x.pazar == p]
            if P: J.append((P, E[p]))
    with Pool(4) as pl: R = [r for x in pl.map(_dur, J, chunksize=1) for r in x]
    R = pd.DataFrame(R); izle = {y for _, y in IZLE}; R["izlenen"] = R.hisse.isin(izle)
    g = R.groupby("hisse").periyot.agg(lambda x: "+".join(t for t in v3.TFS if t in set(x))); R["periyotlar"] = R.hisse.map(g); return R, S

def sirala(X):
    X = X.assign(_p=X.puan.fillna(0) / X.puan_max.replace(0, 1), _u=(X.haftalik_yon == "yukarı").astype(int)); return X.sort_values(["_p", "_u", "guc_sirasi"], ascending=False).drop(columns=["_p", "_u"])

def f(x): return "–" if pd.isna(x) else (f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.2f}" if abs(x) >= 1 else f"{x:.4f}").replace(",", " ").replace(".", ",")

def eski(r): return "–" if pd.isna(r["eski_giris"]) else f"giriş {f(r['eski_giris'])}, stop {f(r['eski_stop'])}"

def tablo(X, k):
    y = X.durum.iloc[0] == "Yeni giriş"; T = ["| Hisse | Fiyat | " + ("Giriş" if y else "Giriş (üstünde kapanış)") + " | Stop | Risk | 0.618 | 0.786 | 1.00 | K/R | Puan | Haftalık yön | Güç sırası | Periyotlar | Açık eski plan |", "|" + "---|" * 14]
    for r in X.head(k).to_dict("records"):
        T.append(f"| {'★ ' if r['izlenen'] else ''}**{r['hisse']}** ({r['pazar']}) | {f(r['fiyat'])} | {f(r['giris'])} | {f(r['stop'])} | %{r['risk_yuzde']:.1f} | {f(r['h618'])} | {f(r['h786'])} | {f(r['h100'])} | {r['kr']:.1f} | "
                 + (f"{r['puan']:.0f}/{r['puan_max']}" if r["puan_max"] else "–") + f" | {r['haftalik_yon']} | {'–' if pd.isna(r['guc_sirasi']) else '%.0f' % r['guc_sirasi']} | {r['periyotlar']} | {eski(r)} |")
    return T + ([f"\n_{len(X) - k} hisse daha: `son.csv`_"] if len(X) > k else [])

def rapor(R, an, sayi):
    M = [f"# Casper taraması", "", f"Tarama: {an.astimezone(ZoneInfo('Europe/Istanbul')):%d.%m.%Y %H:%M} (İstanbul) · {sayi} hisse · yalnız kapanmış barlar · izleme amaçlı", "",
         "**Uyarı:** testlerde bu sinyaller, aynı anda alınan rastgele hisselerden daha iyi çıkmadı. 4 saat ve 1 saatte masraf sonrası ortalama kazanç sıfıra yakın. Liste bir plan çizer, kazanç vaat etmez.", "",
         "Puan yalnız haftalık ve günlükte var (testte ayırt edici çıkan özellikler). Güç sırası: 12 aylık getiride pazarındaki yüzdelik, 100 en güçlü. ★ izlediğin hisse. Açık eski plan: gösterge grafikte hâlâ o planı izliyor; yeni kurulum soluk çizilir.", ""]
    for tf in v3.TFS:
        X = R[R.periyot == tf]; M += [f"## {AD[tf]}", "", f"Satış planı: 1.00'de 1 porsiyon, hassas stop altında kapanışta 1 porsiyon, normal stop altında kapanışta kalanlar. 1.00'den sonra normal stop {UADI[tf]} net yükselen dibe taşınır, {'üst' if tf in ('1W', '1D') else 'aynı'} periyodun kapanışıyla çalışır.", ""]
        for dr in ("Yeni giriş", "Kırılım bekliyor"):
            Y = X[X.durum == dr]; Y = Y if dr == "Yeni giriş" else Y[Y.uzaklik_atr <= 1]
            M += [f"### {dr}" + (" (girişe en çok 1 ATR kalmış)" if dr != "Yeni giriş" else "") + f": {len(Y)}", ""] + (tablo(sirala(Y), 12) if len(Y) else ["Yok."]) + [""]
    I = R[R.izlenen]; M += ["## İzlediğin 10 hisse", ""] + (["| Hisse | Periyot | Durum | Giriş | Stop | 1.00 | Açık eski plan |", "|---|---|---|---|---|---|---|"] + [f"| {r['hisse']} | {AD[r['periyot']]} | {r['durum']} | {f(r['giris'])} | {f(r['stop'])} | {f(r['h100'])} | {eski(r)} |" for r in I.sort_values(["hisse", "periyot"]).to_dict("records")] if len(I) else ["Şu an kurulum yok."])
    return "\n".join(M) + "\n"

def main():
    k = sys.argv[1]; gd, sd = f"{k}/gunluk", f"{k}/saatlik"; an = datetime.now(timezone.utc); os.makedirs(gd, exist_ok=True); os.makedirs(sd, exist_ok=True); os.makedirs(sd + "30", exist_ok=True); L = liste()
    if "--indirme" not in sys.argv:
        with ThreadPoolExecutor(8) as ex:
            H = list(ex.map(lambda a: gv.indir(a[:3], a[3], 3600), [(p, s, gd, "1d") for p, s in L + list(v3.ENDEKS.items())] + [(p, s, sd, "60m") for p, s in L] + [(p, s, sd + "30", "30m") for p, s in L if p == "BIST"]))
        print("indirilemeyen:", [x for x in H if isinstance(x[1], str) and x[1] != "var"])
    R, S = tara(gd, sd, L, an); os.makedirs(f"{BURA}/tarama", exist_ok=True); R.round(4).to_csv(f"{BURA}/tarama/son.csv", index=False)
    open(f"{BURA}/tarama/son.md", "w").write(rapor(R, an, len({(s.pazar, s.sym) for s in S}))); print(R.groupby(["periyot", "durum"]).size())

if __name__ == "__main__":
    main()
