#!/usr/bin/env python3
"""Finviz'den günlük short oranı, içeriden (insider) alım-satım ve analist notu (yalnız ABD; bilgi amaçlı, stop/alım kuralını değiştirmez).

Çıktı: docs/data/finviz.json. Hisseler: docs/data/symbols.json. Mini uygulama (docs/app.js) ve Telegram aynı `olaylar` listesini kullanır.
Bildirim eşikleri:
  short   : dolaşımdaki payların açığa satılan oranı, son bildirilen değere göre en az 2 puan VE %10 (göreli) değişti
  içeriden: alım ≥ 10 bin $, satış ≥ 100 bin $ (aynı kişinin aynı günkü işlemleri toplanır). Opsiyon kullanımı ve "satış niyeti"
            (Form 144; gerçekleşince ayrıca "Sale" satırı gelir) bildirilmez
  analist : not yükseltme, düşürme, yeni takip (teyitler bildirilmez)
Hissenin ilk görülüşünde Telegram'a mesaj gitmez; yalnız başlangıç kaydı yapılır. Okunamayan hissenin eski kaydı `stale` ile kalır.

Kullanım: python scripts/finviz.py [--out docs/data/finviz.json] [--sessiz]
"""
import argparse
import hashlib
import json
import os
import sys
import time
import warnings
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

DATA = common.ROOT / "docs" / "data"
SHORT_PUAN, SHORT_GORELI = 2.0, 0.10
ALIM_ESIK, SATIS_ESIK = 10_000, 100_000
BAKIS_GUN = 120       # bundan eski işlem yeni sayılmaz
OLAY_GUN = 45         # mini uygulamada tutulan olay süresi
ILK_GUN = 30          # ilk kayıtta geriye dönük gösterilen süre
NOT = {"Upgrade": ("yükseltti", 1), "Downgrade": ("düşürdü", -1), "Initiated": ("takibe aldı", 0)}


def sayi(x):
    """'29.00%' → 29.0 · '12.3M' → 12300000.0 · '-' / boş → None"""
    s = str(x if x is not None else "").replace(",", "").strip()
    if s in ("", "-", "nan", "None"):
        return None
    k = {"%": 1, "K": 1e3, "M": 1e6, "B": 1e9}.get(s[-1])
    try:
        v = float(s[:-1]) * k if k else float(s)
    except ValueError:
        return None
    return v if v == v else None


def tr(x, nd=1):
    return f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def para(x):
    return f"{tr(x / 1e6)} mn $" if x >= 999_500 else f"{tr(x / 1e3, 0)} bin $"


def gun(iso):
    return f"{iso[8:10]}.{iso[5:7]}"


def iceriden_grupla(satirlar, bugun):
    """Ham satırlar → kişi+gün+yön bazında toplam; yalnız gerçekleşen alım/satım, son BAKIS_GUN gün, yeniden eskiye."""
    g = {}
    for r in satirlar or []:
        yon = {"Buy": "al", "Sale": "sat"}.get(r.get("Transaction"))
        try:
            d = datetime.strptime(str(r.get("Date")), "%b %d '%y").date()
        except ValueError:
            continue
        if not yon or not 0 <= (bugun - d).days <= BAKIS_GUN:
            continue
        kisi = str(r.get("Insider Trading") or "?").strip()
        x = g.setdefault((kisi, d.isoformat(), yon), {"kisi": kisi, "gorev": str(r.get("Relationship") or "").strip(),
                                                      "tarih": d.isoformat(), "yon": yon, "adet": 0.0, "deger": 0.0})
        x["adet"] += sayi(r.get("#Shares")) or 0
        x["deger"] += sayi(r.get("Value ($)")) or 0
    return sorted(g.values(), key=lambda x: (x["tarih"], x["deger"]), reverse=True)


def anahtar(*p):
    return hashlib.sha1("|".join(map(str, p)).encode()).hexdigest()[:12]


def hisse_kaydi(t, temel, icer, notlar, onceki, bugun):
    """(kayıt, yeni olaylar). Saf fonksiyon. onceki = geçen kayıt (yoksa None: ilk görülüş)."""
    short = sayi(temel.get("Short Float"))
    if short is None or not 0 <= short <= 200:
        raise ValueError("Short Float okunamadı")
    ilk = not onceki
    onceki = onceki or {}
    ref = onceki.get("short_ref")
    ref = short if ref is None else ref
    olay = []
    if abs(short - ref) >= SHORT_PUAN and abs(short - ref) >= SHORT_GORELI * ref:
        olay.append({"tarih": bugun.isoformat(), "t": t, "tur": "short", "yon": 0,
                     "metin": f"short oranı {'arttı' if short > ref else 'azaldı'}: %{tr(ref)} → %{tr(short)}"})
        ref = short
    G = iceriden_grupla(icer, bugun)
    gorulen, yeni_g = set(onceki.get("gorulen", [])), []
    sinir = (bugun - timedelta(days=ILK_GUN)).isoformat()
    for x in G:
        k = anahtar(x["kisi"], x["tarih"], x["yon"])
        yeni_g.append(k)
        if k in gorulen or x["deger"] < (ALIM_ESIK if x["yon"] == "al" else SATIS_ESIK) or (ilk and x["tarih"] < sinir):
            continue
        olay.append({"tarih": x["tarih"], "t": t, "tur": "iceriden", "yon": 1 if x["yon"] == "al" else -1,
                     "metin": f"{x['gorev'] or 'yönetici'} {para(x['deger'])} {'aldı' if x['yon'] == 'al' else 'sattı'}"})
    N = []
    for r in notlar or []:
        d, durum = str(r.get("Date"))[:10], r.get("Status")
        try:
            yas = (bugun - date.fromisoformat(d)).days
        except ValueError:
            continue
        if durum not in NOT or not 0 <= yas <= BAKIS_GUN:
            continue
        kurum, puan, hedef = (str(r.get(k) or "").strip() for k in ("Outer", "Rating", "Price"))
        N.append({"tarih": d, "kurum": kurum, "durum": durum, "not": puan, "hedef": hedef})
        k = anahtar(kurum, d, durum)
        yeni_g.append(k)
        if k in gorulen or (ilk and d < sinir):
            continue
        olay.append({"tarih": d, "t": t, "tur": "analist", "yon": NOT[durum][1],
                     "metin": f"{kurum} {NOT[durum][0]}: {puan}" + (f", hedef {hedef}" if hedef else "")})
    s90 = (bugun - timedelta(days=90)).isoformat()
    top = lambda y: round(sum(x["deger"] for x in G if x["yon"] == y and x["tarih"] >= s90))  # noqa: E731
    return {"kontrol": bugun.isoformat(), "short": short, "short_ref": ref, "short_gun": sayi(temel.get("Short Ratio")),
            "iceriden_var": icer is not None, "al90": top("al"), "sat90": top("sat"),
            "iceriden": [dict(x, adet=round(x["adet"]), deger=round(x["deger"])) for x in G[:5]],
            "analist": N[:4], "gorulen": sorted(set(yeni_g))}, olay


def cek(t):
    """Ağ: (temel sözlük, içeriden satırlar | None, not satırları | None)."""
    from finvizfinance.quote import finvizfinance
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        q = finvizfinance(t)
        temel, i, n = q.ticker_fundament(), q.ticker_inside_trader(), q.ticker_outer_ratings()
    liste = lambda d: None if d is None else d.to_dict("records")  # noqa: E731
    return temel, liste(i), liste(n)


def mesaj(olaylar):
    im = {"short": "🩳", "iceriden": "👤", "analist": "📝"}
    s = [f"{im[o['tur']]} <b>{common.e(o['t'])}</b> {common.e(o['metin'])}" + (f" ({gun(o['tarih'])})" if o["tur"] != "short" else "")
         for o in olaylar]
    return "<b>🔎 Short ve içeriden işlem</b>\n" + "\n".join(s[:12]) + (f"\n… {len(s) - 12} satır daha: mini uygulama" if len(s) > 12 else "")


def main(argv=None, cek_fn=cek, bugun=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DATA / "finviz.json"))
    ap.add_argument("--sessiz", action="store_true", help="Telegram mesajı üretme (olaylar yine kaydedilir)")
    a = ap.parse_args(argv)
    bugun = bugun or datetime.now(timezone.utc).date()
    out = Path(a.out)
    eski = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    syms = json.loads((DATA / "symbols.json").read_text(encoding="utf-8"))["tickers"]
    res, hata, yeni, bildir = {}, [], [], []
    for t in syms:
        prev = (eski.get("tickers") or {}).get(t)
        for deneme in range(2):
            try:
                res[t], ol = hisse_kaydi(t, *cek_fn(t), prev, bugun)
                yeni += ol
                bildir += ol if prev else []
                print(f"{t:6} short %{res[t]['short']}  olay {len(ol)}")
                break
            except Exception as ex:   # site biçim değiştirmiş, engellemiş ya da hisse yok
                if deneme:
                    hata.append(t)
                    print(f"[WARN] {t}: {type(ex).__name__}: {str(ex)[:100]}")
                    if prev:
                        res[t] = dict(prev, stale=True)
                else:
                    time.sleep(3 if cek_fn is cek else 0)
        time.sleep(1 if cek_fn is cek else 0)
    if len(hata) > len(syms) // 2:
        print("Finviz okunamadı (çoğu hisse hatalı); eski dosya korunur", file=sys.stderr)
        return 1
    sinir = (bugun - timedelta(days=OLAY_GUN)).isoformat()
    olaylar = sorted([o for o in yeni + (eski.get("olaylar") or []) if o["tarih"] >= sinir and o["t"] in res],
                     key=lambda o: o["tarih"], reverse=True)
    out.write_text(json.dumps({"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00"), "source": "finviz.com",
                               "errors": hata, "olaylar": olaylar, "tickers": res}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if bildir and not a.sessiz:
        common.send_telegram(mesaj(bildir), konu="tarama", sessiz=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
