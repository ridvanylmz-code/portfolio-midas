"""scripts/karne_bist.py: TMS 29 sütunlarını aynı aya çevirme (gerçek FROTO/THYAO rakamlarıyla), sorular, medyan. + porsiyon kutusu."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import karne_bist as B  # noqa: E402

E = json.loads((ROOT / "market" / "tufe.json").read_text(encoding="utf-8"))["endeks"]
CIRO = {"FROTO": {"2024Q3": 539.4, "2024Q4": 778.8, "2025Q2": 482.67, "2025Q3": 755.51, "2025Q4": 1032.86, "2026Q2": 427.07, "2026Q3": 679.78},
        "THYAO": {"2024Q3": 551.93, "2024Q4": 975.71, "2025Q3": 690.83, "2025Q4": 1187.82, "2026Q3": 981.03}}


def tablo(s, doviz=False):
    return B.Tablo({"3C": ["Satış", CIRO[s]]}, E, doviz)


def test_froto_aciklanan_ucuncu_ceyrek():
    T = tablo("FROTO")
    a, b = T.ceyrek("3C", 2026, 3), T.ceyrek("3C", 2025, 3)
    assert a == pytest.approx(228.9, abs=.2)                 # şirketin açıkladığı 3Ç26 ciro (mlr ₺)
    assert round((a / b - 1) * 100) == -7                    # ve açıklanan yıllık değişim
    now, once = T.akis("3C")
    assert now == pytest.approx(957.1, abs=.2) and now / once - 1 == pytest.approx(-.065, abs=.005)


def test_dovizle_raporlayan_yil_sonu_sutunu():
    T = tablo("THYAO", True)
    now, _ = T.akis("3C")
    nominal = 981.03 + 955.5 - 690.83                        # yayımlanan nominal rakamlar
    assert nominal < now < nominal * 1.08                    # yalnız 4. çeyrek ve 9 ay arası çevrim farkı


def test_endeks_yoksa_uydurulmaz():
    T = B.Tablo({"3C": ["Satış", CIRO["FROTO"]]}, {k: v for k, v in E.items() if k != "2026-09"})
    assert T.akis("3C") == (None, None)


def ham(**ek):
    d = ["2024Q3", "2024Q4", "2025Q3", "2025Q4", "2026Q3"]
    x = {"3C": [60, 80, 90, 120, 100], "3H": [6, 8, 9, 12, 15], "3D": [12, 16, 20, 26, 25], "3Z": [3, 4, 5, 7, 9], "4C": [5, 7, 8, 11, 14],
         "4CAI": [-1, -1, -2, -3, -3], "4B": [1, 1, 2, 3, 3], "4CBC": [0] * 5, "1BL": [90, 95, 100, 110, 120], "1A": [40, 45, 50, 55, 70], "2A": [30, 30, 30, 30, 28],
         "2B": [10] * 5, "2O": [50, 55, 60, 70, 82], "2OCE": [20, 20, 25, 25, 35], "1AA": [5, 6, 7, 8, 20], "1AB": [0] * 5, "2AA": [5] * 5, "2BA": [5] * 5}
    x.update(ek)
    return {k: [k, dict(zip(d, v))] for k, v in x.items()}


def test_sorular_net_borc_ve_sektor_medyani():
    k = B.hesapla("AAA", ham(), E, {"price_earnings_ttm": 5, "price_book_ratio": 1}, {"fk": 10, "pd": 1.5}, "KIMYA", date(2026, 12, 27))
    s = {q["soru"]: q for q in k["sorular"]}
    assert s["Sağlam mı?"]["sonuc"] == "iyi" and "net nakitte" in s["Sağlam mı?"]["metin"]
    assert s["Ucuz mu?"]["sonuc"] == "iyi" and "medyanı 10,0" in s["Ucuz mu?"]["metin"] and "reel" in s["Büyüyor mu?"]["metin"]
    z = B.hesapla("AAA", ham(**{"4CBC": [0, 0, 0, 0, 5], "3Z": [3, 4, 5, 7, -9]}), E, {"price_book_ratio": .5, "market_cap_basic": 100}, {"fk": 10, "pd": 1.5}, "KIMYA", date(2026, 12, 27))
    assert z["sorular"][4]["sonuc"] == "orta" and any("bedelli" in x for x in z["eksi"])   # zarar eden 'ucuz' sayılmaz
    assert dict(map(tuple, z["kosullar"]))["Bedelli sermaye artırımı yok"] is False


def test_medyan_en_az_bes_sirket():
    U = {"stock_group": {"GYO1": "GYO"}, "industry_group": {}, "sector_group": {"Utilities": "ELEKTRIK"}}
    r = [dict(name=f"E{i}", sector="Utilities", industry="x", price_earnings_ttm=i + 1, price_book_ratio=None) for i in range(5)]
    G, M = B.medyanlar(r + [dict(name="GYO1", sector="Finance", industry="x", price_earnings_ttm=3, price_book_ratio=1)], U)
    assert M["ELEKTRIK"] == {"fk": 3, "pd": None} and M["GYO"] == {"fk": None, "pd": None} and G["GYO1"] == "GYO"


def test_porsiyon_kutusu_deftere_girer(tmp_path, monkeypatch):
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives import serialization as S
    from cryptography.hazmat.primitives.asymmetric import rsa
    import defter as D
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = k.private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, S.NoEncryption()).decode()
    pub = k.public_key().public_bytes(S.Encoding.PEM, S.PublicFormat.SubjectPublicKeyInfo)
    (tmp_path / "defter/inbox").mkdir(parents=True)
    kutu = D.box_seal(dict(type="porsiyon", pazar="abd", boy={"AAA": 12, "BBB": 0}), pub)
    assert "AAA" not in json.dumps(kutu)
    (tmp_path / "defter/inbox/porsiyon_abd.box.json").write_text(json.dumps(kutu))
    monkeypatch.setattr(D.common, "path", lambda p: tmp_path / p)
    monkeypatch.setattr(D.common, "load_json", lambda p, *a: {"pem": pem})
    d = {}
    assert D.porsiyon_al(d) == 1 and d["porsiyon"] == {"abd": {"AAA": 12}} and D.porsiyon_al(d) == 0
    (tmp_path / "defter/inbox/porsiyon_abd.box.json").write_text(json.dumps(D.box_seal(dict(type="porsiyon", pazar="abd", boy={"CCC": 3}), pub)))
    assert D.porsiyon_al(d) == 1 and d["porsiyon"]["abd"] == {"AAA": 12, "CCC": 3}      # kutuda olmayan korunur
    (tmp_path / "defter/inbox/porsiyon_abd.box.json").write_text(json.dumps(D.box_seal(dict(type="porsiyon", pazar="abd", boy={"AAA": 0}), pub)))
    assert D.porsiyon_al(d) == 1 and d["porsiyon"]["abd"] == {"CCC": 3}                 # 0 siler
