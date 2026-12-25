#!/usr/bin/env python3
"""Casper 3. adım: BIST100 + S&P 500 günlük veri (Yahoo) ve üye listesi (TradingView tarayıcısı, Wikipedia).
  python3 casper/genis_veri.py <hedef klasör>     -> her sembol için csv; üye listesi casper/genis_uyeler.csv"""
import html, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests

H = {"User-Agent": "Mozilla/5.0"}
ESKI = {"BIENY", "MIATK", "SASA", "SMRTG", "THYAO", "RKLB", "SGML", "UAMY", "CRWV", "WYFI"}
SEKTOR = {"Major Banks", "Regional Banks", "Savings Banks", "Beverages: Alcoholic"}
KOD = {"AKBNK", "GARAN", "YKBNK", "ISCTR", "ISBTR", "ISATR", "ISKUR", "HALKB", "VAKBN", "TSKB", "SKBNK", "ALBRK", "QNBTR", "AEFES"}   # reponun BIST listesiyle aynı

def uyeler():
    L = []
    for pazar, m, ss in (("BIST", "turkey", "SYML:BIST;XU100"), ("ABD", "america", "SYML:SP;SPX")):
        r = requests.post(f"https://scanner.tradingview.com/{m}/scan", headers=H, timeout=30, json={"markets": [m], "symbols": {"symbolset": [ss]},
                          "columns": ["name", "description", "sector", "industry"], "range": [0, 1000]}); r.raise_for_status()
        L += [dict(pazar=pazar, sym=n, ad=a, sektor=s, endustri=i) for n, a, s, i in (x["d"] for x in r.json()["data"])]
    U = pd.DataFrame(L).sort_values(["pazar", "sym"])
    t = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", headers={"User-Agent": "research-script/1.0"}, timeout=30).text
    t = t[t.index('id="constituents"'):]; t = t[:t.index("</table>")]; G = {}
    for tr in t.split("<tr")[2:]:
        td = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        d = [x[:10] for x in td if re.match(r"\d{4}-\d\d-\d\d", x)]
        if td and d: G[td[0]] = d[0]
    U["endekse_giris"] = [G.get(s) if p == "ABD" else None for p, s in zip(U.pazar, U.sym)]
    U["neden_disarida"] = ["önceki testte kullanıldı" if s in ESKI else ("banka/alkol" if i in SEKTOR or (p == "BIST" and s in KOD) else "") for p, s, i in zip(U.pazar, U.sym, U.endustri)]
    return U

def indir(a, ara="1d", yas=None):
    """ara: 1d (2010'dan) ya da 60m (son ~2 yıl). yas: dosya bu kadar saniyeden eskiyse yeniden indirip üzerine yazar."""
    pazar, sym, k = a; y = sym + ".IS" if pazar == "BIST" else sym.replace(".", "-"); f = f"{k}/{pazar}_{sym.replace('/', '-')}.csv"
    if os.path.exists(f) and (yas is None or time.time() - os.path.getmtime(f) < yas): return sym, "var"
    for i in range(4):
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{y}", headers=H, timeout=(10, 25), params=dict(period1=1262304000 if ara == "1d" else int(time.time()) - (58 if ara == "30m" else 725) * 86400, period2=int(time.time()), interval=ara))
            if r.status_code in (404, 422): return sym, str(r.status_code)
            r.raise_for_status(); d = r.json()["chart"]["result"][0]; q = d["indicators"]["quote"][0]
            b = pd.DataFrame(dict(t=pd.to_datetime(d["timestamp"], unit="s", utc=True).tz_convert(d["meta"]["exchangeTimezoneName"]).tz_localize(None), o=q["open"], h=q["high"], l=q["low"], c=q["close"], v=q["volume"]))
            b["t"] = b.t.dt.strftime("%Y-%m-%d" if ara == "1d" else "%Y-%m-%d %H:%M"); b.to_csv(f, index=False); return sym, len(b)
        except Exception as ex: h = repr(ex)[:80]; time.sleep(3 * 2 ** i)
    return sym, h

if __name__ == "__main__":
    k = sys.argv[1]; ara = sys.argv[2] if len(sys.argv) > 2 else "1d"; os.makedirs(k, exist_ok=True); U = uyeler(); U.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "genis_uyeler.csv"), index=False)
    print(U.groupby(["pazar", "neden_disarida"]).size(), "giriş tarihi olan S&P:", U.endekse_giris.notna().sum())
    A = U[U.neden_disarida == ""]
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda x: indir(x, ara), [(p, s, k) for p, s in zip(A.pazar, A.sym)]))
    print("indirilen", sum(isinstance(x, int) or x == "var" for _, x in R), "/", len(R), "| sorunlu:", [x for x in R if isinstance(x[1], str) and x[1] != "var"])
