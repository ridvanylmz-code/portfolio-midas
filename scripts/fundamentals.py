#!/usr/bin/env python3
"""Temel veri (bilanço, gelir, oranlar, analist hedefi) — TradingView'dan bağımsız.

TradingView bağlayıcısı temel sütunları vermiyor; fiyat ve teknik veri TradingView'da kalır,
temel veri buradan gelir:

  BIST → İş Yatırım (borsapy kütüphanesi üzerinden; anahtarsız)
         şirket kartı: piyasa değeri, F/K, PD/DD, net borç · analist hedefi
         mali tablolar (çeyreklik, kümülatif): gelir, net kâr, SNA, özkaynak, finansal borç · temettü
  ABD  → SEC EDGAR companyfacts (resmî, anahtarsız; SEC_USER_AGENT)
         + FMP (FMP_API_KEY varsa): piyasa değeri, analist hedefi, sonraki bilanço tarihi
         + Finnhub (FINNHUB_API_KEY varsa): sonraki bilanço tarihi yedeği

Komutlar:
  python scripts/fundamentals.py fetch --market bist|us    → bist/fundamentals.json | docs/data/fundamentals.json
  python scripts/fundamentals.py apply --market bist|us    → analysis.json'daki 'fundamental' bloklarını yeniler
  python scripts/fundamentals.py rows THYAO                → İş Yatırım satır adlarını yazar (eşleme hatası ayıklama)

Bir hisse okunamazsa önceki değeri kendi tarihiyle korunur ('stale': true); sessizce eskimez.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

OUT = {"bist": ROOT / "bist" / "fundamentals.json", "us": ROOT / "docs" / "data" / "fundamentals.json"}
ANALYSIS = {"bist": ROOT / "docs" / "bist" / "data" / "analysis.json", "us": ROOT / "docs" / "data" / "analysis.json"}
SYMBOLS = {"bist": ROOT / "docs" / "bist" / "data" / "symbols.json", "us": ROOT / "docs" / "data" / "symbols.json"}
KARNE = ROOT / "docs" / "data" / "karne.json"
MALI = ROOT / "bist" / "mali.json"
SNAPSHOT = ROOT / "bist" / "tv_snapshot.json"
AY = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def today():
    return datetime.now(timezone.utc).date()


def tr_day(iso):
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {AY[d.month - 1]} {d.year}"


def rd(x, k=4):
    return None if x is None else round(float(x), k)


def load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


# ================================================================ BIST (İş Yatırım / borsapy)
_TR = str.maketrans("İIıŞşĞğÜüÖöÇç", "iiissgguuoocc")


def norm(s):
    s = str(s).translate(_TR).lower()
    return re.sub(r"[^a-z0-9/]+", " ", s).strip()


# İş Yatırım XI_29 (sanayi) satır adları; ilk eşleşen kullanılır. Bulunamazsa 'rows' komutuyla bakılır.
ROW = {
    "revenue": ["satis gelirleri", "hasilat"],
    "net_income": ["ana ortaklik paylari", "ana ortakliga ait", "net donem kari", "donem kari zarari", "donem net kari"],
    "equity": ["ana ortakliga ait ozkaynaklar", "ozkaynaklar"],
    "fin_debt": ["finansal borclar"],          # kısa + uzun vadeli ayrı satırlar: toplanır
    "ocf": ["isletme faaliyetlerinden", "faaliyetlerden elde edilen nakit"],
    "capex": ["maddi ve maddi olmayan duran varlik alim", "maddi duran varlik alim", "yatirim harcamalari"],
    "fcf": ["serbest nakit akim", "serbest nakit akisi"],
}
SUM_ROWS = {"fin_debt"}


def pick_rows(df, key):
    """DataFrame (index = satır adı) → eşleşen satır(lar). SUM_ROWS için tüm eşleşenler, diğerlerinde ilki."""
    if df is None or getattr(df, "empty", True):
        return []
    names = [(i, norm(n)) for i, n in enumerate(df.index)]
    for pat in ROW[key]:
        hit = [i for i, n in names if n.startswith(pat)]
        if hit:
            return hit if key in SUM_ROWS else hit[:1]
    return []


def series(df, key):
    """{'2026Q3': değer, ...} (SUM_ROWS toplanır)."""
    idx = pick_rows(df, key)
    if not idx:
        return {}
    out = {}
    for c in df.columns:
        vals = []
        for i in idx:
            v = df.iloc[i][c]
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
            if v == v:  # NaN değil
                vals.append(v)
        if vals:
            out[str(c)] = sum(vals)
    return out


def _yq(col):
    m = re.match(r"(\d{4})Q(\d)", col)
    return (int(m.group(1)), int(m.group(2))) if m else None


def is_cumulative(rev):
    """İş Yatırım çeyreklik tabloları yılbaşından kümülatiftir (KAP biçimi). Gelir serisinden doğrula:
    kümülatifte aynı yıl içinde Q1 < Q2 < Q3 < Q4 ve Q4 ≈ 4×Q1 düzeyinde olur."""
    by = {}
    for c, v in rev.items():
        k = _yq(c)
        if k:
            by.setdefault(k[0], {})[k[1]] = v
    for y in sorted(by, reverse=True):
        q = by[y]
        if all(i in q for i in (1, 2, 3)) and q[1] > 0:
            return q[2] > 1.5 * q[1] and q[3] > 1.2 * q[2]
    return True  # varsayılan: KAP biçimi


def ttm_at(s, y, q, cumulative=True):
    """(y, q) dönemi için son 12 ay. Kümülatif: YTD(y,q) + FY(y-1) − YTD(y-1,q)."""
    g = lambda yy, qq: s.get(f"{yy}Q{qq}")  # noqa: E731
    if cumulative:
        if q == 4:
            return g(y, 4)
        a, b, c = g(y, q), g(y - 1, 4), g(y - 1, q)
        return None if None in (a, b, c) else a + b - c
    vals, yy, qq = [], y, q
    for _ in range(4):
        v = g(yy, qq)
        if v is None:
            return None
        vals.append(v)
        yy, qq = (yy, qq - 1) if qq > 1 else (yy - 1, 4)
    return sum(vals)


def latest_q(s):
    ks = sorted((_yq(c) for c in s if _yq(c)), reverse=True)
    return ks[0] if ks else None


def bist_compute(metrics, rec, inc, bal, cf, divs, ref=None):
    """Saf hesap (testli). Girdiler borsapy çıktıları; ref = bugün (temettü penceresi)."""
    ref = ref or today()
    rev, ni = series(inc, "revenue"), series(inc, "net_income")
    cum = True  # İş Yatırım/KAP çeyrekleri her zaman yılbaşından kümülatif (algılama EMKEL'de yanıldı)
    out = {"cumulative": cum}
    if rev and not is_cumulative(rev):
        out["cum_uyari"] = True
    lq = latest_q(rev) or latest_q(ni)
    if lq:
        y, q = lq
        out["period"] = f"{y}/{q * 3}"
        r_now, r_prev = ttm_at(rev, y, q, cum), ttm_at(rev, y - 1, q, cum)
        n_now = ttm_at(ni, y, q, cum)
        out["total_revenue_ttm"] = r_now
        out["net_income_ttm"] = n_now
        if r_now and r_prev and r_prev > 0:
            out["total_revenue_yoy_growth_ttm"] = rd((r_now / r_prev - 1) * 100, 1)
        if r_now and n_now is not None and r_now > 0:
            out["net_margin"] = rd(n_now / r_now * 100, 2)
        fcf_s = series(cf, "fcf")
        if fcf_s:
            out["free_cash_flow_ttm"] = ttm_at(fcf_s, y, q, cum)
        else:
            ocf, cap = series(cf, "ocf"), series(cf, "capex")
            o, c = ttm_at(ocf, y, q, cum), ttm_at(cap, y, q, cum)
            if o is not None:
                out["free_cash_flow_ttm"] = o - abs(c or 0)  # yatırım harcaması tabloda negatif yazılır
    eq_s, debt_s = series(bal, "equity"), series(bal, "fin_debt")
    bq = latest_q(eq_s)
    if bq:
        eq = eq_s[f"{bq[0]}Q{bq[1]}"]
        out["equity"] = eq
        debt = debt_s.get(f"{bq[0]}Q{bq[1]}")
        if eq and eq > 0:
            if debt is not None:
                out["debt_to_equity"] = rd(debt / eq, 3)
            if out.get("net_income_ttm") is not None:
                out["return_on_equity"] = rd(out["net_income_ttm"] / eq * 100, 2)
    m = metrics or {}
    out["market_cap_basic"] = m.get("market_cap")
    out["price_earnings_ttm"] = m.get("pe_ratio")
    out["price_book_ratio"] = m.get("pb_ratio")
    out["net_debt"] = m.get("net_debt")
    if out["market_cap_basic"] and divs is not None and not getattr(divs, "empty", True) and "TotalDividend" in divs.columns:
        tot = 0.0
        for d, v in divs["TotalDividend"].items():
            try:
                dd = d.date() if hasattr(d, "date") else date.fromisoformat(str(d)[:10])
            except ValueError:
                continue
            if (ref - dd).days <= 365 and v == v:
                tot += float(v)
        out["dividends_yield"] = rd(tot / out["market_cap_basic"] * 100, 2)
    tp = (rec or {}).get("target_price")
    out["price_target_1y"] = tp if tp else None
    out["recommendation"] = (rec or {}).get("recommendation")
    return {k: v for k, v in out.items() if v is not None}


def _bp():
    try:
        from borsapy._providers.isyatirim import get_isyatirim_provider
    except ImportError as e:
        raise SystemExit(f"borsapy kurulu değil (pip install borsapy): {e}")
    return get_isyatirim_provider()


MALI_URL = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo"
UA_WEB = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36")


def quarter_periods(ref, n=12):
    """Yayımlanmış olması beklenen son çeyrekten geriye n dönem: [(yıl, ay 3/6/9/12)]."""
    m, y = ref.month, ref.year
    y0, p0 = (y - 1, 9) if m <= 2 else (y - 1, 12) if m <= 5 else (y, 3) if m <= 8 else (y, 6) if m <= 11 else (y, 9)
    out = []
    for _ in range(n):
        out.append((y0, p0))
        y0, p0 = (y0, p0 - 3) if p0 > 3 else (y0 - 1, 12)
    return out


def mali_frames(items_by_col):
    """{kolon: [MaliTablo satırları]} → (gelir, bilanço, nakit) DataFrame'leri (itemCode 3/1-2/4 ile ayrılır)."""
    import pandas as pd
    rows = {}
    order = []
    for col, items in items_by_col.items():
        for it in items:
            code = str(it.get("itemCode", ""))
            key = (code, it.get("itemDescTr") or it.get("itemDescEng") or code)
            if key not in rows:
                rows[key] = {}
                order.append(key)
            v = it.get("_v")
            if v is not None:
                try:
                    rows[key][col] = float(v)
                except (TypeError, ValueError):
                    pass
    cols = sorted(items_by_col, key=lambda c: _yq(c) or (0, 0), reverse=True)

    def frame(pref):
        ks = [k for k in order if k[0].startswith(pref)]
        return pd.DataFrame([[rows[k].get(c) for c in cols] for k in ks], index=[k[1] for k in ks], columns=cols)
    return frame(("3",)), frame(("1", "2")), frame(("4",))


def mali_ham(by_col):
    """{kolon: satırlar} → {itemCode: [ad, {kolon: değer}]}; karne hesabı (karne_bist.py) ağsız bundan çalışır."""
    out = {}
    for col, items in by_col.items():
        for it in items:
            v = it.get("_v")
            if v in (None, "") or not it.get("itemCode"):
                continue
            try:
                out.setdefault(str(it["itemCode"]), [it.get("itemDescTr") or "", {}])[1][col] = float(v)
            except (TypeError, ValueError):
                pass
    return out


def mali_direct(sym, ref=None, diag=None, ham=None):
    """İş Yatırım MaliTablo uç noktası (borsapy'nin kullandığı aynı kaynak); 4 dönem/çağrı, tüm tablolar birlikte."""
    import requests
    per = quarter_periods(ref or today())
    by_col, s = {}, requests.Session()
    s.headers.update({"User-Agent": UA_WEB, "Accept": "application/json, text/javascript, */*; q=0.01",
                      "X-Requested-With": "XMLHttpRequest",
                      "Referer": f"https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/sirket-karti.aspx?hisse={sym}"})
    for i in range(0, len(per), 4):
        batch = per[i:i + 4]
        params = {"companyCode": sym, "exchange": "TRY", "financialGroup": "XI_29"}
        for j, (y, p) in enumerate(batch, 1):
            params[f"year{j}"], params[f"period{j}"] = y, p
        try:
            r = s.get(MALI_URL, params=params, timeout=20)
            if r.status_code != 200:
                (diag or {}).setdefault("mali", []).append(f"HTTP {r.status_code} {r.text[:80]}")
                continue
            vals = (r.json() or {}).get("value") or []
        except Exception as e:  # noqa: BLE001
            (diag or {}).setdefault("mali", []).append(f"{type(e).__name__}: {str(e)[:100]}")
            continue
        for j, (y, p) in enumerate(batch, 1):
            col = f"{y}Q{p // 3}"
            items = [{**it, "_v": it.get(f"value{j}")} for it in vals]
            if any(it["_v"] not in (None, "") for it in items):
                by_col[col] = items
        time.sleep(0.3)
    if not by_col:
        return None, None, None
    if ham is not None:
        ham[sym] = mali_ham(by_col)
    return mali_frames(by_col)


def bist_one(p, sym, diag=None, ham=None):
    diag = diag if diag is not None else {}

    def safe(name, fn, *a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:  # noqa: BLE001 — kaynak hatası tek hisseyi düşürmesin
            diag[name] = f"{type(e).__name__}: {str(e)[:140]}"
            return None
    metrics = safe("kart", p.get_company_metrics, sym)
    rec = safe("hedef", p.get_recommendations, sym)
    divs = safe("temettu", p.get_dividends, sym)
    inc, bal, cf = mali_direct(sym, diag=diag, ham=ham)
    if inc is None or inc.empty:  # yedek: borsapy'nin kendi çağrısı
        inc = safe("gelir_bp", p.get_financial_statements, sym, "income_stmt", quarterly=True, last_n=12)
        bal = safe("bilanco_bp", p.get_financial_statements, sym, "balance_sheet", quarterly=True, last_n=2)
        cf = safe("nakit_bp", p.get_financial_statements, sym, "cashflow", quarterly=True, last_n=12)
    if inc is not None and not inc.empty:
        diag["kolon"] = list(map(str, inc.columns))[:3]
    if not metrics and (inc is None or inc.empty):
        return None
    for key, df in (("revenue", inc), ("net_income", inc), ("equity", bal), ("fin_debt", bal), ("fcf", cf)):
        if df is not None and not df.empty and not pick_rows(df, key):
            diag.setdefault("eksik_satir", {})[key] = [str(x) for x in list(df.index)[:40]]
    return bist_compute(metrics, rec, inc, bal, cf, divs)


NOT_COMPANY = {"ALTIN"}  # altın sertifikası


TARAMA_URL = {"us": "https://raw.githubusercontent.com/ridvanylmz-code/portfolio-midas/market-data/market.json",
              "bist": "https://raw.githubusercontent.com/ridvanylmz-code/portfolio-midas/market-bist-data/market-bist.json"}


def adaylar(pazar, haric):
    """Hisse taramasındaki adaylar {hisse: piyasa değeri}: yalnız şirket karnesi için (analysis.json'a girmez). Okunamazsa boş."""
    import requests
    try:
        r = requests.get(TARAMA_URL[pazar], timeout=30)
        r.raise_for_status()
        L = (r.json().get("tarama") or {}).get("liste") or []
    except Exception as e:  # noqa: BLE001
        log(f"tarama listesi okunamadı: {type(e).__name__}")
        return {}
    return {x["t"]: (x.get("mcap_bn") or 0) * 1e9 or None for x in L if x["t"] not in haric}


def bist_symbols():
    syms = (load(SYMBOLS["bist"], {}) or {}).get("tickers", [])
    snap = (load(SNAPSHOT, {}) or {}).get("symbols", {})
    # fon/sertifika (ALTIN, GMSTR…) şirket değil: bilanço yok
    return [s for s in syms if s not in NOT_COMPANY and (snap.get(s) or {}).get("type", "stock") == "stock"]


def fetch_bist():
    p = _bp()
    prev = (load(OUT["bist"], {}) or {}).get("symbols", {})
    out, ok, fail, diags = {}, 0, [], {}
    ham = (load(MALI, {}) or {}).get("symbols", {})
    ad = adaylar("bist", set(bist_symbols()))
    aday_kart = {}
    for s in list(ad):
        r = bist_one(p, s, {}, ham)
        time.sleep(0.4)
        if r:
            aday_kart[s] = {k: r.get(k) for k in ("market_cap_basic", "price_earnings_ttm", "price_book_ratio")}
    log(f"  tarama adayı: {len(aday_kart)}/{len(ad)} karne için okundu")
    for s in bist_symbols():
        dg = {}
        r = bist_one(p, s, dg, ham)
        if dg:
            diags[s] = dg
            log(f"  {s}: tanı {json.dumps(dg, ensure_ascii=False)[:400]}")
        time.sleep(0.4)
        if r:
            r["asof"] = today().isoformat()
            out[s], ok = r, ok + 1
            log(f"  {s}: dönem {r.get('period', '?')}, piyasa değeri {r.get('market_cap_basic')}, F/K {r.get('price_earnings_ttm')}")
        else:
            fail.append(s)
            if s in prev:
                out[s] = {**prev[s], "stale": True}
    save(OUT["bist"], {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "source": "İş Yatırım (borsapy): şirket kartı + mali tablolar", "symbols": out, "adaylar": aday_kart,
                       "diag": diags})
    import karne_bist
    syms = set(bist_symbols()) | set(ad)
    ham = {t: {c: [x[0], {k: round(v) for k, v in x[1].items()}] for c, x in y.items() if c in karne_bist.KODLAR} for t, y in sorted(ham.items()) if t in syms}
    if (load(MALI, {}) or {}).get("symbols") != ham:   # yalnız bilanço değişince yazılır (her gün büyük diff olmasın)
        with open(MALI, "w", encoding="utf-8") as f:
            json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": "İş Yatırım MaliTablo", "symbols": ham}, f, ensure_ascii=False)
            f.write("\n")
    tufe = karne_bist.tufe_guncelle(log)
    for t in out:                                      # son 12 ay ve büyüme aynı ayın parasıyla (TMS 29)
        if t in ham and not out[t].get("stale"):
            out[t].update(karne_bist.ozet(t, ham[t], tufe))
    karne_bist.uret(ag=True, log=log)
    log(f"BIST temel veri: {ok} hisse yenilendi, {len(fail)} okunamadı {fail}")
    return 0 if ok else 1


def rows_debug(sym):
    p = _bp()
    for st in ("income_stmt", "balance_sheet", "cashflow"):
        df = p.get_financial_statements(sym, st, quarterly=True, last_n=4)
        print(f"== {st} ({len(df)} satır) kolonlar: {list(df.columns)}")
        for n in df.index:
            print("  ", n)
    print("metrics:", p.get_company_metrics(sym))
    print("rec:", p.get_recommendations(sym))


# ================================================================ ABD (SEC EDGAR + FMP)
REV = [("us-gaap", "Revenues"), ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
       ("us-gaap", "SalesRevenueNet"), ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"),
       ("ifrs-full", "Revenue")]
NI = [("us-gaap", "NetIncomeLoss"), ("us-gaap", "ProfitLoss"),
      ("ifrs-full", "ProfitLossAttributableToOwnersOfParent"), ("ifrs-full", "ProfitLoss")]
EQ = [("us-gaap", "StockholdersEquity"),
      ("us-gaap", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
      ("ifrs-full", "EquityAttributableToOwnersOfParent"), ("ifrs-full", "Equity")]
DEBT_PARTS = [
    [("us-gaap", "LongTermDebtNoncurrent"), ("us-gaap", "LongTermDebtAndCapitalLeaseObligations"), ("ifrs-full", "NoncurrentBorrowings")],
    [("us-gaap", "LongTermDebtCurrent"), ("us-gaap", "LongTermDebtAndCapitalLeaseObligationsCurrent"), ("ifrs-full", "CurrentBorrowings")],
    [("us-gaap", "ShortTermBorrowings")],
]
SHARES = [("dei", "EntityCommonStockSharesOutstanding")]


def shares_out(facts):
    """dei:EntityCommonStockSharesOutstanding — çok sınıflı şirketlerde (A/B) aynı başvurudaki sınıflar toplanır."""
    rows = ((facts or {}).get("facts", {}).get("dei", {}).get("EntityCommonStockSharesOutstanding", {})
            .get("units", {}).get("shares", []))
    rows = [e for e in rows if e.get("end") and e.get("val")]
    if not rows:
        return None
    last = max(rows, key=lambda e: (e["end"], e.get("filed", "")))
    same = [e for e in rows if e["end"] == last["end"] and e.get("accn") == last.get("accn")]
    vals = {e["val"] for e in same} if len(same) > 1 else {last["val"]}
    return float(sum(vals))


def growth_ttm(facts, keys):
    """Gelir büyümesi: (%, dayanak). Son 12 ay ile bir yıl önceki 12 ay; önceki 12 ay kurulamıyorsa kümülatif dönem."""
    from dilution import parse_date, ttm
    now = ttm(facts, keys)
    if now:
        end = parse_date(now["end"])
        fx = {tax: {k: {**v, "units": {u: [e for e in rows if (end - parse_date(e["end"])).days >= 350]
                                       for u, rows in v.get("units", {}).items()}}
                    for k, v in (facts["facts"].get(tax) or {}).items() if (tax, k) in keys}
              for tax in {t for t, _ in keys}}
        old = ttm({"facts": fx}, keys)
        if old and old["unit"] == now["unit"] and old["value"] > 0 and abs((end - parse_date(old["end"])).days - 365) <= 15:
            return rd((now["value"] / old["value"] - 1) * 100, 1), "son 12 ay"
    g = growth_yoy(facts, keys)
    return g, ("kümülatif dönem" if g is not None else None)


def growth_yoy(facts, keys):
    """Gelir büyümesi: son kümülatif dönem ile önceki yılın aynı dönemi (yoksa son iki yıllık)."""
    from dilution import _duration_days, _entries, parse_date
    rows, _, _ = _entries(facts, keys, instant=False)
    if not rows:
        return None
    rows = [e for e in rows if e.get("start") and 80 <= _duration_days(e) <= 380]
    if not rows:
        return None
    cur = max(rows, key=lambda e: (e["end"], _duration_days(e)))
    d, ce = _duration_days(cur), parse_date(cur["end"])
    prior = [e for e in rows if abs(_duration_days(e) - d) <= 10 and abs((ce - parse_date(e["end"])).days - 365) <= 15]
    if not prior or not prior[0]["val"]:
        return None
    p = max(prior, key=lambda e: e["end"])
    return rd((cur["val"] / p["val"] - 1) * 100, 1) if p["val"] > 0 else None


def us_compute(facts, price=None, fmp=None):
    """Saf hesap (testli): EDGAR companyfacts (+ fiyat, + FMP sözlüğü) → temel alanlar."""
    from dilution import financials, latest_instant, ttm
    out = {}
    rev, ni = ttm(facts, REV), ttm(facts, NI)
    unit = (rev or ni or {}).get("unit")
    if rev:
        out["total_revenue_ttm"], out["period"] = rev["value"], rev["end"]
        out["total_revenue_yoy_growth_ttm"], out["growth_basis"] = growth_ttm(facts, REV)
    if ni:
        out["net_income_ttm"] = ni["value"]
        out.setdefault("period", ni["end"])
    if rev and ni and rev["value"] > 0 and rev["unit"] == ni["unit"]:
        out["net_margin"] = rd(ni["value"] / rev["value"] * 100, 2)
    fin = financials(facts)
    if fin:
        out["free_cash_flow_ttm"] = fin["fcf_ttm"]
    eq = latest_instant(facts, EQ)
    if eq:
        out["equity"] = eq["value"]
        debt, seen = 0.0, False
        for part in DEBT_PARTS:
            d = latest_instant(facts, part)
            if d and d["end"] == eq["end"] and d["unit"] == eq["unit"]:
                debt += d["value"]
                seen = True
        if seen and eq["value"] > 0:
            out["debt_to_equity"] = rd(debt / eq["value"], 3)
        if ni and eq["value"] > 0 and ni["unit"] == eq["unit"]:
            out["return_on_equity"] = rd(ni["value"] / eq["value"] * 100, 2)
    out["currency"] = (unit or "USD").split("/")[0]
    fmp = fmp or {}
    mcap = fmp.get("market_cap")
    if not mcap and price and out["currency"] == "USD" and "ifrs-full" not in (facts or {}).get("facts", {}):
        sh = shares_out(facts)
        if sh:
            mcap = price * sh   # yalnız ABD'li (10-K/10-Q) şirketlerde; ADR'de oran farkı olur
    if mcap:
        out["market_cap_basic"] = mcap
        if out["currency"] == "USD":
            if ni and ni["value"] > 0:
                out["price_earnings_ttm"] = rd(mcap / ni["value"], 2)
            if eq and eq["value"] > 0:
                out["price_book_ratio"] = rd(mcap / eq["value"], 3)
    for k in ("price_target_1y", "earnings_release_next_date", "target_src", "earn_src"):
        if fmp.get(k):
            out[k] = fmp[k]
    return {k: v for k, v in out.items() if v is not None}


def _get(s, url, params=None):
    try:
        r = s.get(url, params=params, timeout=20)
    except Exception as e:  # noqa: BLE001
        log(f"    {url.split('?')[0]}: {e}")
        return None
    if r.status_code != 200:
        log(f"    {url.split('?')[0]}: HTTP {r.status_code} {r.text[:120]}")
        return None
    try:
        return r.json()
    except ValueError:
        return None


def fmp_data(s, t, key):
    """FMP 'stable' uçları; ücretsiz planda kapsam dışı uç boş döner, sorun değil."""
    if not key:
        return {}
    base, out = "https://financialmodelingprep.com/stable/", {}
    prof = _get(s, base + "profile", {"symbol": t, "apikey": key})
    if isinstance(prof, list) and prof:
        out["market_cap"] = prof[0].get("marketCap") or None
    pt = _get(s, base + "price-target-consensus", {"symbol": t, "apikey": key})
    if isinstance(pt, list) and pt and pt[0].get("targetConsensus"):
        out["price_target_1y"], out["target_src"] = round(float(pt[0]["targetConsensus"]), 2), "FMP"
    er = _get(s, base + "earnings", {"symbol": t, "apikey": key})
    if isinstance(er, list):
        fut = sorted(e["date"] for e in er if e.get("date") and e["date"] >= today().isoformat())
        if fut:
            out["earnings_release_next_date"], out["earn_src"] = fut[0], "FMP"
    return out


def finnhub_earn(s, t, key):
    if not key:
        return None
    d = _get(s, "https://finnhub.io/api/v1/calendar/earnings",
             {"symbol": t, "from": today().isoformat(), "to": (today() + timedelta(days=120)).isoformat(), "token": key})
    fut = sorted(e["date"] for e in (d or {}).get("earningsCalendar", []) if e.get("date"))
    return fut[0] if fut else None


def us_symbols():
    syms = list((load(SYMBOLS["us"], {}) or {}).get("tickers", []))
    for t in (load(ANALYSIS["us"], {}) or {}).get("tickers", {}):
        if t not in syms:
            syms.append(t)
    return syms


def fetch_us():
    from dilution import _session, get_json
    s = _session()
    import requests
    w = requests.Session()  # FMP/Finnhub: SEC başlıkları gerekmez
    fkey, hkey = os.environ.get("FMP_API_KEY", "").strip(), os.environ.get("FINNHUB_API_KEY", "").strip()
    if not fkey:
        log("FMP_API_KEY yok: analist hedefi ve piyasa değeri FMP'den alınmayacak (EDGAR + fiyat ile hesaplanır).")
    quotes = (load(ROOT / "docs" / "data" / "quotes.json", {}) or {}).get("quotes", {})
    cmap = get_json(s, "https://www.sec.gov/files/company_tickers.json") or {}
    cik = {v["ticker"].upper(): int(v["cik_str"]) for v in cmap.values()}
    prev = (load(OUT["us"], {}) or {}).get("symbols", {})
    import karne
    elle = load(ROOT / "market" / "karne_notlari.json", {}) or {}
    kout = (load(KARNE, {}) or {}).get("symbols", {})
    out, ok, fail = {}, 0, []
    for t in us_symbols():
        try:
            facts = get_json(s, f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[t]:010d}.json") if t in cik else None
        except Exception as e:  # noqa: BLE001
            log(f"  {t}: companyfacts hata {e}")
            facts = None
        fm = fmp_data(w, t, fkey)
        if not fm.get("earnings_release_next_date"):
            e = finnhub_earn(w, t, hkey)
            if e:
                fm["earnings_release_next_date"], fm["earn_src"] = e, "Finnhub"
        price = (quotes.get(t) or {}).get("c")
        r = us_compute(facts, price, fm) if facts else ({k: v for k, v in fm.items() if k != "market_cap"} | (
            {"market_cap_basic": fm["market_cap"]} if fm.get("market_cap") else {}))
        try:
            k = karne.hesapla(facts, (r or {}).get("market_cap_basic"), today()) if facts else None
        except Exception as e:  # noqa: BLE001 — karne hatası temel veriyi düşürmesin
            log(f"  {t}: karne hata {type(e).__name__}: {e}")
            k = None
        if k:
            # bilanço tarihinden sonraki büyük olay (market/karne_notlari.json); yeni bilanço olayı kapsayınca düşer
            ek = [x["metin"] for x in elle.get(t, []) if x["tarih"] > k["donem"]]
            kout[t] = {**k, "eksi": ek + k["eksi"], "asof": today().isoformat()}
        elif t in kout:
            kout[t]["stale"] = True
        if r and (facts or fm):
            r["asof"], r["src"] = today().isoformat(), "SEC EDGAR" + (" + FMP" if fm else "")
            out[t], ok = r, ok + 1
            log(f"  {t}: dönem {r.get('period')}, gelir {r.get('total_revenue_ttm')}, hedef {r.get('price_target_1y')}")
        else:
            fail.append(t)
            if t in prev:
                out[t] = {**prev[t], "stale": True}
    save(OUT["us"], {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "source": "SEC EDGAR companyfacts" + (" + FMP" if fkey else "") + (" + Finnhub takvimi" if hkey else ""),
                     "symbols": out})
    ad = adaylar("us", set(us_symbols()))
    for t, mc in ad.items():                           # tarama adayları: yalnız karne
        try:
            facts = get_json(s, f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[t]:010d}.json") if t in cik else None
            k = karne.hesapla(facts, mc, today()) if facts else None
        except Exception as e:  # noqa: BLE001
            log(f"  {t} (aday): karne hata {type(e).__name__}")
            k = None
        if k:
            kout[t] = {**k, "asof": today().isoformat()}
    log(f"  tarama adayı: {sum(t in kout for t in ad)}/{len(ad)} karne")
    syms = set(us_symbols()) | set(ad)
    save(KARNE, {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": "SEC EDGAR companyfacts",
                 "symbols": {t: x for t, x in kout.items() if t in syms}})
    log(f"ABD temel veri: {ok} hisse yenilendi, {len(fail)} okunamadı {fail}")
    return 0 if ok else 1


# ================================================================ analysis.json'a uygula
def n_tr(x, d=2):
    s = f"{abs(x):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if x < 0 else "") + s


def big(x, cur):
    a, sg = abs(x), "−" if x < 0 else ""
    for lim, suf in ((1e12, " tr"), (1e9, " mlr"), (1e6, " mn")):
        if a >= lim:
            return f"{sg}{cur}{n_tr(a / lim, 2 if a / lim < 10 else 1)}{suf}"
    return f"{sg}{cur}{n_tr(a, 0)}"


def us_block(f, old):
    """ABD 'fundamental' bloğu: metrikler EDGAR'dan; hedef yalnız yeni veri varsa değişir (eski notlar korunur)."""
    cur = "$"
    m, add = [], (lambda k, v: m.append([k, v]))
    if f.get("market_cap_basic"):
        add("Piyasa değeri", big(f["market_cap_basic"], cur))
    else:  # EDGAR'dan hesaplanamadıysa (yabancı/ADR) eski değer kalır
        om = [k for k in (old or {}).get("metrics", []) if k[0] == "Piyasa değeri"]
        if om:
            m.append(om[0])
    if f.get("total_revenue_ttm"):
        g = f.get("total_revenue_yoy_growth_ttm")
        add("Gelir (TTM)", big(f["total_revenue_ttm"], cur) + (f" ({'+' if g >= 0 else '−'}%{n_tr(abs(g), 0)} y/y{', yıl içi dönem' if f.get('growth_basis') == 'kümülatif dönem' else ''})" if g is not None else ""))
    if f.get("net_income_ttm") is not None:
        add("Net sonuç (TTM)", big(f["net_income_ttm"], cur))
    if f.get("free_cash_flow_ttm") is not None:
        add("Serbest nakit akışı", big(f["free_cash_flow_ttm"], cur))
    if f.get("net_margin") is not None:
        add("Net marj", ("−" if f["net_margin"] < 0 else "") + "%" + n_tr(abs(f["net_margin"]), 1))
    if f.get("price_earnings_ttm"):
        add("F/K (TTM)", n_tr(f["price_earnings_ttm"], 1))
    if f.get("price_book_ratio"):
        add("PD/DD", n_tr(f["price_book_ratio"], 2))
    if f.get("debt_to_equity") is not None:
        add("Borç/Özsermaye", n_tr(f["debt_to_equity"], 2))
    if f.get("period"):
        add("Dönem", f"{tr_day(f['period'])} itibarıyla son 12 ay ({f.get('src', 'SEC EDGAR')})")
    blk = dict(old or {})
    ne = f.get("earnings_release_next_date")
    if ne:
        add("Sonraki bilanço", f"{tr_day(ne)} ({f.get('earn_src', 'takvim')})")
        blk["earn_date"] = ne[:10]
    else:
        oe = [k for k in (old or {}).get("metrics", []) if re.search("bilanço", k[0], re.I)]
        if oe:
            m.append(oe[0])
    blk["metrics"] = m
    if f.get("price_target_1y"):
        tp = f["price_target_1y"]
        blk["target_price"] = tp
        blk["fair_value"] = (f"Analist ortalama hedefi ${n_tr(tp)} ({f.get('target_src', 'FMP')}, {tr_day(f['asof'])}). "
                             "Adil değer = analist hedefi, kendi tahminim değil.")
    blk["date"] = f.get("asof")
    return blk


STALE_RE = re.compile(r"[;,]?\s*temel veriler bu araçtan gelmiyor[^.]*?korundu\.?", re.I)


def apply(market):
    fpath = OUT[market]
    fd = load(fpath)
    if not fd:
        log(f"{fpath} yok; önce 'fetch' çalıştır")
        return 1
    an = load(ANALYSIS[market])
    if not an:
        log(f"{ANALYSIS[market]} yok")
        return 1
    fs, n = fd.get("symbols", {}), 0
    if market == "bist":
        import build_analysis as ba
        snap = (load(SNAPSHOT, {}) or {}).get("symbols", {})
        no_div = (load(ROOT / "bist" / "research.json", {}) or {}).get("no_dilution", [])
        for t, item in an.get("tickers", {}).items():
            if t not in fs or t not in snap:
                continue
            item["fundamental"] = ba.fundamental(t, ba.merge_fund(snap[t], fs[t]), no_div)
            n += 1
    else:
        for t, item in an.get("tickers", {}).items():
            if t in fs:
                item["fundamental"] = us_block(fs[t], item.get("fundamental"))
                n += 1
    note = STALE_RE.sub("", an.get("note", ""))
    tag = f" Temel veriler: {fd.get('source', '')}, {tr_day(fd['updated'])} çekildi."
    note = re.sub(r"\s*Temel veriler: [^.]*?çekildi\.", "", note).rstrip() + tag
    an["note"] = note
    save(ANALYSIS[market], an)
    log(f"{ANALYSIS[market]}: {n} hissenin temel bloğu yenilendi")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("fetch", "apply"):
        p = sp.add_parser(c)
        p.add_argument("--market", choices=["bist", "us"], required=True)
    p = sp.add_parser("rows")
    p.add_argument("symbol")
    a = ap.parse_args(argv)
    if a.cmd == "rows":
        rows_debug(a.symbol.upper())
        return 0
    if a.cmd == "fetch":
        return fetch_bist() if a.market == "bist" else fetch_us()
    return apply(a.market)


if __name__ == "__main__":
    sys.exit(main())
