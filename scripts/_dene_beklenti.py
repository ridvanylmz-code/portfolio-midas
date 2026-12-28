import json, os, sys, requests, time
sys.path.insert(0, "scripts")
import tvscan
C = ["earnings_per_share_fq","earnings_per_share_forecast_fq","eps_surprise_fq","eps_surprise_percent_fq","earnings_per_share_forecast_next_fq","revenue_fq","revenue_forecast_fq","revenue_surprise_fq","revenue_surprise_percent_fq","revenue_forecast_next_fq","earnings_per_share_forecast_next_fy","revenue_forecast_next_fy","earnings_release_date","earnings_release_next_date","price_target_average","price_target_median","price_target_1y","recommendation_total","recommendation_mark","recommendation_buy","recommendation_over","recommendation_hold","recommendation_under","recommendation_sell","non_gaap_price_to_earnings_per_share_forecast_next_fy","fundamental_currency_code","fiscal_period_end_current_fq"]
S = {"america": ["RKLB","CRWV","SGML","WYFI","UAMY","TSLA","TENB","GKOS","S","KNSA"], "turkey": ["THYAO","SASA","BIENY","SMRTG","MIATK","BIMAS","FROTO","TUPRS","KBORU","TCELL"]}
ok = []
for c in C:
    r = requests.post(tvscan.url_for("america"), json=tvscan._payload(["TSLA"], ["name", c]), headers=tvscan.HEADERS, timeout=25)
    print("KOLON", c, r.status_code, (r.json().get("data") or [{}])[0].get("d") if r.ok else r.text[:80])
    if r.ok: ok.append(c)
    time.sleep(.4)
for m, L in S.items():
    d = tvscan.fetch(L, ok, market=m) or {}
    for t in L: print("TV", m, t, json.dumps({k: v for k, v in (d.get(t) or {}).items() if v is not None and k != "name"}))
rows = tvscan.screen([{"left": "market_cap_basic", "operation": "greater", "right": 1e9}], ["name"] + ok, limit=700, market="turkey", types=["stock"]) or []
for c in ok: print("BIST DOLULUK", c, sum(r.get(c) is not None for r in rows), "/", len(rows))
k = os.environ.get("FINNHUB_API_KEY", "")
for ep in ["stock/earnings?symbol=RKLB", "stock/earnings?symbol=UAMY", "stock/recommendation?symbol=RKLB", "stock/eps-estimate?symbol=RKLB", "stock/revenue-estimate?symbol=RKLB", "stock/price-target?symbol=RKLB", "calendar/earnings?symbol=RKLB&from=2026-08-01&to=2027-03-30", "calendar/earnings?symbol=TSLA&from=2026-08-01&to=2027-03-30", "stock/earnings?symbol=THYAO.IS"]:
    r = requests.get("https://finnhub.io/api/v1/" + ep, headers={"X-Finnhub-Token": k}, timeout=25); print("FH", ep, r.status_code, r.text[:700]); time.sleep(1)
try:
    import yfinance as yf
    for t in ["RKLB","WYFI","UAMY","SGML","THYAO.IS","SASA.IS","BIENY.IS","MIATK.IS","SMRTG.IS"]:
        x = yf.Ticker(t)
        for a in ["eps_trend","eps_revisions","revenue_estimate","earnings_history"]:
            try:
                v = getattr(x, a); print("YF", t, a, v.reset_index().to_json(orient="records", date_format="iso")[:900] if v is not None else None)
            except Exception as e: print("YF", t, a, "HATA", type(e).__name__, str(e)[:120])
except ImportError as e: print(e)
