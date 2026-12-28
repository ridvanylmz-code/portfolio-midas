"""scripts/olaylar.py: SEC 8-K ve Türkçe haber başlığı sınıflandırması (uydurma metinler)."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import olaylar as O  # noqa: E402

HEDEF = "Item 1.01 On May 1, Acme, Inc. (the Company) entered into an Agreement and Plan of Merger with Big, Inc. (Parent). Merger Sub will merge with and into the Company. Each share converts into the right to receive $47.50 in cash, without interest."
ALICI = "Item 1.01 On May 1, Acme, Inc. (the Company) entered into an Agreement and Plan of Merger with Tiny Corp. A subsidiary of the Company will merge with and into Tiny Corp, with Tiny Corp surviving."


def k(items, metin=""):
    o = O.sekiz_k(dict(items=items, date="2026-05-01"), metin, "Acme, Inc.", "https://x")
    return o and (o["tur"], o["onem"])


def test_birlesme_yonu():
    o = O.sekiz_k(dict(items="1.01,9.01", date="2026-05-01"), HEDEF, "Acme, Inc.", "u")
    assert (o["tur"], o["onem"]) == ("satin_alinan", "kritik") and "47,5 $" in o["metin"]
    assert k("1.01,9.01", ALICI) == ("satin_alma", "onemli")
    assert k("1.01,2.03,9.01", "Item 1.01 entered into a credit agreement") == ("borc", "bilgi")
    assert k("1.01,3.02", "Item 1.01 Indenture. 2.875% Convertible Senior Notes due 2033") == ("cevrilebilir", "onemli")


def test_gercek_yanlislar():
    """28.12.2026 taramasında görülen hatalar: bölünme, kredi iptali, tahvil metnindeki 'default', hisseli birleşme."""
    assert k("1.01,2.01,5.01", "distribution of common stock") == ("tamamlandi", "onemli")
    assert k("1.02", "Item 1.02 The term loan credit agreement was repaid and terminated. " + "x" * 900 + " merger agreement") is None
    f = dict(date="2026-05-01")
    assert O.alti_k(f, "Closes $125 million convertible bond offering. Customary exceptions include an event of default.", "u")["tur"] == "cevrilebilir"
    assert O.alti_k(f, "The Company received a notice of default from its lender", "u")["tur"] == "temerrut"
    assert O.alti_k(f, "Conference call. Risks include changes at the market level.", "u") is None
    m = HEDEF.replace("$47.50 in cash", "0.1042 shares of Parent common stock and $26.25 in cash")
    assert "nakit + hisse" in O.sekiz_k(dict(items="1.01", date="2026-05-01"), m, "Acme, Inc.", "u")["metin"]


def test_kritik_maddeler_ve_onemsizler():
    assert k("4.02") == ("bilanco_hata", "kritik") and k("1.03,5.02") == ("iflas", "kritik")
    assert k("3.01", "notice of minimum bid price deficiency") == ("kot", "kritik")
    assert k("3.01", "will voluntarily transfer the listing of its stock to Nasdaq") == ("borsa", "bilgi")
    assert k("2.02,9.01") is None and k("7.01,9.01") is None
    assert k("2.01,3.01,5.01") == ("satin_alindi", "kritik") and k("2.01,9.01") == ("tamamlandi", "onemli")


def test_hedef_anlasma_bozulunca_geri_doner():
    a, b = O.olay("2026-05-01", "satin_alinan", "u"), O.olay("2026-08-01", "birlesme_iptal", "u")
    assert O.hedef_durumu([a])["tarih"] == "2026-05-01" and O.hedef_durumu([a, b]) is None and O.hedef_durumu([]) is None


def test_bist_basliklari():
    for b, tur in {"X Şirketi tahsisli sermaye artırımı kararı aldı": "tahsisli", "X %100 bedelli sermaye artırımı başvurusu yaptı": "bedelli", "X bedelsiz sermaye artırımı": "bedelsiz", "SPK, X'in kira sertifikası başvurusuna onay verdi": "borc",
                   "X ile Y birleşmesine SPK'dan onay": "birlesme", "X hakkında işlem yasağı": "ceza", "X, bir kurumla satın alma sözleşmesi imzaladı": "sozlesme",
                   "X paylarının %60'ı Y tarafından satın alındı": "satin_alma", "Bilanço analizi - X (Kurum)": None, "X 9 aylık net karı 5 TL": None, "KONKORDATO İLAN EDİLDİ: X": "iflas", "X, finansal yeniden yapılandırma başvurusunda bulundu": "yapilandirma",
                   "X ile Y arasında 14.550.000 euro bedelli sözleşme imzalandı": "sozlesme", "VBTS kapsamında X.E payları açığa satışa ve kredili işlemlere konu edilemeyecek": "vbts",
                   "X, 2026 yılı beklentilerini revize etti": "beklenti", "Sermaye Artırımından Elde Edilen Fonun Kullanımına İlişkin Rapor": None}.items():
        assert O.baslik(b) == tur, b


def test_bist_baslik_metni_saklanmaz(tmp_path, monkeypatch):
    c = tmp_path / "o.json"; monkeypatch.setitem(O.CIKTI, "bist", c); h = tmp_path / "h.json"
    import time
    n = lambda i, b: dict(title=b, link=f"https://t/{i}", published=int(time.time()) - i * 86400)
    h.write_text(json.dumps(dict(data=dict(headlines=[n(1, "GİZLİBAŞLIK tahsisli sermaye artırımı"), n(3, "GİZLİBAŞLIK tahsisli onay"), n(40, "GİZLİBAŞLIK tahvil ihracı")]))))
    O.bist([f"BIST:AAA={h}"]); O.bist([f"AAA={h}"]); O.bist(["AAA=/yok.json"])
    d = json.loads(c.read_text()); assert "GİZLİBAŞLIK" not in c.read_text() and [x["tur"] for x in d["hisseler"]["AAA"]["olaylar"]] == ["tahsisli", "borc"]


def test_bugun_ekraninda_olay():
    from test_gunluk import NODE, gun
    if not NODE: return
    ol = lambda onem, d: dict(tarih=d, tur="x", onem=onem, metin="OLAY", url="")
    r = gun({"A": 100, "B": 100}, [], elde=("A", "B"), O=dict(hisseler=dict(A=dict(olaylar=[ol("kritik", "2026-12-24")]), B=dict(olaylar=[ol("onemli", "2026-12-20"), ol("bilgi", "2026-12-27"), ol("onemli", "2026-11-01")]))))
    assert r["Y"] == [("A", ["OLAY"])] and r["K"] == [("B", ["OLAY"])]
