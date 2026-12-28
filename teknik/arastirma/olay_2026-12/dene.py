"""Bir kez: KAP robots kuralı + tek bildirim sorgusu; SEC 8-K madde ve belge örneği. Sonuç yalnız günlüğe yazılır."""
import json, os, sys, urllib.robotparser as RP, datetime as dt, collections, requests
UA = "portfolio-midas (kisisel; github.com/ridvanylmz-code/portfolio-midas)"; K = "https://www.kap.org.tr"
try:
    r = requests.get(K + "/robots.txt", headers={"User-Agent": UA}, timeout=30); print("robots", r.status_code, r.headers.get("content-type"), repr(r.text[:600]))
    metin = r.status_code == 200 and "html" not in (r.headers.get("content-type") or "")
    p = RP.RobotFileParser(); p.parse(r.text.splitlines() if metin else []); izin = p.can_fetch(UA, K + "/tr/api/disclosure/members/byCriteria") if metin else r.status_code in (200, 404)
    print("izin", izin)
    if izin:
        b = dt.date.today(); q = dict(fromDate=str(b - dt.timedelta(days=5)), toDate=str(b), memberType="IGS", mkkMemberOidList=[], inactiveMkkMemberOidList=[], disclosureClass="", subjectList=[], isLate="", mainSector="", sector="", subSector="", marketOid="", index="", bdkReview="", bdkMemberOidList=[], year="", term="", ruleType="", period="", fromSrc=False, srcCategory="", disclosureIndexList=[])
        r = requests.post(K + "/tr/api/disclosure/members/byCriteria", json=q, headers={"User-Agent": UA, "Accept": "application/json"}, timeout=60); print("kap", r.status_code, r.headers.get("content-type"), len(r.content)); print(r.text[:300])
        D = r.json(); print(len(D)); print(json.dumps(D[:3], ensure_ascii=False, indent=0))
        for (s, n) in collections.Counter((x.get("subject")) for x in D).most_common(90): print(n, s)
        for x in D:
            if any(w in str(x.get("subject")).lower() for w in ("birleş", "sermaye art", "pay alım", "bölünme", "tedbir", "dava", "konkordato", "finansal duran")): print(x.get("stockCodes"), "|", x.get("relatedStocks"), "|", x.get("subject"), "|", x.get("summary"))
except Exception as e: print("KAP HATA", type(e).__name__, str(e)[:300])
sys.path.insert(0, "scripts"); import dilution as D
s = D._session(); c = {v["ticker"]: v["cik_str"] for v in D.get_json(s, "https://www.sec.gov/files/company_tickers.json").values()}
for t in "RKLB BRZE CRWV SGML UAMY WYFI TENB IRDM".split():
    if t not in c: print(t, "cik yok"); continue
    F = D.recent_filings(D.get_json(s, f"https://data.sec.gov/submissions/CIK{c[t]:010d}.json"))
    L = [f for f in F if f["date"] >= str(dt.date.today() - dt.timedelta(days=150))]
    print(t, [(f["form"], f["date"], f["items"]) for f in L if not f["form"] in ("4", "144", "3", "4/A")][:25])
    for f in [f for f in L if f["form"] in ("8-K", "6-K") and ("1.01" in f["items"] or "2.01" in f["items"] or f["form"] == "6-K")][:2]:
        import re; x = re.sub(r"\s+", " ", re.sub(r"&#?\w+;", " ", re.sub(r"<[^>]+>", " ", D.get_text(s, D.filing_url(c[t], f), 400000)))); i = x.find("Item 1.01"); print("  >", f["form"], f["date"], x[max(i, 0):max(i, 0) + 700])
