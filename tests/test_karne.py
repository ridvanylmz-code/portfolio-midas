"""scripts/karne.py: çeyrek türetme, son 12 ay, puanlar, beş soru, eksik veri."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import karne as K  # noqa: E402

CEY = [("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30")]


def e(val, end, start=None, filed="2026-11-01"):
    d = {"val": val, "end": end, "form": "10-Q", "filed": filed}
    if start:
        d["start"] = start
    return d


def akis(yillar):
    """{yıl: [q1..q4]} → üç aylık ilk üç çeyrek + yıllık + 9 aylık (4. çeyrek türetilmeli)."""
    r = []
    for y, q in yillar.items():
        for (a, b), v in zip(CEY, q):
            r.append(e(v, f"{y}-{b}", f"{y}-{a}"))
        if len(q) >= 3:
            r.append(e(sum(q[:3]), f"{y}-09-30", f"{y}-01-01"))
        if len(q) == 4:
            r.append(e(sum(q), f"{y}-12-31", f"{y}-01-01"))
    return r


def kumulatif(yillar):
    """Nakit akışı gibi yalnız yılbaşından birikmiş yazılan kalem."""
    r, son = [], ["03-31", "06-30", "09-30", "12-31"]
    for y, q in yillar.items():
        for i in range(len(q)):
            r.append(e(sum(q[:i + 1]), f"{y}-{son[i]}", f"{y}-01-01"))
    return r


def ani(a, b):
    return [e(a, "2026-09-30"), e(b, "2025-09-30")]


def facts(**ek):
    g = {
        "Revenues": akis({2024: [80, 80, 80, 80], 2025: [100, 100, 100, 100], 2026: [120, 130, 150]}),
        "NetIncomeLoss": akis({2024: [1, 1, 1, 1], 2025: [5, 5, 5, 5], 2026: [10, 12, 15]}),
        "OperatingIncomeLoss": akis({2024: [2, 2, 2, 2], 2025: [8, 8, 8, 8], 2026: [15, 18, 22]}),
        "GrossProfit": akis({2024: [40] * 4, 2025: [50] * 4, 2026: [65, 70, 85]}),
        "NetCashProvidedByUsedInOperatingActivities": kumulatif({2024: [3] * 4, 2025: [10] * 4, 2026: [20, 22, 25]}),
        "PaymentsToAcquirePropertyPlantAndEquipment": kumulatif({2024: [2] * 4, 2025: [2] * 4, 2026: [2, 2, 2]}),
        "Assets": ani(1000, 950), "AssetsCurrent": ani(600, 500), "LiabilitiesCurrent": ani(200, 200),
        "Liabilities": ani(300, 320), "StockholdersEquity": ani(700, 630), "RetainedEarningsAccumulatedDeficit": ani(300, 260),
        "CashAndCashEquivalentsAtCarryingValue": ani(250, 200),
    }
    g.update(ek)
    f = {k: {"units": {"USD": v}} for k, v in g.items() if v}
    f["WeightedAverageNumberOfSharesOutstandingBasic"] = {"units": {"shares": ek.get("hisse") or akis({2025: [100, 100, 100], 2026: [100, 100, 100]})}}
    f.pop("hisse", None)
    return {"facts": {"us-gaap": f}}


def test_dorduncu_ceyrek_ve_kumulatif_turetilir():
    q, u = K.ceyrekler(facts(), K.K["gelir"])
    assert u == "USD" and q["2025-12-31"] == 100
    n, _ = K.ceyrekler(facts(), K.K["nakit_akis"])
    assert (n["2026-03-31"], n["2026-06-30"], n["2026-09-30"], n["2025-12-31"]) == (20, 22, 25, 10)


def test_son12_ve_onceki12():
    assert K.akis(facts(), "gelir", "2026-09-30") == (500, 380)
    assert K.akis(facts(), "nakit_akis", "2026-09-30") == (77, 33)


def test_saglam_sirket():
    k = K.hesapla(facts(), 5000, date(2026, 12, 27))
    assert k["donem"] == "2026-09-30" and k["dayanak"] == "son 12 ay"
    assert [q["sonuc"] for q in k["sorular"]] == ["iyi", "iyi", "iyi", "iyi", "zayif"]
    assert k["puan"]["piotroski"] == [9, 9] and k["puan"]["altman"] > 2.6
    assert k["puan"]["beneish"] is None  # alacak, amortisman, gider yok: uydurulmaz
    assert k["seri"]["donem"][-1] == "2026-09-30" and k["seri"]["marj"][-1] == 14.7


def test_nakit_yakan_sirket_zayif_ve_ucuz_denmez():
    f = facts(NetIncomeLoss=akis({2024: [-50] * 4, 2025: [-50] * 4, 2026: [-80] * 3}), OperatingIncomeLoss=akis({2024: [-30] * 4, 2025: [-40] * 4, 2026: [-70] * 3}),
              NetCashProvidedByUsedInOperatingActivities=kumulatif({2024: [-30] * 4, 2025: [-40] * 4, 2026: [-90] * 3}))
    s = {q["soru"]: q for q in K.hesapla(f, 2000, date(2026, 12, 27))["sorular"]}
    assert s["Kârlı mı?"]["sonuc"] == s["Sağlam mı?"]["sonuc"] == s["İyileşiyor mu?"]["sonuc"] == "zayif"
    assert s["Ucuz mu?"]["sonuc"] == "yok"


def test_sulanma_ve_eski_bilanco_uyarisi():
    k = K.hesapla(facts(hisse=akis({2025: [100] * 3, 2026: [120] * 3})), None, date(2027, 9, 1))
    assert any("sulanıyor" in x for x in k["eksi"]) and any("günlük" in x for x in k["eksi"])
    assert k["puan"]["piotroski"][0] == 8


def test_eksik_veri_veri_yok_kalir():
    f = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": akis({2026: [10, 11, 12]})}}}}}
    k = K.hesapla(f, None, date(2026, 12, 27))
    assert all(q["sonuc"] == "yok" for q in k["sorular"]) and k["puan"] == {"piotroski": [0, 0], "altman": None, "beneish": None}
    assert K.hesapla({"facts": {}}) is None


def test_yillik_raporlayan_yabanci_sirket():
    y = lambda a, b: [e(a, "2025-12-31", "2025-01-01"), e(b, "2024-12-31", "2024-01-01")]  # noqa: E731
    f = {"facts": {"ifrs-full": {"Revenue": {"units": {"CAD": y(150, 200)}}, "ProfitLoss": {"units": {"CAD": y(-20, -10)}}}}}
    for t in f["facts"]["ifrs-full"].values():
        for r in t["units"]["CAD"]:
            r["form"] = "40-F"
    k = K.hesapla(f, 1000, date(2026, 12, 27))
    assert k["dayanak"] == "yıllık" and k["sorular"][1]["sonuc"] == "zayif" and k["sorular"][4]["sonuc"] == "yok" and k["seri"] is None
