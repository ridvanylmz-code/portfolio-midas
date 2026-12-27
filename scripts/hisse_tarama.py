"""Hisse taraması (ABD ve BIST ortak): build_picks'in elediği hisselerden huni sayıları + uyarı etiketli tek liste.

market.json / market-bist.json içine `tarama` olarak yazılır, mini uygulama (docs/tarama.js) gösterir. Bilgi amaçlıdır: sıralama sınanmadı,
haftalık liste `sektor_log.json`da kayda alınır ki sonradan ölçülebilsin.
Etiket (`engel`) olan hisse uygulamada varsayılan gizlidir:
  sektor  grubu 200 günlük ortalamasının altında (BIST: üyelerin çoğu)     sulanma  dilüsyon riski Yüksek (ABD) / son 12 ayda bedelli (BIST)
  bilanco bilançoya en çok 2 işlem günü var                               kalite   karnede beş sorunun en az üçü zayıf
  uzamis  fiyat EMA20'nin 3 ATR'den fazla üstünde (kovalama)
"""
import json
from datetime import date, timedelta
from pathlib import Path

import takvim

ROOT = Path(__file__).resolve().parent.parent
ADIM = ["Taranan hisse", "Banka, alkol ve sektörü belirsiz olanlar çıkınca", "Yeterli işlem hacmi", "Satın alınmıyor (fiyatı donuk değil)", "Trendi güçlü (en az 5/7)", "Endeksten güçlü"]
EN_COK, GRUP_EN_COK = 30, 4


class Huni:
    """build_picks içinden adım adım doldurulur; aynı hisse birden çok temada olabilir, bir kez sayılır."""

    def __init__(self):
        self.s = [set() for _ in ADIM]
        self.aday = {}

    def gec(self, i, t):
        self.s[i].add(t)

    def ekle(self, g, c, x):
        o = self.aday.get(c["t"])
        if o is None or c["_k"] > o["_k"]:
            self.aday[c["t"]] = {**c, "g": g, "_x": x}


def _oku(p):
    try:
        return json.loads((ROOT / p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def is_gunu_farki(bugun, d, pazar):
    """bugün (hariç) → d (dahil) arasındaki işlem günü; geçmişse −1."""
    if d < bugun:
        return -1
    n, x = 0, bugun
    while x < d and n < 400:
        x += timedelta(days=1)
        n += takvim.islem_gunu(x, pazar)
    return n


def zayif_grup(g):
    """docs/risk.js zayif() ile aynı kural."""
    if g.get("close") and g.get("sma200"):
        return g["close"] < g["sma200"]
    for ad, ok in (g.get("trend") or {}).get("checks") or []:
        if "SMA200 üstünde" in ad:
            return not ok
    return None


def uret(h, gmap, pazar, bugun=None):
    bugun = bugun or date.today()
    kd = "docs/data/" if pazar == "abd" else "docs/bist/data/"
    dil = (_oku("docs/data/dilution.json").get("tickers") or {}) if pazar == "abd" else {}
    kar = _oku(kd + "karne.json").get("symbols") or {}
    liste, say = [], {}
    for c in sorted(h.aday.values(), key=lambda z: -z["_k"]):
        g, t, x = c["g"], c["t"], c["_x"]
        if say.get(g, 0) >= GRUP_EN_COK or len(liste) >= EN_COK:
            continue
        say[g] = say.get(g, 0) + 1
        k = kar.get(t) or {}
        soru = [s.get("sonuc") for s in k.get("sorular") or []]
        bedelli = next((e for e in k.get("eksi") or [] if "bedelli" in e), None)
        risk = (dil.get(t) or {}).get("risk") if pazar == "abd" else ("Yüksek" if bedelli else "Düşük" if k else None)
        engel = []
        if zayif_grup(gmap.get(g) or {}):
            engel.append("sektor")
        if risk == "Yüksek":
            engel.append("sulanma")
        ed = c.get("earn_next")
        if ed and 0 <= is_gunu_farki(bugun, date.fromisoformat(ed), pazar) <= 2:
            engel.append("bilanco")
        if soru.count("zayif") >= 3:
            engel.append("kalite")
        e20, atr = x.get("EMA20"), x.get("ATR")
        uz = (c["close"] - e20) / atr if e20 and atr else None
        if uz is not None and uz > 3:
            engel.append("uzamis")
        liste.append({**{a: c.get(a) for a in ("t", "name", "close", "chg", "rs", "rs_group", "trend", "rsi", "atr_pct", "stop_atr", "mcap_bn", "earn_next")},
                      "g": g, "gn": (gmap.get(g) or {}).get("name"), "sulanma": risk, "soru": soru or None, "uzaklik": None if uz is None else round(uz, 1), "engel": engel})
    return {"huni": [[a, len(s)] for a, s in zip(ADIM, h.s)], "liste": liste}
