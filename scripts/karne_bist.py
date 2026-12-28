#!/usr/bin/env python3
"""Şirket karnesi (BIST): İş Yatırım mali tablosu (bist/mali.json) → docs/bist/data/karne.json. Ekran ABD ile aynı (docs/karne.js).

Enflasyon muhasebesi (TMS 29): tablodaki her sütun aynı ayın parasıyla yazılı DEĞİL.
  Gelir ve nakit akışı, geçmiş yıl sütunu: bir sonraki yılın aynı dönem raporundaki karşılaştırmalı (düzeltilmiş) rakamdır.
  Yıl sonu (Q4) sütunu: sonraki yıl raporlandıkça en son bilanço ayının parasına çekilir.
  FROTO ile doğrulandı (27.12.2026): 3Ç26 ciro 228,9 mlr ₺ ve yıllık −%7, şirketin açıkladığıyla aynı çıkıyor.
Bu yüzden her rakam TÜFE ile son bilanço ayının parasına çevrilir; büyüme reeldir. Bilanço oranları aynı tarihin iki kalemidir, çevrilmez.
Dövizle raporlayan şirkette (DOVIZ) ara dönemler kendi döneminin TL'sidir; yıl sonu sütununu İş Yatırım yine TÜFE ile büyütür (2024'ten beri).
  THYAO ile doğrulandı: 2024Q4 975,7 / 1,309 = 745,4 mlr ₺, 2025Q3 690,8 = açıklanan nominal rakam.

  python scripts/karne_bist.py      → bist/mali.json'dan ağsız yeniden hesaplar (sektör medyanı önceki karneden)
"""
import json
import statistics
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import karne as K  # noqa: E402
from karne import IYI, ORTA, YOK, ZAYIF, _bol, _s, _soru, _y  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MALI, OUT = ROOT / "bist" / "mali.json", ROOT / "docs" / "bist" / "data" / "karne.json"
TUFE, FUND, EVREN = ROOT / "market" / "tufe.json", ROOT / "bist" / "fundamentals.json", ROOT / "market" / "universe_bist.json"
DOVIZ = {"THYAO", "PGSUS", "TAVHL", "ENKAI"}      # işlevsel para birimi TL değil: enflasyon düzeltmesi yok
GRUP_DUZ = {"DOHOL": "HOLDING", "SMRTG": "SANAYI", "KAYSE": "GIDA", "ALARK": "HOLDING"}   # TradingView sektörü işe uymuyor; yalnız "Ucuz mu?" kıyası için
AKIS = {"gelir": "3C", "net": "3Z", "faaliyet": "3H", "brut": "3D", "nakit_akis": "4C", "yatirim": "4CAI", "amortisman": "4B",
        "satis_gideri": "3DA", "yonetim_gideri": "3DB", "artirim": "4CBC"}
STOK = {"varlik": "1BL", "donen": "1A", "kvyuk": "2A", "uvyuk": "2B", "ozkaynak": "2O", "gecmis_kar": "2OCE", "alacak": "1AC", "duran": "1BG",
        "serefiye": "1BGA", "nakit": "1AA", "kv_yatirim": "1AB", "kv_borc": "2AA", "uv_borc": "2BA"}
KODLAR = set(AKIS.values()) | set(STOK.values()) | {"3L", "2N"}
SON_GUN = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}


def oku(p, v=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return v


def _yq(c):
    return int(c[:4]), int(c[5])


def para_ayi(y, q, son, doviz=False):
    """(y, q) gelir/nakit sütunu hangi (yıl, çeyrek) parasıyla yazılı."""
    if y == son[0] or (doviz and (q != 4 or y < 2024)):
        return y, q
    if q == 4 and (y + 1, 4) > son:
        return son
    return y + 1, q


class Tablo:
    """Tek şirketin tablosu; tutarlar son bilanço ayının parasıyla."""

    def __init__(self, ham, tufe, doviz=False):
        self.h, self.t = {k: v[1] for k, v in ham.items()}, tufe
        g = self.h.get("3C") or {}
        self.son = max((_yq(c) for c in g), default=None)
        self.doviz = doviz

    def endeks(self, y, q):
        return self.t.get(f"{y}-{q * 3:02d}")

    def ytd(self, kod, y, q):
        """Yılbaşından birikmiş tutar, son dönem parasıyla; veri ya da endeks yoksa None."""
        v = (self.h.get(kod) or {}).get(f"{y}Q{q}")
        a, b = self.endeks(*self.son), self.endeks(*para_ayi(y, q, self.son, self.doviz))
        return v * a / b if v is not None and a and b else None

    def ceyrek(self, kod, y, q):
        v = self.ytd(kod, y, q)
        if q == 1 or v is None:
            return v
        o = self.ytd(kod, y, q - 1)
        return None if o is None else v - o

    def son12(self, kod, y, q):
        if q == 4:
            return self.ytd(kod, y, 4)
        x = (self.ytd(kod, y, q), self.ytd(kod, y - 1, 4), self.ytd(kod, y - 1, q))
        return None if None in x else x[0] + x[1] - x[2]

    def akis(self, kod):
        y, q = self.son
        return self.son12(kod, y, q), self.son12(kod, y - 1, q)

    def stok(self, kod):
        y, q = self.son
        d = self.h.get(kod) or {}
        return d.get(f"{y}Q{q}"), d.get(f"{y - 1}Q{q}")


def _eksi(t):
    return tuple(-x if x is not None else None for x in t)


def _top(*ts):
    return tuple(None if any(x is None for x in s) else sum(s) for s in zip(*ts))


def kalemler(T):
    v = {k: T.akis(c) for k, c in AKIS.items()}
    v.update({k: T.stok(c) for k, c in STOK.items()})
    if v["net"][0] is None:
        v["net"] = T.akis("3L")
    v["yatirim"] = _eksi(v["yatirim"])                                   # tabloda eksi yazılır
    v["gider"] = _eksi(_top(v["satis_gideri"], v["yonetim_gideri"]))
    v["yuk"] = _top(v["kvyuk"], v["uvyuk"])
    v["sna"] = _top(v["nakit_akis"], _eksi(v["yatirim"]))
    v["hisse_odeme"] = (None, None)
    v["borc"] = _top(v["kv_borc"], v["uv_borc"])
    v["net_borc"] = _top(v["borc"], _eksi(v["nakit"]), _eksi(tuple(x or 0 for x in v["kv_yatirim"])))
    v["favok"] = _top(v["faaliyet"], v["amortisman"])
    a = v["artirim"][0]                                                  # bedelsiz pay sayısını büyütür ama sulandırmaz: nakit artırıma bakılır
    v["hisse"] = (None, None) if a is None else (1.01 if a > 0 else 1.0, 1.0)
    return v


def _saglam(v, z):
    cari, nb, fv = _bol(v["donen"][0], v["kvyuk"][0]), v["net_borc"][0], v["favok"][0]
    p, kotu, iyi, n = [], 0, 0, 0
    if nb is not None and fv is not None:
        n += 1
        if nb <= 0:
            p.append("net nakitte")
            iyi += 1
        elif fv <= 0:
            p.append("net borçlu, FAVÖK eksi")
            kotu += 1
        else:
            p.append(f"net borç / FAVÖK {_s(nb / fv)}")
            kotu += nb / fv > 4
            iyi += nb / fv < 1.5
    if cari is not None:
        n += 1
        p.append(f"cari oran {_s(cari)}")
        kotu += cari < 1
        iyi += cari >= 1.5
    if z is not None:
        n += 1
        p.append(f"Altman {_s(z)}")
        kotu += z < 1.1
        iyi += z > 2.6
    if n < 2:
        return _soru("Sağlam mı?", YOK, " · ".join(p) or "Bilanço verisi yetersiz")
    return _soru("Sağlam mı?", ZAYIF if kotu >= 2 and not (nb is not None and nb <= 0) else IYI if iyi == n else ORTA, " · ".join(p))


def _ucuz(kart, med, gyo):
    """Sektör medyanına göre: ≤0,75 iyi, ≤1,25 orta. GYO ve zarar eden şirkette PD/DD; zararda en çok 'orta'."""
    fk, pd = kart.get("price_earnings_ttm"), kart.get("price_book_ratio")
    fk = fk if fk and fk > 0 else None
    p = ([f"F/K {_s(fk)}"] if fk else ["F/K yok (zarar)"]) + ([f"PD/DD {_s(pd, 2)}"] if pd else [])
    ad, x, m = ("F/K", fk, med.get("fk")) if fk and not gyo else ("PD/DD", pd, med.get("pd"))
    if not x or not m:
        return _soru("Ucuz mu?", YOK, " · ".join(p + ["sektör kıyası yok"]))
    p.append(f"sektör {ad} medyanı {_s(m, 1 if ad == 'F/K' else 2)}")
    o = x / m
    r = IYI if o <= .75 else ORTA if o <= 1.25 else ZAYIF
    return _soru("Ucuz mu?", ORTA if r == IYI and not fk else r, " · ".join(p))


def hesapla(sym, ham, tufe, kart=None, med=None, grup=None, bugun=None):
    T = Tablo(ham, tufe, sym in DOVIZ)
    if not T.son:
        return None
    kart, med, (y, q) = kart or {}, med or {}, T.son
    v, gyo = kalemler(T), grup == "GYO"
    son = f"{y}-{SON_GUN[q]}"
    pp, pn, pk = K.piotroski(v)
    pk = [["Bedelli sermaye artırımı yok" if a == "Hisse sayısı artmadı" else a, x] for a, x in pk]
    z, m = K.altman(v), K.beneish(v)
    m = m if m is not None and abs(m) < 10 else None                      # payda sıfıra yakınken anlamsız büyür
    S = K.sorular(v, z, None, False)
    b = _bol(*v["gelir"])
    if b is not None and T.doviz:                                        # dövizle raporlayan: kendi TL'si TÜFE ile çevrildi
        S[1]["metin"] = f"son 12 ay satış, enflasyon düşülünce {'+' if b >= 1 else ''}{_y((b - 1) * 100)}"
    elif b is not None:
        S[1]["metin"] = f"son 12 ay satış, reel {'+' if b >= 1 else ''}{_y((b - 1) * 100)}"
    if b is not None:
        S[1]["sonuc"] = IYI if b >= 1.10 else ORTA if b >= 1 else ZAYIF
    S[2], S[4] = _saglam(v, z), _ucuz(kart, med, gyo)
    arti, eksi = K.notlar({**v, "hisse": (None, None)}, m, son, bugun or date.today())
    a, mc = v["artirim"][0], kart.get("market_cap_basic")
    if a and a > 0:
        eksi.insert(0, "Son 12 ayda bedelli sermaye artırımı var" + (f": piyasa değerinin {_y(a / mc * 100)} kadarı" if mc else ""))
    if v["net"][0] is not None and v["faaliyet"][0] is not None and v["net"][0] < 0 < v["faaliyet"][0]:
        eksi.append("Ana iş kâr ediyor ama net sonuç zarar: finansman gideri, kur ya da enflasyon düzeltmesi kârı yiyor")
    if gyo:
        eksi.append("GYO: net kâr gayrimenkul değerlemesini içerir; PD/DD daha anlamlıdır")
    if grup == "HOLDING":
        eksi.append("Holding: tablo farklı işlerin toplamıdır; sorular tek şirketteki kadar net değil")
    if T.doviz:
        eksi.append("Şirket dövizle raporluyor: büyümede kur etkisi de var")
    don, C = [], []
    for i in range(11, -1, -1):
        yy, qq = divmod(y * 4 + q - 1 - i, 4)
        C.append((yy, qq + 1))
    seri = {"donem": don, "satis": [], "marj": [], "sna": []}
    for yy, qq in C:
        g, f, o, c = (T.ceyrek(k, yy, qq) for k in ("3C", "3H", "4C", "4CAI"))
        if g is None:
            continue
        don.append(f"{yy}-{SON_GUN[qq]}")
        seri["satis"].append(round(g / 1e6, 1))
        seri["marj"].append(K._yz(_bol(f, g)))
        seri["sna"].append(round((o + c) / 1e6, 1) if None not in (o, c) else None)
    return {"donem": son, "para": "TRY", "dayanak": "son 12 ay" if v["gelir"][0] is not None else "eksik dönem", "sorular": S,
            "puan": {"piotroski": [pp, pn], "altman": z, "beneish": m}, "kosullar": pk, "arti": arti, "eksi": eksi,
            "seri": {**seri, "hisse": [None] * len(don)} if len(don) >= 4 else None}


# ---------------------------------------------------------------- sektör medyanı ve TÜFE (ağ; hata olursa öncekiyle devam)
def ozet(sym, ham, tufe):
    """fundamentals.json için düzeltilmiş son 12 ay: aynı ayın parasıyla ciro, net sonuç, serbest nakit ve reel büyüme."""
    T = Tablo(ham, tufe, sym in DOVIZ)
    if not T.son:
        return {}
    v = kalemler(T)
    b, m = _bol(*v["gelir"]), _bol(v["net"][0], v["gelir"][0])
    o = {"total_revenue_ttm": v["gelir"][0], "net_income_ttm": v["net"][0], "free_cash_flow_ttm": v["sna"][0],
         "total_revenue_yoy_growth_ttm": None if b is None else round((b - 1) * 100, 1), "net_margin": None if m is None else round(m * 100, 2)}
    return {**{k: x for k, x in o.items() if x is not None}, "growth_basis": "reel"} if b is not None else {}


def grup_of(rec, U):
    return U["stock_group"].get(rec.get("name")) or U["industry_group"].get(rec.get("industry")) or U["sector_group"].get(rec.get("sector"))


def medyanlar(rows, U):
    """({sembol: grup}, {grup: {fk, pd, n}}). En az 5 şirket yoksa medyan yazılmaz."""
    G, D = {}, {}
    for r in rows:
        g = grup_of(r, U)
        if not g:
            continue
        G[r["name"]] = g
        d = D.setdefault(g, {"fk": [], "pd": []})
        for k, c in (("fk", "price_earnings_ttm"), ("pd", "price_book_ratio")):
            if r.get(c) and r[c] > 0:
                d[k].append(r[c])
    return G, {g: {k: round(statistics.median(x), 2) if len(x) >= 5 else None for k, x in d.items()} for g, d in D.items()}


def tufe_guncelle(log=print):
    """TCMB'deki yeni ayları ekler. {ay: endeks} döner; kaynak yoksa mevcut tabloyla devam."""
    d = oku(TUFE) or {"endeks": {}}
    E = d["endeks"]
    try:
        from borsapy._providers.tcmb import TCMBProvider
        df = TCMBProvider().get_data("tufe")
        ay = {f"{i:%Y-%m}": float(r["MonthlyInflation"]) for i, r in df.iterrows() if r["MonthlyInflation"] == r["MonthlyInflation"]}
        n = 0
        while True:
            s = max(E)
            y, a = int(s[:4]), int(s[5:])
            yeni = f"{y + a // 12}-{a % 12 + 1:02d}"
            if yeni not in ay:
                break
            E[yeni], n = round(E[s] * (1 + ay[yeni] / 100), 2), n + 1
        if n:
            TUFE.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        log(f"TÜFE: {n} yeni ay, son {max(E)}")
    except Exception as e:  # noqa: BLE001
        log(f"TÜFE güncellenemedi ({type(e).__name__}: {str(e)[:80]}); son ay {max(E, default='yok')}")
    return E


def uret(ag=False, log=print):
    ham, fund, U = oku(MALI) or {}, (lambda f: {**(f.get("adaylar") or {}), **f.get("symbols", {})})(oku(FUND) or {}), oku(EVREN)
    eski = oku(OUT) or {}
    grup, med, tufe = eski.get("grup") or {}, eski.get("medyan") or {}, (oku(TUFE) or {}).get("endeks", {})
    if ag:
        tufe = tufe_guncelle(log)
        try:
            import tvscan
            rows = tvscan.screen([{"left": "market_cap_basic", "operation": "greater", "right": 1e9}],
                                 ["name", "sector", "industry", "price_earnings_ttm", "price_book_ratio"], market="turkey", types=["stock"], log=log)
            if rows:
                grup, med = medyanlar(rows, U)
        except Exception as e:  # noqa: BLE001
            log(f"sektör medyanı alınamadı: {type(e).__name__}")
    grup = {**grup, **GRUP_DUZ}
    out = {}
    for s, h in (ham.get("symbols") or {}).items():
        try:
            k = hesapla(s, h, tufe, fund.get(s), med.get(grup.get(s)), grup.get(s))
        except Exception as e:  # noqa: BLE001 — tek hisse karneyi düşürmesin
            log(f"  {s}: karne hata {type(e).__name__}: {e}")
            k = None
        if k:
            out[s] = {**k, "asof": (ham.get("updated") or "")[:10]}
    OUT.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                               "source": "İş Yatırım mali tabloları; TÜFE ile son bilanço ayının parasına çevrildi", "tufe_son": max(tufe, default=None),
                               "medyan": med, "grup": {s: grup[s] for s in out if s in grup}, "symbols": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    log(f"BIST karnesi: {len(out)} hisse, {sum(1 for m in med.values() if m.get('fk'))} sektör medyanı")
    return len(out)


if __name__ == "__main__":
    sys.exit(0 if uret() else 1)
