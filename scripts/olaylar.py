"""Şirket olayları: birleşme, sermaye artırımı, kotasyon uyarısı, ceza... (kural tabanlı; dil modeli yok).

ABD : SEC EDGAR başvuruları (8-K maddeleri, S-3/424B, 6-K) → docs/data/olaylar.json. Her iş günü dilution.yml çalıştırır.
BIST: KAP otomatik isteği reddettiği için TradingView haber başlıkları (Matriks, Reuters; KAP kaynaklı). Haftalık güncellemede `get-news` (lang tr)
      yanıt dosyaları verilir → docs/bist/data/olaylar.json. Başlık metni SAKLANMAZ (lisanslı içerik); yalnız tür, tarih ve bağlantı yazılır.

  python scripts/olaylar.py abd [--market /tmp/market.json]
  python scripts/olaylar.py bist --haber <SEMBOL>=<dosya> [...]

Kayıt: {tarih, tur, onem: kritik|onemli|bilgi, metin, url}. `satin_alinan`: şirketin kendisi satın alınıyor; market.py aday listesine almaz.
"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dilution as D  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CIKTI = {"abd": ROOT / "docs/data/olaylar.json", "bist": ROOT / "docs/bist/data/olaylar.json"}
SURUM = 3                 # sınıflandırma değişince artır: bütün belgeler yeniden okunur
GERI, TEKRAR = 365, 10    # kaç gün geriye; aynı tür bu kadar gün içinde bir kez yazılır
SIRA = {"kritik": 0, "onemli": 1, "bilgi": 2}
KAYIT = {"S-3", "F-3", "S-1", "F-1"}
METIN = {
    "satin_alinan": "Şirket satın alınıyor", "satin_alindi": "Şirketin satın alınması tamamlandı", "birlesme_iptal": "Birleşme anlaşması sona erdi",
    "satin_alma": "Şirket başka bir şirketi satın alıyor ya da onunla birleşiyor", "tamamlandi": "Satın alma ya da varlık satışı tamamlandı",
    "atm": "Piyasadan hisse satış programı (ATM); hisse sayısı artabilir", "hisse": "Yeni hisse satışı; hisse sayısı artar",
    "cevrilebilir": "Hisseye çevrilebilir tahvil ihracı; ileride hisse sayısı artabilir", "kayit": "Yeni hisse satış kaydı; satışa izin verir, satış yapıldığı anlamına gelmez",
    "kot": "Borsa kotasyon uyarısı", "borsa": "Borsa ya da pazar değişikliği", "iflas": "İflas ya da konkordato", "bilanco_hata": "Eski bilançolar güvenilir değil, düzeltilecek",
    "gecikme": "Bilanço zamanında açıklanmayacak", "deger": "Varlık değer düşüklüğü", "denetci": "Denetçi değişti", "temerrut": "Borçta temerrüt ya da erken ödeme çağrısı",
    "borc": "Yeni borç ya da kredi anlaşması", "yonetici": "Yönetici ya da yönetim kurulu değişikliği", "sozlesme": "Önemli sözleşme",
    "tahsisli": "Tahsisli sermaye artırımı; hisse sayısı artar", "bedelli": "Bedelli sermaye artırımı", "sermaye": "Sermaye artırımı", "bedelsiz": "Bedelsiz sermaye artırımı",
    "ceza": "Ceza, dava ya da tedbir haberi", "durdurma": "İşlem durdurma ya da yakın izleme", "birlesme": "Birleşme ya da bölünme", "teklif": "Pay alım teklifi",
    "yapilandirma": "Finansal yeniden yapılandırma: şirket borcunun koşullarını bankalarla yeniden görüşüyor", "odeme": "Ödeme güçlüğü ya da gecikmiş ödeme haberi", "vbts": "Borsa tedbiri (VBTS): işlem kısıtı", "beklenti": "Şirket beklentisini değiştirdi",
    "temettu": "Temettü haberi", "geri_alim": "Pay geri alımı",
}
ONEM = {**{k: "kritik" for k in ("satin_alinan", "satin_alindi", "kot", "iflas", "bilanco_hata", "temerrut", "durdurma", "teklif", "yapilandirma")},
        **{k: "bilgi" for k in ("borc", "yonetici", "sozlesme", "bedelsiz", "temettu", "geri_alim", "borsa")}}


def olay(tarih, tur, url, ek=""):
    return {"tarih": tarih, "tur": tur, "onem": ONEM.get(tur, "onemli"), "metin": METIN[tur] + ek, "url": url}


# ---------------------------------------------------------------- ABD (saf mantık, testli)
def duz(t):
    return re.sub(r"\s+", " ", re.sub(r"&#?\w+;", " ", re.sub(r"<[^>]+>", " ", t)))


def birlesme(metin, ad):
    """(tür, teklif metni) — 'satin_alinan': birleşme şirketi başvuranın İÇİNE giriyor; 'satin_alma': başvuran alıcı taraf; None: birleşme yok."""
    t = metin.lower()
    if not re.search(r"agreement and plan of merger|merger agreement|business combination agreement|tender offer", t):
        return None, None
    kisa = re.escape(re.split(r"[\s,.]+", (ad or "").lower().strip())[0] or "§")
    hedef = re.search(r"(merge|merged|merging|merger of [^.]{0,60}?) (with and )?into (the company|" + kisa + r")\b", t)
    if not hedef:
        return "satin_alma", None
    f = re.search(r"\$\s?(\d+(?:\.\d+)?)[^.$]{0,40}?in cash", t)
    karma = re.search(r"right to receive.{0,300}?(\d+\.\d+ (validly issued.{0,60}?)?(of a |fully )?shares?\b|exchange ratio)", t)
    para = f"{float(f[1])}".replace(".", ",") if f else None
    return "satin_alinan", (f"; {para} $ nakit + hisse" if para and karma else "; karşılığı hisse" if karma else f"; hisse başına {para} $ nakit" if para else "")


def sekiz_k(f, metin, ad, url):
    """Bir 8-K → en önemli olay ya da None. metin: belge (gerekmediyse boş)."""
    m = set((f.get("items") or "").split(",")); t = metin.lower(); C = []
    b, teklif = birlesme(metin, ad) if m & {"1.01", "1.02", "2.01"} else (None, None)
    if "1.03" in m: C.append(("iflas", ""))
    if "4.02" in m: C.append(("bilanco_hata", ""))
    if "2.04" in m: C.append(("temerrut", ""))
    if "2.01" in m: C.append(("satin_alindi" if {"3.01", "5.01"} <= m else "tamamlandi", ""))
    if "3.01" in m and "5.01" not in m: C.append(("borsa" if re.search(r"transfer (of )?(its|the|our)?.{0,30}listing|voluntar", t) else "kot", ""))
    if "1.02" in m and "1.01" not in m and re.search(r"merger agreement|plan of merger", t[max(t.find("item 1.02"), 0):][:900]): C.append(("birlesme_iptal", ""))
    if "1.01" in m and "2.01" not in m:
        if b == "satin_alinan": C.append((b, teklif))
        elif b and re.search(r"entered into an? (agreement and plan of merger|merger agreement|business combination)", t): C.append((b, ""))
        elif re.search(r"at[- ]the[- ]market|equity distribution agreement|open market sale", t): C.append(("atm", ""))
        elif re.search(r"convertible (senior )?notes", t[:6000]): C.append(("cevrilebilir", ""))
        else: C.append(("borc" if "2.03" in m else "sozlesme", ""))
    elif "3.02" in m: C.append(("cevrilebilir" if "convertible" in t else "hisse", ""))
    if "8.01" in m and "1.01" not in m and re.search(r"at[- ]the[- ]market (offering|equity)|equity distribution agreement|open market sale agreement", t): C.append(("atm", ""))
    if "2.06" in m: C.append(("deger", ""))
    if "4.01" in m: C.append(("denetci", ""))
    if "5.02" in m: C.append(("yonetici", ""))
    if not C:
        return None
    C.sort(key=lambda c: SIRA[ONEM.get(c[0], "onemli")])
    return olay(f["date"], C[0][0], url, C[0][1])


def alti_k(f, metin, url):
    """Yabancı şirketin 6-K eki (basın bülteni): yalnız açık kalıplar."""
    t = metin[:6000].lower()
    for tur, k in (("temerrut", r"(received|notice of) .{0,60}\bdefault"), ("kot", r"(minimum bid|listing) (price )?(requirement|deficien|non-?compliance)"),
                   ("atm", r"at[- ]the[- ]market (offering|equity|program|issuance|sales)|\batm (offering|equity|program)"), ("cevrilebilir", r"convertible (senior )?(notes|debentures|bonds?)"),
                   ("hisse", r"(pricing|closing|announces?) (of )?(an? )?([\w$.-]+ ){0,5}(public|registered direct|equity) offering|private placement"),
                   ("satin_alma", r"(definitive|merger|arrangement) agreement (to|with)|agreement and plan of merger"), ("yonetici", r"appoint\w* .{0,60}chief (executive|financial)|steps? down|resign")):
        if re.search(k, t):
            return olay(f["date"], tur, url)
    return None


def tekille(L):
    """Aynı tür TEKRAR gün içinde bir kez (ilki kalır); yeniden eskiye sıralı."""
    out = []
    for o in sorted(L, key=lambda x: x["tarih"]):
        if not any(p["tur"] == o["tur"] and (date.fromisoformat(o["tarih"]) - date.fromisoformat(p["tarih"])).days <= TEKRAR for p in out):
            out.append(o)
    return sorted(out, key=lambda x: (x["tarih"], -SIRA[x["onem"]]), reverse=True)


def hedef_durumu(L):
    """Olay listesinden: şirket hâlâ satın alınma sürecinde mi → {tarih, metin} | None."""
    son = next((o for o in sorted(L, key=lambda x: x["tarih"], reverse=True) if o["tur"] in ("satin_alinan", "satin_alindi", "birlesme_iptal")), None)
    return {"tarih": son["tarih"], "metin": son["metin"]} if son and son["tur"] != "birlesme_iptal" else None


# ---------------------------------------------------------------- ABD (ağ)
def ek_metni(s, cik, f):
    """6-K'nın ilk 99 numaralı eki."""
    kok = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{f['acc'].replace('-', '')}/"
    ad = [x["name"] for x in ((D.get_json(s, kok + "index.json") or {}).get("directory") or {}).get("item") or []]
    ek = sorted(a for a in ad if re.search(r"99[._-]?\d?.*\.html?$|ex.?99", a, re.I) and a.lower().endswith((".htm", ".html")))
    return (duz(D.get_text(s, kok + ek[0], 60000)), kok + ek[0]) if ek else ("", D.filing_url(cik, f))


def tara(s, cik, rol, eski, bugun):
    sub = D.get_json(s, f"https://data.sec.gov/submissions/CIK{cik:010d}.json"); ad = (sub or {}).get("name") or ""; bas = str(bugun - timedelta(days=GERI))
    bak, L = set(eski.get("bakilan") or []), list(eski.get("olaylar") or [])
    for f in D.recent_filings(sub):
        if f["date"] < bas or f["acc"] in bak:
            continue
        form, url, o = f["form"], D.filing_url(cik, f), None
        if form in ("8-K", "8-K/A") and form == "8-K":
            m = set(f["items"].split(","))
            o = sekiz_k(f, duz(D.get_text(s, url, 400000)) if m & {"1.01", "1.02", "2.01", "3.01", "3.02", "8.01"} else "", ad, url)
        elif form == "6-K" and rol != "aday":
            t, u = ek_metni(s, cik, f); o = alti_k(f, t, u)
        elif form in KAYIT: o = olay(f["date"], "kayit", url, f" ({form})")
        elif form in ("424B5", "424B4"):
            tur = {"ATM": "atm", "hisse": "hisse", "dönüştürülebilir": "cevrilebilir"}.get(D.classify_doc(D.get_text(s, url), form)); o = olay(f["date"], tur, url) if tur else None
        elif form in ("SC 14D9", "SC TO-T", "SCHEDULE 14D9"): o = olay(f["date"], "satin_alinan", url)
        elif form.startswith("NT 10-"): o = olay(f["date"], "gecikme", url)
        else: continue
        bak.add(f["acc"])
        if o: L.append(o)
    gorulen = {f["acc"] for f in D.recent_filings(sub) if f["date"] >= bas}
    return {"olaylar": tekille([o for o in L if o["tarih"] >= bas]), "bakilan": sorted(bak & gorulen)}


def oku(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def yaz(p, doc):
    Path(p).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def simdi():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def abd(market):
    bugun = datetime.now(timezone.utc).date(); eski = oku(CIKTI["abd"]); H0 = eski.get("hisseler") or {}; S0 = eski.get("satin_alinan") or {}
    if eski.get("surum") != SURUM: H0 = {}
    rol = D.load_tickers(market)
    for t in S0: rol.setdefault(t, "aday")            # listeden elenen hedef şirket izlenmeye devam eder; anlaşma bozulursa geri döner
    s = D._session(); ciks = {v["ticker"].upper(): int(v["cik_str"]) for v in D.get_json(s, "https://www.sec.gov/files/company_tickers.json").values()}
    H, S, hata = {}, {}, []
    for t, r in sorted(rol.items()):
        cik = ciks.get(t.replace(".", "-").upper())
        try:
            if not cik: raise LookupError("CIK yok")
            H[t] = tara(s, cik, r, H0.get(t) or {}, bugun); h = hedef_durumu(H[t]["olaylar"])
        except Exception as e:  # noqa: BLE001 — bir hisse ötekileri durdurmaz; eski kayıt korunur
            hata.append(f"{t}: {type(e).__name__} {e}"[:160]); h = S0.get(t)
            if t in H0: H[t] = {**H0[t], "eski": True}
        if h and h["tarih"] >= str(bugun - timedelta(days=GERI)): S[t] = h
        if t in H and H[t]["olaylar"]: print(f"{t:6}", [(o["tarih"], o["tur"]) for o in H[t]["olaylar"][:6]])
    yaz(CIKTI["abd"], {"updated": simdi(), "surum": SURUM, "kaynak": "SEC EDGAR", "satin_alinan": S, "hata": hata, "hisseler": H})
    print(f"ABD: {len(H)} hisse, satın alınan {list(S)}, hata {len(hata)}"); print("\n".join(hata[:10]))
    return 1 if len(hata) > len(rol) // 2 else 0


# ---------------------------------------------------------------- BIST (başlık → tür)
ATLA = r"bilanço analizi|bülten[iı]? \(|günlük bülten|takas oranı|teknik öneri|toplantı notları|ziyaret notu|\(tablo\)|piyasalarda bugün|hedef fiyat|araştırma notu|net (kar|kâr|zarar)|endeks|fonun kullanım|işlem görmeye başla|likidite sağlayıcı"
BIST = [("iflas", r"konkordato|iflas"), ("yapilandirma", r"yeniden yapılandırma"), ("odeme", r"gecikmiş (maaş|borç|ödeme)|ödeme güçlüğü"), ("durdurma", r"işlem sırası.*(kapat|durdur)|kottan çık|yakın izleme|gözaltı pazar"),
        ("teklif", r"pay alım teklif|çağrı yükümlülü"), ("temerrut", r"temerrüt"), ("vbts", r"\bvbts\b|brüt takas|açığa satışa ve kredili"), ("gecikme", r"finansal rapor.{0,60}ek süre"),
        ("ceza", r"para ceza|tedbir|işlem yasağı|soruşturma|\bdava|yasaklama|suç duyuru"), ("borsa", r"(yıldız|ana|alt) pazar"),
        ("birlesme", r"birleşme|bölünme"), ("cevrilebilir", r"paya dönüştürülebilir|şarta bağlı sermaye|şartlı sermaye"),
        ("tahsisli", r"tahsisli"), ("beklenti", r"beklenti\w* (revize|düşür|yükselt|güncelle)"), ("bedelsiz", r"bedelsiz(?!.*bedelli)"), ("bedelli", r"bedelli (sermaye|pay)|sermaye.{0,60}bedelli|rüçhan"), ("sermaye", r"sermaye(si|sini)?\b.{0,40}?(artır|artış|artırım|çıkar)"),
        ("satin_alma", r"(pay|hisse|şirket)\w*.{0,60}(satın al(?!ma söz)|devral)|pay devri"), ("borc", r"tahvil|borçlanma arac|kira sertifika|sukuk|ihraç tavan|eurobond|kredi (söz|anlaş)"),
        ("temettu", r"temettü|k[aâ]r payı"), ("geri_alim", r"geri alım"), ("yonetici", r"genel müdür.*(ata|istifa|ayrıl)|yönetim kurulu.*(istifa|ata)"),
        ("sozlesme", r"sözleşme|anlaşma|ihale|sipariş|mutabakat")]


def kucuk(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def baslik(b):
    t = kucuk(b)
    if re.search(ATLA, t) and not re.search(r"yıldız pazar", t):
        return None
    return next((tur for tur, k in BIST if re.search(k, t)), None)


def bist(dosyalar):
    eski = oku(CIKTI["bist"]); H = dict(eski.get("hisseler") or {}) if eski.get("surum") == SURUM else {}; bas = str(date.today() - timedelta(days=GERI))
    for x in dosyalar:
        t, _, yol = x.partition("="); t = t.split(":")[-1].upper(); j = oku(yol); N = (j.get("data") or j).get("headlines")
        if N is None:
            print(f"{t}: haber dosyası okunamadı, eski kayıt korunuyor", file=sys.stderr); continue
        L = [o for o in (H.get(t) or {}).get("olaylar") or []]; var = {o["url"] for o in L}
        for n in N:
            tur, url = baslik(n["title"]), n.get("link") or ""
            if tur and url not in var:
                L.append(olay(datetime.fromtimestamp(n["published"], timezone(timedelta(hours=3))).strftime("%Y-%m-%d"), tur, url))
        H[t] = {"olaylar": tekille([o for o in L if o["tarih"] >= bas]), "bakildi": str(date.today())}
        print(f"{t:6}", [(o["tarih"], o["tur"]) for o in H[t]["olaylar"][:8]])
    yaz(CIKTI["bist"], {"updated": simdi(), "surum": SURUM, "kaynak": "TradingView haberleri (Matriks, Reuters; KAP kaynaklı)", "satin_alinan": {}, "hisseler": H})
    return 0


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument("pazar", choices=["abd", "bist"]); a.add_argument("--market", default=""); a.add_argument("--haber", nargs="+", default=[])
    a = a.parse_args(argv)
    return abd(a.market) if a.pazar == "abd" else bist(a.haber)


if __name__ == "__main__":
    sys.exit(main())
