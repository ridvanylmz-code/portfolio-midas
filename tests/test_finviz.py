"""finviz.py: short eşiği, içeriden işlem toplama, tekrar bildirmeme, ilk kayıtta sessizlik, site bozulunca eski veri. Ağ yok."""
from datetime import date

import pytest
from conftest import read_json, write_json

BUGUN = date(2026, 12, 23)


def satir(tur="Sale", deger=300000.0, gun="Dec 22 '26", kisi="Ali V", adet=10.0):
    return {"Insider Trading": kisi, "Relationship": "CFO", "Date": gun, "Transaction": tur, "#Shares": adet, "Value ($)": deger}


def nota(durum="Downgrade", gun="2026-12-21"):
    return {"Date": gun, "Status": durum, "Outer": "Banka", "Rating": "Buy → Hold", "Price": "$24 → $12"}


def temel(s="26.67%"):
    return {"Short Float": s, "Short Ratio": "1.74"}


def test_sayi(load):
    f = load().finviz
    assert [f.sayi(x) for x in ("29.00%", "12.3M", "-", None, "1,250", "abc")] == [29.0, 12.3e6, None, None, 1250.0, None]


def test_short_esigi_kademeli_degisimi_de_yakalar(load):
    f = load().finviz
    k, _ = f.hisse_kaydi("AAA", temel("20%"), None, None, None, BUGUN)
    k, o = f.hisse_kaydi("AAA", temel("21.5%"), None, None, k, BUGUN)
    assert not o and k["short_ref"] == 20
    k, o = f.hisse_kaydi("AAA", temel("23%"), None, None, k, BUGUN)      # her adım küçük, toplam 3 puan
    assert len(o) == 1 and "arttı: %20,0 → %23,0" in o[0]["metin"] and k["short_ref"] == 23
    assert not f.hisse_kaydi("AAA", temel("23%"), None, None, k, BUGUN)[1]


def test_iceriden_toplanir_ve_bir_kez_bildirilir(load):
    f = load().finviz
    k, _ = f.hisse_kaydi("AAA", temel(), [], [], None, BUGUN)
    ham = [satir(deger=60000.0), satir(deger=70000.0), satir("Proposed Sale", 9e6), satir("Option Exercise", 9e6),
           satir("Buy", 5000.0, kisi="Az"), satir("Buy", 25000.0, kisi="Çok"), satir(deger=9e6, gun="Jan 02 '26", kisi="Eski")]
    k, o = f.hisse_kaydi("AAA", temel(), ham, [nota(), nota("Reiterated")], k, BUGUN)
    assert sorted(x["metin"] for x in o) == ["Banka düşürdü: Buy → Hold, hedef $24 → $12", "CFO 130 bin $ sattı", "CFO 25 bin $ aldı"]
    assert (k["al90"], k["sat90"]) == (30000, 130000)
    assert not f.hisse_kaydi("AAA", temel(), ham, [nota()], k, BUGUN)[1]


def test_ilk_kayit_sessiz_sonraki_yeni_islem_bildirilir(load, tmp_path, outbox):
    f = load().finviz
    write_json(tmp_path, "docs/data/symbols.json", {"tickers": ["AAA"]})
    veri = [satir()]
    cek = lambda t: (temel(), list(veri), None)  # noqa: E731
    assert f.main([], cek, BUGUN) == 0
    assert outbox() == [] and len(read_json(tmp_path, "docs/data/finviz.json")["olaylar"]) == 1
    veri.insert(0, satir("Buy", 50000.0, "Dec 23 '26", "Yeni <b>"))
    f.main([], cek, BUGUN)
    f.main([], cek, BUGUN)
    assert len(outbox()) == 1 and "50 bin $ aldı" in outbox()[0] and "300 bin" not in outbox()[0]


def test_site_bozulursa_eski_veri_kalir(load, tmp_path, outbox):
    f = load().finviz
    write_json(tmp_path, "docs/data/symbols.json", {"tickers": ["AAA", "BBB", "CCC"]})
    f.main([], lambda t: (temel(), None, None), BUGUN)
    f.main([], lambda t: (temel("-" if t == "AAA" else "26.67%"), None, None), BUGUN)   # tek hisse okunamadı
    d = read_json(tmp_path, "docs/data/finviz.json")
    assert d["errors"] == ["AAA"] and d["tickers"]["AAA"]["stale"] and d["tickers"]["AAA"]["short"] == 26.67
    assert "stale" not in d["tickers"]["BBB"]
    assert f.main([], lambda t: ({}, None, None), BUGUN) == 1                            # hepsi: dosyaya dokunulmaz
    assert read_json(tmp_path, "docs/data/finviz.json") == d


@pytest.mark.parametrize("s", ["", "-", "900%"])
def test_gecersiz_short_hata(load, s):
    with pytest.raises(ValueError):
        load().finviz.hisse_kaydi("AAA", temel(s), None, None, None, BUGUN)
