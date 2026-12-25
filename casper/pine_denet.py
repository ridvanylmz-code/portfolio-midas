#!/usr/bin/env python3
"""casper.pine ile Python aynı planı veriyor mu?
  python3 casper/pine_denet.py <tarama çalışma klasörü> <TradingView çıktıları: BORSA_SEMBOL_periyot.json, run-pine-indicator "values" (columns)>
Çıktı göstergenin 1.0 sürümünden alınır (k_ denetim sütunları yalnız 1.0 ve 2.0'da var; stop kuralı 4.0'da değişti, bkz. stop_net.py).
Karşılaştırılan: her planın giriş barı, ilk stopu, 1.00 satışı ve kapanış barı."""
import glob, json, os, sys
import numpy as np, pandas as pd
import dip_test as dt, tarama as ta, v2_gelistirme as v2

def planlar(s, hft):
    """Göstergedeki sıra: plan açıkken gelen yeni giriş ayrı plan açmaz."""
    L = []; son = -1
    for d, p, e, S in sorted(((d, p, e, S) for d, q, p, fz, e, S, *_ in dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0) if 0 <= e < s.n - 1), key=lambda x: x[2]):
        if e < son: continue
        x, hed = v2.cik(s.o, s.h, s.l, s.c, s.hs, e, S, s.l[d] + (s.h[p] - s.l[d]) / .382, hft, np.empty(s.n - e))[2:]; ust = hed and hft; son = x + ust
        L.append((s.gun[e], s.c[e], S, hed, s.gun[min(x + ust, s.n - 1)] if x < s.n - 1 else None))
    return L

def main():
    k, tv = sys.argv[1:3]; top = ayni = 0
    for f in sorted(glob.glob(f"{tv}/*.json")):
        bs, sym, tf = os.path.basename(f)[:-5].split("_"); pz = "BIST" if bs == "BIST" else "ABD"; v = json.load(open(f)); t = pd.to_datetime(v["t"], unit="s", utc=True).tz_convert(ta.TZ[pz]).tz_localize(None); P = {a: pd.Series(np.array(x, float), t) for a, x in v["plots"].items()}
        if tf in ("1D", "1W"): P = {a: x.set_axis(x.index.normalize()) for a, x in P.items()}
        s = [x for x in ta.seriler((pz, sym, f"{k}/gunluk", f"{k}/saatlik", pd.Timestamp.max.normalize())) if x.tf == tf][0]; Q = planlar(s, tf in ("1W", "1D")); G = P["plot_2"].dropna(); C = P["plot_5"].dropna().index
        for a, E in G.items():
            c = C[C > a]; b = c[0] if len(c) else None; S = P["plot_3"][a]; h = bool(P["plot_4"][a:b].notna().any()); gun = pd.Timedelta(days=6 if tf == "1W" else 0)
            m = [q for q in Q if abs(pd.Timestamp(q[0]) - a) <= gun]; m = m[0] if m else None; ok = m is not None and abs(m[2] / S - 1) < .003 and m[3] == h and (m[4] is None) == (b is None) and (b is None or abs(pd.Timestamp(m[4]) - b) <= gun)
            top += 1; ayni += ok; print(f"{sym:6}{tf:3} {'AYNI ' if ok else 'FARK '} TV {a} giriş {E} stop {S} 1.00={h} çıkış {b}" + ("" if ok else f"\n      Python {m}"))
    print(f"aynı: {ayni}/{top}")

if __name__ == "__main__":
    main()
