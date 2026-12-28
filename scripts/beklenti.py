#!/usr/bin/env python3
"""Bilanço sürprizi ve analist tahmininin değişimi (ABD ve BIST) → docs/data/beklenti.json · docs/bist/data/beklenti.json

  TradingView: son çeyrekte satış ve hisse başına kâr, beklenti ve gerçekleşen; ortalama hedef fiyat, analist sayısı
  Yahoo      : son 4 çeyreğin kâr sürprizi; bu yıl ve gelecek yıl kâr tahmini, bugün / 30 / 90 gün önce
BIST'te analist verisi yalnız büyük şirketlerde vardır (Aralık 2026: yaklaşık 90 şirket); olmayan hisse `yok` listesine yazılır.
Bilgi amaçlıdır, alım/satım kuralı değildir; sınanmadı.   python scripts/beklenti.py --pazar abd|bist
"""
import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kiyas import YOL  # noqa: E402

SUTUN = ["name", "close", "earnings_per_share_fq", "earnings_per_share_forecast_fq", "revenue_fq", "revenue_forecast_fq", "earnings_release_date",
         "price_target_average", "recommendation_total"]


def sayi(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else None


def y4(x):
    return None if x is None else float(f"{x:.4g}")


def kar_farki(g, b, fiyat):
    """Gerçekleşen/yeni − beklenen/eski, yüzde. Sıfıra yakın kârda yüzde patlamasın diye payda en az fiyatın %0,5'idir."""
    g, b = sayi(g), sayi(b)
    if g is None or b is None:
        return None
    t = max(abs(b), .005 * (fiyat or 0))
    return (g - b) / t * 100 if t else None


def sinif(p, esik):
    return None if p is None else 1 if p >= esik else -1 if p <= -esik else 0


def tahmin_yonu(T, fiyat):
    """T: [[bugün, 30 gün önce, 90 gün önce], ...] (bu yıl, gelecek yıl) → yukari | asagi | karisik | yatay | None"""
    s = [sinif(kar_farki(t[0], t[2], fiyat), 3) for t in T if t]
    s = [x for x in s if x is not None]
    if not s:
        return None
    return "karisik" if 1 in s and -1 in s else "yukari" if 1 in s else "asagi" if -1 in s else "yatay"


def birlestir(tv, yh, bugun):
    """Bir hissenin TradingView satırı ve Yahoo verisi → kayıt ya da None (analist verisi yok)."""
    tv, yh, o = tv or {}, yh or {}, {}
    f = sayi(tv.get("close"))
    rd = sayi(tv.get("earnings_release_date"))
    tarih = datetime.fromtimestamp(rd, timezone.utc).date() if rd else None
    if tarih and timedelta(0) <= bugun - tarih <= timedelta(days=200):
        a, b, sg, sb = (sayi(tv.get(k)) for k in SUTUN[2:6])
        son = {"tarih": str(tarih)}
        if sg is not None and sb and sb >= 5e6:            # satışı yok denecek kadar az şirkette (ilaç geliştiren) yüzde anlamsız
            p = (sg / sb - 1) * 100
            son["satis"] = [y4(sg), y4(sb), round(p, 1), sinif(p, 2)]
        if a is not None and b is not None:
            son["kar"] = [y4(a), y4(b), sinif(kar_farki(a, b, f), 5)]
        if len(son) > 1:
            o["son"] = son
    C = [[d, y4(sayi(g)), y4(sayi(b)), sinif(kar_farki(g, b, f), 5)] for d, g, b in yh.get("ceyrek") or [] if sayi(g) is not None and sayi(b) is not None and (bugun - datetime.fromisoformat(d).date()).days < 500]
    if C:
        o["ceyrek"] = C[-4:]
        k = o.get("son", {}).get("kar")
        if k and k[2] is not None and C[-1][3] is not None and (bugun - datetime.fromisoformat(C[-1][0]).date()).days < 200 and k[2] * C[-1][3] < 0:
            o["celiski"] = True                         # iki kaynak kâr sürprizinde ters yönde: genelde tek seferlik kalemler
    # Yahoo eksik tahmini 0 yazıyor: tam sıfır "veri yok" sayılır
    T = [[sayi(x) or None for x in t] if t and sayi(t[0]) else None for t in (yh.get("tahmin") or [None, None])]
    if any(T):
        o["tahmin"] = [t and [y4(sayi(x)) for x in t] for t in T]
        o["yon"] = tahmin_yonu(T, f)
        o["analist"] = yh.get("analist")
        if max(o["analist"] or [0]) < 3:
            o["az"] = True                              # 1–2 kişinin tahmini: yön zayıf bilgidir, takvimde etiketlenmez
    h, n = sayi(tv.get("price_target_average")), sayi(tv.get("recommendation_total"))
    if h and n and f:
        o["hedef"] = [y4(h), int(n), y4(f)]
    return o or None


def yahoo(sembol):
    import yfinance as yf
    x, o = yf.Ticker(sembol), {}
    h = x.earnings_history
    if h is not None and len(h) and "epsActual" in h:
        o["ceyrek"] = [[str(i)[:10], r.get("epsActual"), r.get("epsEstimate")] for i, r in h.iterrows()]
    t = x.eps_trend
    if t is not None and len(t) and "current" in t:
        o["tahmin"] = [[sayi(t.loc[p].get(k)) for k in ("current", "30daysAgo", "90daysAgo")] if p in t.index else None for p in ("0y", "+1y")]
        E = [e for e in (x.earnings_estimate, x.revenue_estimate) if e is not None and "numberOfAnalysts" in e]      # ABD'de kâr tablosunda sayı boş gelebiliyor
        o["analist"] = [max([int(sayi(float(e.loc[p, "numberOfAnalysts"])) or 0) for e in E if p in e.index] or [0]) for p in ("0y", "+1y")]
    return o


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pazar", choices=["abd", "bist"], required=True)
    p = ap.parse_args(argv).pazar
    import tvscan
    k = YOL[p]
    sem = sorted(set(json.loads((k / "karne.json").read_text(encoding="utf-8"))["symbols"]) | set(json.loads((k / "symbols.json").read_text(encoding="utf-8"))["tickers"]))
    TV = tvscan.fetch(sem, SUTUN, market="america" if p == "abd" else "turkey")
    try:
        eski = json.loads((k / "beklenti.json").read_text(encoding="utf-8"))["symbols"]
    except (OSError, ValueError, KeyError):
        eski = {}
    bugun, S, yok, hata = datetime.now(timezone.utc).date(), {}, [], []
    for t in sem:
        y = None
        for i in range(2):
            try:
                y = yahoo(t.replace(".", "-") if p == "abd" else t + ".IS")
                break
            except Exception as ex:  # noqa: BLE001
                m = f"{type(ex).__name__} {str(ex)[:60]}"
                time.sleep(3 * (i + 1))
        if y is None:
            hata.append(f"{t}: {m}")
        if (y is None or TV is None) and t in eski:      # kaynak okunamadı: eski kayıt tarihiyle kalır
            S[t] = eski[t]
            continue
        o = birlestir((TV or {}).get(t), y, bugun)
        if o:
            S[t] = {"bakildi": str(bugun), **o}
        elif y is not None and TV is not None:
            yok.append(t)
        time.sleep(.4)
    if not S:
        print(f"beklenti {p}: hiç veri yok, dosya yazılmadı {hata[:3]}", file=sys.stderr)
        return 1
    (k / "beklenti.json").write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "yok": yok, "symbols": S}, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"') + "\n", encoding="utf-8")
    print(f"beklenti {p}: {len(S)}/{len(sem)} hisse · analist verisi olmayan {yok} · okunamayan {hata}")
    for t, x in S.items():
        print(f"  {t:6}{json.dumps(x, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
