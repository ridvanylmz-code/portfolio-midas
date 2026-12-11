"""scripts/fundamentals.py saf hesapları: İş Yatırım kümülatif çeyrekleri, satır eşleme, EDGAR TTM."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import fundamentals as F  # noqa: E402
import build_analysis as BA  # noqa: E402

COLS = ["2026Q3", "2026Q2", "2026Q1", "2025Q4", "2025Q3", "2025Q2", "2025Q1", "2024Q4", "2024Q3"]


def df(rows):
    return pd.DataFrame({c: [r[1][i] for r in rows] for i, c in enumerate(COLS)}, index=[r[0] for r in rows])


# Kümülatif (KAP biçimi): 2025 FY 400, 2025 9A 300; 2026 9A 390 → TTM = 390 + 400 − 300 = 490
INC = df([
    ("Satış Gelirleri", [390, 250, 120, 400, 300, 190, 90, 320, 240]),
    ("BRÜT KAR (ZARAR)", [90, 60, 30, 100, 70, 45, 20, 80, 60]),
    ("Ana Ortaklık Payları", [39, 25, 12, 40, 30, 19, 9, 32, 24]),
])
BAL = df([
    ("Finansal Borçlar", [50] * 9),          # kısa vadeli
    ("Ticari Borçlar", [10] * 9),
    ("Finansal Borçlar", [70] * 9),          # uzun vadeli (aynı ad, toplanmalı)
    ("Ana Ortaklığa Ait Özkaynaklar", [300] * 9),
    ("Özkaynaklar", [320] * 9),
])
CF = df([("Serbest Nakit Akım", [30, 20, 10, 35, 25, 15, 5, 30, 20])])


def test_norm_turkish():
    assert F.norm("Ana Ortaklığa Ait Özkaynaklar") == "ana ortakliga ait ozkaynaklar"
    assert F.norm("İŞLETME FAALİYETLERİNDEN") == "isletme faaliyetlerinden"


def test_cumulative_detect():
    assert F.is_cumulative(F.series(INC, "revenue")) is True
    disc = {"2026Q1": 100, "2026Q2": 110, "2026Q3": 105}
    assert F.is_cumulative(disc) is False


def test_ttm_cumulative_and_discrete():
    s = F.series(INC, "revenue")
    assert F.ttm_at(s, 2026, 3) == 490
    assert F.ttm_at(s, 2025, 4) == 400
    d = {"2026Q3": 1, "2026Q2": 2, "2026Q1": 3, "2025Q4": 4}
    assert F.ttm_at(d, 2026, 3, cumulative=False) == 10
    assert F.ttm_at({"2026Q3": 1}, 2026, 3) is None


def test_fin_debt_rows_summed_and_equity_parent_first():
    assert F.series(BAL, "fin_debt")["2026Q3"] == 120
    assert F.series(BAL, "equity")["2026Q3"] == 300


def test_bist_compute():
    divs = pd.DataFrame({"TotalDividend": [20.0, 50.0]},
                        index=pd.to_datetime(["2026-06-01", "2025-01-10"]))
    r = F.bist_compute({"market_cap": 1000, "pe_ratio": 5.5, "pb_ratio": 1.2, "net_debt": 80},
                       {"target_price": 12.5, "recommendation": "AL"}, INC, BAL, CF, divs, ref=date(2026, 12, 11))
    assert r["period"] == "2026/9"
    assert r["total_revenue_ttm"] == 490
    assert r["net_income_ttm"] == 39 + 40 - 30
    # önceki TTM (2025/9) = 300 + 320 − 240 = 380 → büyüme %28,9
    assert r["total_revenue_yoy_growth_ttm"] == pytest.approx(28.9, abs=0.05)
    assert r["free_cash_flow_ttm"] == 30 + 35 - 25
    assert r["debt_to_equity"] == pytest.approx(0.4)
    assert r["return_on_equity"] == pytest.approx(49 / 300 * 100, abs=0.01)
    assert r["dividends_yield"] == 2.0            # yalnız son 365 gün
    assert r["price_target_1y"] == 12.5 and r["market_cap_basic"] == 1000


def test_bist_compute_empty_sources():
    r = F.bist_compute({"market_cap": 1000, "pe_ratio": None}, None, None, None, None, None)
    assert r == {"cumulative": True, "market_cap_basic": 1000}


def test_merge_fund_and_fundamental_block():
    tv = {"type": "stock", "close": 10.0, "market_cap_basic": 1, "price_target_1y": None, "earnings_release_next_date": None}
    f = {"market_cap_basic": 2e9, "price_earnings_ttm": 7.25, "price_target_1y": 13.0, "period": "2026/9"}
    m = BA.merge_fund(tv, f)
    blk = BA.fundamental("XYZ", m)
    keys = dict(blk["metrics"])
    assert keys["Piyasa değeri"] == "₺2,00 mlr"
    assert keys["F/K (TTM)"] == "7,3" or keys["F/K (TTM)"] == "7,2"
    assert keys["Dönem"].startswith("2026/9")
    assert "İş Yatırım verisi" in blk["fair_value"]
    assert BA.merge_fund(tv, None) is tv


# ---------------------------------------------------------------- ABD / EDGAR
def fact(val, start, end, form="10-Q", filed="2026-11-01"):
    e = {"val": val, "end": end, "form": form, "filed": filed}
    if start:
        e["start"] = start
    return e


FACTS = {"facts": {
    "us-gaap": {
        "Revenues": {"units": {"USD": [
            fact(1000, "2025-01-01", "2025-12-31", "10-K", "2026-02-20"),
            fact(700, "2025-01-01", "2025-09-30"),
            fact(900, "2026-01-01", "2026-09-30"),
        ]}},
        "NetIncomeLoss": {"units": {"USD": [
            fact(100, "2025-01-01", "2025-12-31", "10-K", "2026-02-20"),
            fact(70, "2025-01-01", "2025-09-30"),
            fact(90, "2026-01-01", "2026-09-30"),
        ]}},
        "StockholdersEquity": {"units": {"USD": [fact(400, None, "2026-09-30")]}},
        "LongTermDebtNoncurrent": {"units": {"USD": [fact(150, None, "2026-09-30")]}},
        "LongTermDebtCurrent": {"units": {"USD": [fact(50, None, "2026-09-30")]}},
        "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": [
            fact(200, "2025-01-01", "2025-12-31", "10-K", "2026-02-20"),
            fact(150, "2025-01-01", "2025-09-30"),
            fact(160, "2026-01-01", "2026-09-30"),
        ]}},
        "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [fact(300, None, "2026-09-30")]}},
    },
    "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [fact(10, None, "2026-10-25")]}}},
}}


def test_us_compute_edgar_only():
    r = F.us_compute(FACTS, price=60.0)
    assert r["total_revenue_ttm"] == 1200          # 1000 + 900 − 700
    assert r["net_income_ttm"] == 120
    assert r["total_revenue_yoy_growth_ttm"] == pytest.approx(28.6, abs=0.05)
    assert r["net_margin"] == 10.0
    assert r["free_cash_flow_ttm"] == 210
    assert r["debt_to_equity"] == 0.5
    assert r["market_cap_basic"] == 600
    assert r["price_earnings_ttm"] == 5.0
    assert r["price_book_ratio"] == 1.5
    assert r["period"] == "2026-09-30"


def test_us_compute_fmp_overrides():
    r = F.us_compute(FACTS, price=60.0, fmp={"market_cap": 1200, "price_target_1y": 80.0, "target_src": "FMP",
                                              "earnings_release_next_date": "2027-02-20", "earn_src": "FMP"})
    assert r["market_cap_basic"] == 1200 and r["price_earnings_ttm"] == 10.0
    assert r["price_target_1y"] == 80.0 and r["earnings_release_next_date"] == "2027-02-20"


def test_us_block_keeps_old_target_when_missing():
    old = {"metrics": [["Sonraki bilanço", "16 Kas 2026 (TradingView takvimi)"]], "fair_value": "Eski not", "target_price": 50}
    b = F.us_block({"total_revenue_ttm": 1.2e9, "asof": "2026-12-11", "period": "2026-09-30"}, old)
    assert b["target_price"] == 50 and b["fair_value"] == "Eski not"
    assert dict(b["metrics"])["Gelir (TTM)"] == "$1,20 mlr"
    assert dict(b["metrics"])["Sonraki bilanço"].startswith("16 Kas")
    b2 = F.us_block({"price_target_1y": 70.5, "target_src": "FMP", "asof": "2026-12-11",
                     "earnings_release_next_date": "2027-02-20", "earn_src": "FMP"}, old)
    assert b2["target_price"] == 70.5 and "FMP" in b2["fair_value"] and b2["earn_date"] == "2027-02-20"


def test_apply_us_rewrites_note(tmp_path, monkeypatch):
    an = {"updated": "2026-12-05", "note": "Fiyatlar X; temel veriler bu araçtan gelmiyor, önceki (Kasım ortası) değerler korundu.",
          "tickers": {"AAA": {"fundamental": {"metrics": [], "fair_value": "x"}}}}
    fd = {"updated": "2026-12-11T16:00:00+00:00", "source": "SEC EDGAR companyfacts",
          "symbols": {"AAA": {"net_income_ttm": -5e6, "asof": "2026-12-11"}}}
    ap, fp = tmp_path / "a.json", tmp_path / "f.json"
    ap.write_text(json.dumps(an), encoding="utf-8")
    fp.write_text(json.dumps(fd), encoding="utf-8")
    monkeypatch.setitem(F.ANALYSIS, "us", ap)
    monkeypatch.setitem(F.OUT, "us", fp)
    assert F.apply("us") == 0
    out = json.loads(ap.read_text(encoding="utf-8"))
    assert "korundu" not in out["note"]
    assert out["note"].endswith("Temel veriler: SEC EDGAR companyfacts, 11 Ara 2026 çekildi.")
    assert dict(out["tickers"]["AAA"]["fundamental"]["metrics"])["Net sonuç (TTM)"] == "−$5,00 mn"
    assert F.apply("us") == 0  # ikinci çalıştırma notu çoğaltmaz
    out2 = json.loads(ap.read_text(encoding="utf-8"))
    assert out2["note"].count("Temel veriler:") == 1


def test_quarter_periods_december():
    p = F.quarter_periods(date(2026, 12, 11), 6)
    assert p[0] == (2026, 9) and p[3] == (2025, 12) and p[5] == (2025, 6)


def test_mali_frames_split_and_duplicate_names():
    items = [{"itemCode": "3C", "itemDescTr": "Satış Gelirleri", "_v": "100"},
             {"itemCode": "2BA", "itemDescTr": "Finansal Borçlar", "_v": "5"},
             {"itemCode": "2BB", "itemDescTr": "Finansal Borçlar", "_v": "7"},
             {"itemCode": "2N", "itemDescTr": "Ana Ortaklığa Ait Özkaynaklar", "_v": "50"},
             {"itemCode": "4C", "itemDescTr": "Serbest Nakit Akım", "_v": None}]
    inc, bal, cf = F.mali_frames({"2026Q3": items, "2026Q2": items})
    assert list(inc.columns) == ["2026Q3", "2026Q2"]
    assert F.series(inc, "revenue")["2026Q3"] == 100
    assert F.series(bal, "fin_debt")["2026Q3"] == 12
    assert F.series(cf, "fcf") == {}


def test_shares_out_multiclass():
    fx = {"facts": {"dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
        {"val": 100, "end": "2026-10-30", "accn": "A1", "filed": "2026-11-05"},
        {"val": 40, "end": "2026-10-30", "accn": "A1", "filed": "2026-11-05"},
        {"val": 90, "end": "2026-07-30", "accn": "A0", "filed": "2026-08-05"}]}}}}}
    assert F.shares_out(fx) == 140
