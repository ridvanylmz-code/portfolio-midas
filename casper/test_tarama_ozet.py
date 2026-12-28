"""python3 -m pytest -q casper/test_tarama_ozet.py  (internet gerekmez)"""
import os, sys
import pytest
pd = pytest.importorskip("pandas")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tarama_ozet as to

def tablo(*L): return pd.DataFrame([dict(periyot=p, pazar="ABD", hisse=h, durum=d, giris=g, stop=g * .9, h100=g * 1.3, uzaklik_atr=u, puan=1.0, guc_sirasi=50.0, izlenen=i, eski_giris=float('nan'), eski_stop=float('nan')) for p, h, d, g, u, i in L])

def test_yalniz_yeni_olanlar():
    E = tablo(("1D", "AAA", "Yeni giriş", 10., -.2, False), ("1D", "BBB", "Kırılım bekliyor", 20., .5, False))
    Y = tablo(("1D", "AAA", "Yeni giriş", 10., -.4, False), ("1D", "BBB", "Yeni giriş", 20., -.1, False)); s = to.ozet(Y, E)
    assert "BBB" in s and "AAA" not in s and to.ozet(E, E) == ""

def test_saatlik_sinyal_yalniz_izlenen_hissede():
    Y = tablo(("1h", "CCC", "Yeni giriş", 10., -.2, False), ("1h", "RKLB", "Yeni giriş", 60., -.2, True), ("1D", "UAMY", "Kırılım bekliyor", 3., 2., True)); s = to.ozet(Y, None)
    assert "RKLB" in s and "CCC" not in s and "UAMY" not in s                       # UAMY girişe 1 ATR'den uzak

def test_uzun_liste_kisalir():
    s = to.ozet(tablo(*[("1D", f"H{i}", "Yeni giriş", 10., -.2, False) for i in range(20)]), None); assert "ve 12 hisse daha" in s and s.count("giriş 10,00") == to.COK

def test_eksik_tarama_yayinlanmaz(tmp_path, monkeypatch):
    (tmp_path / "tarama").mkdir(); (tmp_path / "tarama/son.md").write_text("Tarama: 25.12.2026 05:00 (İstanbul) · 90 hisse · yalnız", encoding="utf-8")
    monkeypatch.setattr(to, "BURA", str(tmp_path)); monkeypatch.setattr(sys, "argv", ["x", "yok.csv", str(tmp_path / "o")])
    with pytest.raises(SystemExit, match="90 hisse"): to.main()

def test_acik_eski_plan_mesajda_yazar():
    Y = tablo(("1D", "CPRT", "Yeni giriş", 30., -.2, False), ("1D", "DDD", "Yeni giriş", 10., -.2, False)); Y.loc[0, ["eski_giris", "eski_stop"]] = [25., 22.5]; s = to.ozet(Y, None)
    assert [("eski plan açık" in x) for x in s.split("\n") if x.startswith(("CPRT", "DDD"))].count(True) == 1 and "giriş 25,00, stop 22,50" in s and "İkinci alım sayma" in s
    assert "ski plan" not in to.ozet(Y.iloc[1:], None)
