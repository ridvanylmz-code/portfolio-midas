#!/usr/bin/env python3
"""Şirketi kendi sektörüyle kıyaslama (ABD ve BIST): değerleme, büyüme, kârlılık ve borçta sektör ortancası ve sıradaki yeri.

Şirket de benzerleri de AYNI kaynaktan (TradingView taraması) okunur; karnedeki SEC / İş Yatırım rakamlarından küçük farklar olabilir.
Benzerler: ABD'de aynı alt sektör (piyasa değeri ≥ 300 mn $), 8'den az şirket varsa ana sektör; BIST'te karnedeki sektör grubu (≥ 5 şirket).
  python scripts/kiyas.py --pazar abd|bist   → docs/data/kiyas.json · docs/bist/data/kiyas.json
Bilgi amaçlıdır, alım/satım kuralı değildir.
"""
import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
YOL = {"abd": ROOT / "docs/data", "bist": ROOT / "docs/bist/data"}
EN_AZ = {"abd": 8, "bist": 5}
# (anahtar, sütun, ad, yüksek iyi mi, yalnız artı değer mi)
OLCU = [("fk", "price_earnings_ttm", "F/K", False, True), ("fs", "price_sales_ratio", "F/S", False, True), ("pd", "price_book_ratio", "PD/DD", False, True),
        ("buyume", "total_revenue_yoy_growth_ttm", "Satış büyümesi", True, False), ("marj", "operating_margin", "Faaliyet marjı", True, False),
        ("borc", "debt_to_equity", "Borç / özsermaye", False, False)]
SUTUN = ["name", "sector", "industry", "market_cap_basic"] + [o[1] for o in OLCU]


# TradingView alt sektörü işe uymayan ABD şirketleri
ALT_DUZ = {"SHOP": "Packaged Software", "ANET": "Telecommunications Equipment"}
AD_TR = {"Packaged Software": "Yazılım", "Semiconductors": "Yarı iletken", "Biotechnology": "Biyoteknoloji", "Pharmaceuticals: Major": "İlaç", "Pharmaceuticals: Other": "İlaç (diğer)",
         "Medical Specialties": "Tıbbi cihaz", "Aerospace & Defense": "Havacılık ve savunma", "Motor Vehicles": "Otomobil", "Telecommunications Equipment": "Ağ ve iletişim donanımı",
         "Computer Peripherals": "Bilgisayar çevre birimi", "Computer Processing Hardware": "Bilgisayar donanımı", "Information Technology Services": "Bilişim hizmeti", "Internet Retail": "İnternet perakende",
         "Internet Software/Services": "İnternet hizmeti", "Apparel/Footwear Retail": "Giyim perakende", "Industrial Machinery": "Sanayi makinesi", "Electrical Products": "Elektrik ekipmanı",
         "Alternative Power Generation": "Elektrik üretimi (alternatif)", "Electric Utilities": "Elektrik dağıtım", "Oil & Gas Production": "Petrol ve gaz üretimi", "Oil & Gas Pipelines": "Petrol ve gaz boru hattı",
         "Other Metals/Minerals": "Diğer metal ve maden", "Precious Metals": "Değerli maden", "Steel": "Çelik", "Chemicals: Specialty": "Özel kimya", "Miscellaneous Commercial Services": "Ticari hizmetler",
         "Data Processing Services": "Veri işleme", "Electronics/Appliances": "Elektronik ve ev aletleri", "Consumer Services": "Tüketici hizmetleri", "Non-Energy Minerals": "Maden ve metal",
         "Technology Services": "Teknoloji hizmetleri", "Electronic Technology": "Elektronik teknoloji", "Health Technology": "Sağlık teknolojisi", "Finance": "Finans", "Utilities": "Kamu hizmeti",
         "Medical/Nursing Services": "Sağlık hizmeti", "Engineering & Construction": "Mühendislik ve inşaat", "Movies/Entertainment": "Eğlence", "Restaurants": "Restoran"}


def sayi(x, arti):
    return float(x) if isinstance(x, (int, float)) and x == x and (x > 0 or not arti) else None


def kiyasla(x, benzer, en_az):
    """Bir şirket → {ölçü: [değer, ortanca, yüzde, n]}. yüzde: benzerlerin kaçından İYİ (0–100); eşitlik yarım sayılır."""
    o = {}
    for k, s, _, yuksek, arti in OLCU:
        B = [v for v in (sayi(b.get(s), arti) for b in benzer if b["name"] != x["name"]) if v is not None]
        if len(B) < en_az:
            continue
        v, y = sayi(x.get(s), arti), None
        if v is not None:
            y = round(100 * sum(1 if (b < v) == yuksek and b != v else .5 if b == v else 0 for b in B) / len(B))
        o[k] = [None if v is None else round(v, 2), round(statistics.median(B), 2), y, len(B)]
    return o


def uret(rows, semboller, pazar, grup=None, grup_ad=None, yok=None):
    """rows: tarama kayıtları. grup: BIST için {sembol: grup kodu}."""
    en, ad, yok = EN_AZ[pazar], {r["name"]: r for r in rows}, {} if yok is None else yok
    out = {}
    for t in semboller:
        x = ad.get(t) or ad.get(t.replace("-", "."))
        if not x:
            yok[t] = "taramada yok"
            continue
        if grup is not None:
            g = grup.get(t)
            B, isim = [r for r in rows if g and grup.get(r["name"]) == g], (grup_ad or {}).get(g, g)
        else:
            B, isim = [r for r in rows if r.get("industry") and r["industry"] == x.get("industry")], x.get("industry")
            if len(B) - 1 < en:
                B, isim = [r for r in rows if r.get("sector") and r["sector"] == x.get("sector")], x.get("sector")
        if len(B) - 1 < en:
            yok[t] = f"benzer şirket az ({max(len(B) - 1, 0)})"
            continue
        o = kiyasla(x, B, en)
        if sum(v[2] is not None for v in o.values()) >= 2:
            out[t] = {"grup": AD_TR.get(isim, isim), "n": len(B) - 1, "olcu": o}
        else:
            yok[t] = "şirketin verisi az"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pazar", choices=["abd", "bist"], required=True)
    p = ap.parse_args(argv).pazar
    import tvscan
    rows = tvscan.screen([{"left": "market_cap_basic", "operation": "greater", "right": 3e8 if p == "abd" else 1e9}], SUTUN, limit=5000,
                         market="america" if p == "abd" else "turkey", types=["stock", "dr"] if p == "abd" else ["stock"]) or []
    if len(rows) < 100:
        print(f"kıyas {p}: tarama yetersiz ({len(rows)}), eski dosya korunuyor", file=sys.stderr)
        return 1
    sem, g, ga = set(json.loads((YOL[p] / "karne.json").read_text(encoding="utf-8"))["symbols"]), None, None
    sem |= set(json.loads((YOL[p] / "symbols.json").read_text(encoding="utf-8"))["tickers"])
    if p == "bist":
        import karne_bist as KB
        U = KB.oku(KB.EVREN)
        g = {**{r["name"]: KB.grup_of(r, U) for r in rows}, **KB.GRUP_DUZ}
        ga = {x["sym"]: x["name"] for x in U["groups"]}
    else:
        rows = [{**r, "industry": ALT_DUZ.get(r["name"], r.get("industry"))} for r in rows if "/" not in r["name"]]
    # küçük şirketler taban süzgecine takılır: kendi satırları ayrıca okunur, benzer sayılmaz
    eksik = sorted(sem - {r["name"] for r in rows})
    ek = {t: x for t, x in (tvscan.fetch(eksik, SUTUN, market="america" if p == "abd" else "turkey") or {}).items() if x.get("sector")} if eksik else {}
    yok, S = {}, {}
    for t in sorted(sem):
        S.update(uret(rows + ([{**ek[t], "name": t}] if t in ek else []), [t], p, {**g, t: g.get(t) or KB.grup_of({**ek[t], "name": t}, U)} if p == "bist" and t in ek else g, ga, yok))
    (YOL[p] / "kiyas.json").write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kaynak": "TradingView", "yok": {t: n for t, n in yok.items() if n.startswith("benzer")}, "symbols": S},
                                                  ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"') + "\n", encoding="utf-8")
    print(f"kıyas {p}: {len(rows)} şirket tarandı, {len(S)}/{len(sem)} hisse · kıyaslanamayan {yok} · taban altı {[(t, ek[t].get('market_cap_basic'), ek[t].get('industry')) for t in ek]}")
    for t, x in list(S.items())[:60]:
        print(f"  {t:6} {x['grup']} ({x['n']}) {x['olcu']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
