#!/usr/bin/env python3
"""Şirket karnesi (ABD): SEC companyfacts → beş soru, üç puan, uyarılar, çeyrek serileri. Saf hesap; ağ yok.

fundamentals.py fetch --market us aynı companyfacts ile çağırır (ek SEC isteği yok) → docs/data/karne.json.
İlke: verisi olmayan soru 'veri yok' kalır, tahmin edilmez. Eşikler bilgi amaçlıdır, alım/satım kuralı değildir.
"""
from datetime import date, timedelta

from dilution import CAPEX, CASH, OCF, SHORT_INV, _duration_days, _entries, parse_date

G, I = "us-gaap", "ifrs-full"
K = {
    "gelir": [(G, "Revenues"), (G, "RevenueFromContractWithCustomerExcludingAssessedTax"), (G, "SalesRevenueNet"),
              (G, "RevenueFromContractWithCustomerIncludingAssessedTax"), (I, "Revenue")],
    "net": [(G, "NetIncomeLoss"), (G, "ProfitLoss"), (I, "ProfitLossAttributableToOwnersOfParent"), (I, "ProfitLoss")],
    "faaliyet": [(G, "OperatingIncomeLoss"), (I, "ProfitLossFromOperatingActivities")],
    "brut": [(G, "GrossProfit"), (I, "GrossProfit")],
    "maliyet": [(G, "CostOfRevenue"), (G, "CostOfGoodsAndServicesSold"), (I, "CostOfSales")],
    "nakit_akis": OCF, "yatirim": CAPEX,
    "hisse_odeme": [(G, "ShareBasedCompensation"), (I, "AdjustmentsForSharebasedPayments")],
    "amortisman": [(G, "DepreciationDepletionAndAmortization"), (G, "DepreciationAndAmortization"),
                   (G, "DepreciationAmortizationAndAccretionNet"), (G, "Depreciation")],
    "gider": [(G, "SellingGeneralAndAdministrativeExpense")],
}
B = {
    "varlik": [(G, "Assets"), (I, "Assets")],
    "donen": [(G, "AssetsCurrent"), (I, "CurrentAssets")],
    "kvyuk": [(G, "LiabilitiesCurrent"), (I, "CurrentLiabilities")],
    "yuk": [(G, "Liabilities"), (I, "Liabilities")],
    "ozkaynak": [(G, "StockholdersEquity"), (I, "EquityAttributableToOwnersOfParent"), (I, "Equity")],
    "ozkaynak_tum": [(G, "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"), (I, "Equity")],
    "gecmis_kar": [(G, "RetainedEarningsAccumulatedDeficit"), (I, "RetainedEarnings")],
    "alacak": [(G, "AccountsReceivableNetCurrent"), (G, "ReceivablesNetCurrent")],
    "duran": [(G, "PropertyPlantAndEquipmentNet"),
              (G, "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization")],
    "serefiye": [(G, "Goodwill"), (I, "Goodwill")],
    "nakit": CASH, "kv_yatirim": SHORT_INV,
}
HISSE = [(G, "WeightedAverageNumberOfSharesOutstandingBasic"),
         (G, "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"), (I, "WeightedAverageShares")]


def _gun(a, b):
    return abs((parse_date(a) - parse_date(b)).days)


def ceyrekler(facts, keys, turet=True):
    """({dönem sonu: çeyrek değeri}, birim). Doğrudan 3 aylık kayıt; yoksa aynı başlangıçlı kümülatiflerin farkı (4. çeyrek dahil)."""
    rows, unit, _ = _entries(facts, keys, instant=False)
    q = {e["end"]: e["val"] for e in rows if 80 <= _duration_days(e) <= 100}
    if turet:
        for e in rows:
            if e["end"] in q or not 170 <= _duration_days(e) <= 380:
                continue
            onceki = [p for p in rows if p["start"] == e["start"] and 80 <= _gun(p["end"], e["end"]) <= 100]
            if onceki:
                q[e["end"]] = e["val"] - onceki[0]["val"]
    return q, unit


def _bul(d, hedef, tol=15):
    """hedef tarihine en yakın kayıt (±tol gün)."""
    c = [k for k in d if _gun(k, hedef) <= tol]
    return min(c, key=lambda k: _gun(k, hedef)) if c else None


def son12(q, son):
    """son ile biten ardışık dört çeyreğin toplamı; biri eksikse None."""
    t, x = 0, son
    for i in range(4):
        k = _bul(q, x)
        if k is None:
            return None
        t += q[k]
        x = (parse_date(k) - timedelta(days=91)).isoformat()
    return t


def _geri(iso, gun=365):
    return (parse_date(iso) - timedelta(days=gun)).isoformat()


def akis(facts, ad, son):
    """(son 12 ay, önceki 12 ay). Çeyrekten kurulamazsa aynı tarihli yıllık kayıt; o da yoksa None."""
    q, _ = ceyrekler(facts, K[ad])
    rows, _, _ = _entries(facts, K[ad], instant=False)
    yil = {e["end"]: e["val"] for e in rows if 340 <= _duration_days(e) <= 380}

    def al(t):
        v = son12(q, t)
        if v is None:
            k = _bul(yil, t)
            v = yil[k] if k else None
        return v
    return al(son), al(_geri(son))


def bilanco(facts, ad, son):
    rows, _, _ = _entries(facts, B[ad], instant=True)
    d = {e["end"]: e["val"] for e in rows}

    def al(t):
        k = _bul(d, t, 7)
        return d[k] if k else None
    return al(son), al(_geri(son))


def _bol(a, b):
    return a / b if a is not None and b is not None and b > 0 else None


def _yz(x, k=1):
    return None if x is None else round(x * 100, k)


def _y(x, k=0):
    """Türkçe yüzde: −%12,3"""
    s = f"{abs(x):.{k}f}".replace(".", ",")
    return ("−" if x < 0 and float(f"{abs(x):.{k}f}") else "") + "%" + s


def _s(x, k=1):
    return f"{x:.{k}f}".replace(".", ",").replace("-", "−")


def topla(facts):
    """Bütün kalemler: {ad: (şimdi, bir yıl önce)}, dönem sonu, birim."""
    q, unit = ceyrekler(facts, K["gelir"])
    rows, unit2, _ = _entries(facts, K["gelir"], instant=False)
    sonlar = [t for t in q] + [e["end"] for e in rows if 340 <= _duration_days(e) <= 380]
    if not sonlar:
        return None
    son = max(sonlar)
    v = {ad: akis(facts, ad, son) for ad in K}
    v.update({ad: bilanco(facts, ad, son) for ad in B})
    if v["brut"][0] is None:
        v["brut"] = tuple(g - m if g is not None and m is not None else None for g, m in zip(v["gelir"], v["maliyet"]))
    if v["yuk"][0] is None:   # 'Liabilities' yazmayan şirket: varlık − özkaynak
        oz = v["ozkaynak_tum"] if v["ozkaynak_tum"][0] is not None else v["ozkaynak"]
        v["yuk"] = tuple(a - o if a is not None and o is not None else None for a, o in zip(v["varlik"], oz))
    v["sna"] = tuple(o - c if o is not None and c is not None else None for o, c in zip(v["nakit_akis"], v["yatirim"]))
    hs, _ = ceyrekler(facts, HISSE, turet=False)
    k0, k1 = _bul(hs, son), _bul(hs, _geri(son))
    v["hisse"] = (hs[k0] if k0 else None, hs[k1] if k1 else None)
    return v, son, (unit or unit2 or "USD").split("/")[0], bool(_bul(q, son))


# ---------------------------------------------------------------- puanlar
def piotroski(v):
    """(puan, ölçülebilen koşul sayısı, [[koşul, sonuç]]). Dönem sonu varlıkla, son 12 ayla hesaplanır."""
    c = []

    def ekle(ad, x):
        c.append([ad, x])

    def artti(a):
        return None if None in a else a[0] > a[1]
    roa = tuple(_bol(n, a) for n, a in zip(v["net"], v["varlik"]))
    cari = tuple(_bol(a, b) for a, b in zip(v["donen"], v["kvyuk"]))
    borc = tuple(_bol(a, b) for a, b in zip(v["yuk"], v["varlik"]))
    brm = tuple(_bol(a, b) for a, b in zip(v["brut"], v["gelir"]))
    dev = tuple(_bol(a, b) for a, b in zip(v["gelir"], v["varlik"]))
    n, o = v["net"][0], v["nakit_akis"][0]
    ekle("Net kâr artıda", None if n is None else n > 0)
    ekle("Faaliyet nakdi artıda", None if o is None else o > 0)
    ekle("Varlık kârlılığı arttı", artti(roa))
    ekle("Nakit akışı kârdan yüksek", None if None in (n, o) else o > n)
    ekle("Yükümlülük oranı azaldı", artti(borc[::-1]))
    ekle("Cari oran arttı", artti(cari))
    ekle("Hisse sayısı artmadı", None if None in v["hisse"] else v["hisse"][0] <= v["hisse"][1] * 1.002)
    ekle("Brüt marj arttı", artti(brm))
    ekle("Varlık devir hızı arttı", artti(dev))
    var = [x for _, x in c if x is not None]
    return sum(var), len(var), c


def altman(v):
    """Altman Z'' (imalat dışı şirketler için sürüm; piyasa değeri kullanmaz). >2,6 güvenli, <1,1 riskli."""
    a = v["varlik"][0]
    f = [v["donen"][0], v["kvyuk"][0], v["gecmis_kar"][0], v["faaliyet"][0], v["ozkaynak"][0], v["yuk"][0]]
    if not a or None in f or f[5] <= 0:
        return None
    return round(6.56 * (f[0] - f[1]) / a + 3.26 * f[2] / a + 6.72 * f[3] / a + 1.05 * f[4] / f[5], 2)


def beneish(v):
    """Beneish M (8 değişken). > −1,78: kâr kalitesi incelenmeli. Hızlı büyüyende yanlış alarm sıktır."""
    try:
        s, r, m, d, p, dp, g, y = (v[k] for k in ("gelir", "alacak", "brut", "donen", "duran", "amortisman", "gider", "yuk"))
        a = v["varlik"]
        if any(None in x for x in (s, r, m, d, p, dp, g, y, a)) or v["net"][0] is None or v["nakit_akis"][0] is None:
            return None
        dsri = (r[0] / s[0]) / (r[1] / s[1])
        gmi = (m[1] / s[1]) / (m[0] / s[0])
        if gmi <= 0:
            return None
        aqi = (1 - (d[0] + p[0]) / a[0]) / (1 - (d[1] + p[1]) / a[1])
        sgi = s[0] / s[1]
        depi = (dp[1] / (dp[1] + p[1])) / (dp[0] / (dp[0] + p[0]))
        sgai = (g[0] / s[0]) / (g[1] / s[1])
        lvgi = (y[0] / a[0]) / (y[1] / a[1])
        tata = (v["net"][0] - v["nakit_akis"][0]) / a[0]
        return round(-4.84 + .92 * dsri + .528 * gmi + .404 * aqi + .892 * sgi + .115 * depi - .172 * sgai
                     + 4.679 * tata - .327 * lvgi, 2)
    except ZeroDivisionError:
        return None


# ---------------------------------------------------------------- beş soru
IYI, ORTA, ZAYIF, YOK = "iyi", "orta", "zayif", "yok"


def _soru(ad, sonuc, metin):
    return {"soru": ad, "sonuc": sonuc, "metin": metin}


def sorular(v, z, mcap, ayni_para, dayanak="son 12 ay", ceyrek=None):
    s = v["gelir"]
    out = []
    # 1 kârlılık
    nm, fm, bm = _bol(v["net"][0], s[0]), _bol(v["faaliyet"][0], s[0]), _bol(v["brut"][0], s[0])
    if nm is None:
        out.append(_soru("Kârlı mı?", YOK, "Kâr verisi yok"))
    else:
        r = (IYI if nm > 0 and fm > 0 else ZAYIF if nm <= 0 and fm <= 0 else ORTA) if fm is not None else (ORTA if nm > 0 else ZAYIF)
        p = [f"net marj {_y(nm * 100, 1)}"] + ([f"faaliyet marjı {_y(fm * 100, 1)}"] if fm is not None else []) + \
            ([f"brüt marj {_y(bm * 100)}"] if bm is not None else [])
        out.append(_soru("Kârlı mı?", r, " · ".join(p)))
    # 2 büyüme
    b = _bol(s[0], s[1])
    etiket = "yıllık satış" if dayanak == "yıllık" else "son 12 ay satış"
    if b is None and ceyrek:   # önceki 12 ay yoksa son çeyrek / geçen yılın aynı çeyreği
        b, etiket = ceyrek, "son çeyrek satış, yıllık"
    if b is None:
        out.append(_soru("Büyüyor mu?", YOK, "Önceki dönem kurulamadı"))
    else:
        b = (b - 1) * 100
        out.append(_soru("Büyüyor mu?", IYI if b >= 15 else ORTA if b >= 5 else ZAYIF, f"{etiket} {'+' if b >= 0 else ''}{_y(b)}"))
    # 3 sağlamlık
    likit = None if v["nakit"][0] is None else v["nakit"][0] + (v["kv_yatirim"][0] or 0)
    sna, cari = v["sna"][0], _bol(v["donen"][0], v["kvyuk"][0])
    omur = likit / (-sna / 4) if likit is not None and sna is not None and sna < 0 else None
    p, kotu, iyi = [], 0, 0
    if omur is not None:
        p.append(("nakit bu harcama hızıyla 1 çeyrekten az yeter" if omur < 1 else f"nakit bu harcama hızıyla yaklaşık {_s(omur, 0)} çeyrek yeter") if omur < 20
                 else "nakit bu harcama hızıyla 5 yıldan uzun yeter")
        kotu += omur < 4
        iyi += omur >= 8
    elif sna is not None:
        p.append("nakit üretiyor")
        iyi += 1
    if cari is not None:
        p.append(f"cari oran {_s(cari)}")
        kotu += cari < 1
        iyi += cari >= 1.5
    if z is not None:
        p.append(f"Altman {_s(z)}")
        kotu += z < 1.1
        iyi += z > 2.6
    n = (sna is not None) + (cari is not None) + (z is not None)
    if n < 2:
        out.append(_soru("Sağlam mı?", YOK, " · ".join(p) or "Bilanço verisi yetersiz"))
    else:
        out.append(_soru("Sağlam mı?", ZAYIF if kotu >= 2 or (omur is not None and omur < 4) else IYI if iyi == n else ORTA, " · ".join(p)))
    # 4 iyileşme
    fo, so = _bol(v["faaliyet"][1], s[1]), _bol(v["sna"][1], s[1])
    sm = _bol(sna, s[0])
    d = []
    if None not in (fm, fo):
        d.append(("faaliyet marjı", (fm - fo) * 100))
    if None not in (sm, so):
        d.append(("serbest nakit marjı", (sm - so) * 100))
    if not d:
        out.append(_soru("İyileşiyor mu?", YOK, "Geçen yıl verisi yok"))
    else:
        yon = [1 if x >= 1 else -1 if x <= -1 else 0 for _, x in d]
        r = IYI if sum(yon) > 0 and min(yon) >= 0 else ZAYIF if sum(yon) < 0 and max(yon) <= 0 else ORTA
        out.append(_soru("İyileşiyor mu?", r, " · ".join(f"{a} {'+' if x >= 0 else '−'}{_s(abs(x))} puan" for a, x in d)))
    # 5 fiyat
    if not mcap or not ayni_para or not s[0] or s[0] <= 0:
        out.append(_soru("Ucuz mu?", YOK, "Piyasa değeri ile bilanço eşlenemedi"))
    else:
        fs = mcap / s[0]
        fk = mcap / v["net"][0] if v["net"][0] and v["net"][0] > 0 else None
        temiz = sna - (v["hisse_odeme"][0] or 0) if sna is not None else None   # çalışana verilen hisse gerçek giderdir
        sv = temiz / mcap * 100 if temiz is not None and temiz > 0 else None
        p = [f"F/S {_s(fs)}"] + ([f"F/K {_s(fk, 0)}"] if fk else ["F/K yok (zarar)"]) + ([f"nakit verimi {_y(sv, 1)} (hisse ödemesi düşülmüş)"] if sv else [])
        if (fk and fk < 18) or (sv and sv > 6):
            r = IYI
        elif (fk and fk < 35) or (sv and sv > 2.5):
            r = ORTA
        elif fk or sv or fs > 8:
            r = ZAYIF
        else:
            r = YOK
            p.append("kâr yok, ucuz denemez")
        out.append(_soru("Ucuz mu?", r, " · ".join(p)))
    return out


def notlar(v, m, son, bugun):
    """(güçlü yönler, uyarılar): yalnız sayıyla kanıtlanan cümleler."""
    arti, eksi = [], []
    s, h = v["gelir"], v["hisse"]
    yas = (bugun - parse_date(son)).days
    if yas > 200:
        eksi.append(f"Bilanço {yas} günlük; güncel durumu göstermeyebilir")
    if None not in h and h[1] > 0:
        d = (h[0] / h[1] - 1) * 100
        if d > 60:
            eksi.append(f"Hisse sayısı bir yılda +{_y(d)} (halka arz, birleşme ya da bölünme etkisi olabilir)")
        elif d > 5:
            eksi.append(f"Hisse sayısı bir yılda +{_y(d, 1)}: payın sulanıyor")
        elif d < -1:
            arti.append(f"Hisse sayısı bir yılda {_y(d, 1)}: geri alım")
    o = _bol(v["hisse_odeme"][0], s[0])
    if o is not None and o > .15:
        eksi.append(f"Çalışana hisse ödemesinin satışa oranı {_y(o * 100)}; nakit akışını olduğundan iyi gösterir")
    n, oc, f = v["net"][0], v["nakit_akis"][0], v["faaliyet"][0]
    if None not in (n, oc) and n > 0 and oc < n * .7:
        eksi.append("Kâr nakde dönüşmüyor: faaliyet nakdi kârın %70'inden az")
    if None not in (n, f) and n > 0 and n > max(f, 0) * 1.5:
        eksi.append("Net kâr faaliyet kârının çok üstünde: tek seferlik gelir olabilir")
    g, a = v["serefiye"], v["varlik"]
    if g[0] is not None and a[0] and g[0] - (g[1] or 0) > .1 * a[0]:
        eksi.append("Son bir yılda büyük satın alma var: büyümenin bir kısmı satın alınmış olabilir")
    if m is not None and m > -1.78:
        eksi.append(f"Beneish {_s(m, 2)} (sınır −1,78): kâr kalitesine bak; hızlı büyüyende yanlış alarm olabilir")
    if v["sna"][0] is not None and s[0] and v["sna"][0] / s[0] > .15:
        arti.append(f"Serbest nakdin satışa oranı yüksek: {_y(v['sna'][0] / s[0] * 100)}")
    bm = tuple(_bol(x, y) for x, y in zip(v["brut"], s))
    if None not in bm and bm[0] - bm[1] >= .02:
        arti.append(f"Brüt marj bir yılda +{_s((bm[0] - bm[1]) * 100)} puan")
    if None not in bm and bm[0] - bm[1] <= -.02:
        eksi.append(f"Brüt marj bir yılda −{_s((bm[1] - bm[0]) * 100)} puan")
    return arti, eksi


def seriler(facts, son, n=12):
    """Son n çeyrek: satış (mn), faaliyet marjı %, serbest nakit akışı (mn), hisse (mn)."""
    q = {k: ceyrekler(facts, K[k])[0] for k in ("gelir", "faaliyet", "nakit_akis", "yatirim")}
    hs, _ = ceyrekler(facts, HISSE, turet=False)
    don = sorted(k for k in q["gelir"] if k <= son)[-n:]

    def al(d, t):
        k = _bul(d, t, 7)
        return d[k] if k else None
    out = {"donem": don, "satis": [], "marj": [], "sna": [], "hisse": []}
    for t in don:
        g, f, o, c, h = q["gelir"][t], al(q["faaliyet"], t), al(q["nakit_akis"], t), al(q["yatirim"], t), al(hs, t)
        out["satis"].append(round(g / 1e6, 1))
        out["marj"].append(_yz(_bol(f, g)))
        out["sna"].append(round((o - c) / 1e6, 1) if None not in (o, c) else None)
        out["hisse"].append(round(h / 1e6, 1) if h else None)
    return out if len(don) >= 4 else None


def hesapla(facts, mcap=None, bugun=None):
    """companyfacts → karne sözlüğü; gelir verisi hiç yoksa None."""
    t = topla(facts)
    if not t:
        return None
    v, son, para, ceyrek = t
    p, pn, pk = piotroski(v)
    z, m = altman(v), beneish(v)
    arti, eksi = notlar(v, m, son, bugun or date.today())
    q, _ = ceyrekler(facts, K["gelir"])
    a, b = _bul(q, son), _bul(q, _geri(son))
    dayanak = "son 12 ay" if ceyrek and son12(q, son) is not None else "yıllık"
    return {"donem": son, "para": para, "dayanak": dayanak,
            "sorular": sorular(v, z, mcap, para == "USD", dayanak, _bol(q[a], q[b]) if a and b else None),
            "puan": {"piotroski": [p, pn], "altman": z, "beneish": m}, "kosullar": pk,
            "arti": arti, "eksi": eksi, "seri": seriler(facts, son)}
