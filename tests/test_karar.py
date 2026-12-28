"""Karar takibi: teknik/kod/sinyal_log.py (kırılım kaydı) ve docs/karar.js (telefonda eşleme). Gerçek pozisyon yok."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "teknik" / "kod"))
import sinyal_log as SL  # noqa: E402

NODE = shutil.which("node")
js = pytest.mark.skipif(NODE is None, reason="node yok")


def test_kirilim_yalniz_yeni_ve_tarihten_sonra():
    d = pd.DataFrame({"t": pd.to_datetime(["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22"]), "c": [11, 9, 9, 11, 9, 8]})
    L = pd.Series([10.0] * 6)
    assert SL.kirilimlar(d, L, "2026-12-01") == [(1, 3), (4, None)]
    assert SL.kirilimlar(d, L, "2026-12-17") == [(4, None)]     # yürürlükten önce kırılmış olan sayılmaz


def _s(i, donus=None, tf="1s", fiyat=10):
    return dict(id=i, hisse="AAA", tf=tf, tarih="2026-12-20", bar="2026-12-20 " + i, seviye=11, fiyat=fiyat, kalan=2, donus=donus)


def test_birlestir_ilk_kaydi_degistirmez():
    k = SL.birlestir([_s("a")], [_s("a", dict(tarih="2026-12-21", fiyat=12), fiyat=99), _s("b")], "2026-12-24")
    assert [x["id"] for x in k] == ["a", "b"] and k[0]["fiyat"] == 10 and k[0]["donus"]["fiyat"] == 12
    c = SL.birlestir([_s("c1", tf="cekirdek")], [_s("c2", tf="cekirdek")], "2026-12-24")
    assert len(c) == 1                                          # açık çekirdek stop yeni planda ikinci kez yazılmaz
    assert SL.birlestir([_s("a")], [], "2028-12-24") == []      # eski kayıt temizlenir


def node(ifade, veri):
    kod = ("global.window={};global.document={};global.localStorage={getItem:function(){return null}};"
           f"require({json.dumps(str(ROOT / 'docs' / 'karar.js'))});var V=JSON.parse(require('fs').readFileSync(0,'utf8')),K=window.KararView;"
           f"console.log(JSON.stringify({ifade}))")
    r = subprocess.run([NODE, "-e", kod], input=json.dumps(veri), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def sig(h, tf, tarih, fiyat, kalan, donus=None):
    return dict(id=h + tf + tarih, hisse=h, tf=tf, tarih=tarih, bar=tarih + " 10:00", seviye=fiyat + 1, fiyat=fiyat, kalan=kalan, donus=donus)


def tx(a, t, d, s, p, **k):
    return dict(action=a, ticker=t, date=d, shares=s, price=p, **k)


def calis(sinyal, islem, eldeki, fiyat, pors=None):
    return node("K.hesap(V.SL,V.H,V.P,V.Q,V.pors)", dict(SL=dict(sinyaller=sinyal, son_bar="2026-12-24"), H=dict(transactions=islem), pors=pors or {},
                P=dict(portfolio={k: dict(shares=v, cost_basis=1) for k, v in eldeki.items()}), Q=dict(quotes={k: dict(c=v) for k, v in fiyat.items()})))


@js
def test_haftalik_bekliyor_ve_beklemenin_etkisi():
    r = calis([sig("AAA", "4s", "2026-12-22", 100, 1), sig("AAA", "1H", "2026-12-24", 90, 0)], [], {"AAA": 40}, {"AAA": 81})
    assert len(r["acik"]) == 1 and r["acik"][0]["s"]["tf"] == "1H" and r["acik"][0]["hedef"] == 40    # en ağır sinyal gösterilir
    assert abs(r["acik"][0]["etki"] + 10) < 1e-9 and r["oran"] is None    # yeni sinyal orana girmez


@js
def test_uygulandi_gecikme_ve_ayni_gun_satisi():
    s = [sig("AAA", "1H", "2026-12-18", 100, 0)]
    r = calis(s, [tx("sell", "AAA", "2026-12-18", 10, 105), tx("sell", "AAA", "2026-12-22", 20, 90), tx("sell", "AAA", "2026-12-23", 20, 80)], {}, {"AAA": 70})
    u = r["uygulanan"][0]                                                      # cuma kapanışından önceki satış sinyale sayılmaz
    assert u["s0"] == 40 and u["gun"] == 5 and abs(u["etki"] + 15) < 1e-9 and not r["acik"]


@js
def test_porsiyon_boyu_ve_zaten_uygun():
    s = [sig("AAA", "4s", "2026-12-22", 100, 1)]
    assert calis(s, [], {"AAA": 10}, {"AAA": 95}, {"AAA": 10})["acik"] == []                # elde zaten 1 porsiyon
    a = calis(s, [], {"AAA": 40}, {"AAA": 95})["acik"][0]
    assert a["tahmin"] and a["hedef"] == 30                                              # girilmezse dört eşit parça
    k = calis(s, [tx("sell", "AAA", "2026-12-23", 10, 95)], {"AAA": 30}, {"AAA": 95})["acik"][0]
    assert k["d"] == "kismen" and k["satilan"] == 10


@js
def test_elde_olmayan_geri_alinan_ve_donen():
    s = [sig("BBB", "1H", "2026-12-18", 100, 0), sig("AAA", "4s", "2026-12-21", 100, 1, dict(tarih="2026-12-21", fiyat=101)),
         sig("AAA", "4s", "2026-12-22", 100, 1, dict(tarih="2026-12-24", fiyat=104))]
    r = calis(s, [tx("sell", "AAA", "2026-12-23", 40, 95, undone=True)], {"AAA": 40}, {"AAA": 105})
    assert [x["d"] for x in r["hepsi"]] == ["anlik", "dondu"] and len(r["donen"]) == 1 and abs(r["donen"][0]["etki"] - 4) < 1e-9 and not r["acik"]


@js
def test_alim_uyarisi():
    r = calis([sig("AAA", "1H", "2026-12-18", 100, 0)], [tx("buy", "AAA", "2026-12-21", 5, 90)], {"AAA": 45}, {"AAA": 90})
    assert r["acik"][0]["alim"] and r["acik"][0]["s0"] == 40


@js
def test_cikis_kalitesi():
    b = [[f"2026-11-{i:02d}", 100, 100 + i, 90, 100] for i in range(1, 29)]
    H = dict(transactions=[tx("buy", "AAA", "2026-11-02", 10, 100), tx("sell", "AAA", "2026-11-10", 5, 105, cost_basis_after=100),
                           tx("sell", "AAA", "2026-11-12", 5, 95, cost_basis_after=100), tx("sell", "ZZZ", "2026-11-12", 5, 95, cost_basis_after=100)])
    r = node("K.cikis(V.H,V.B)", dict(H=H, B=dict(bars=dict(AAA=b))))
    assert r["say"] == 3 and len(r["olculen"]) == 2 and abs(r["yakalama"] - 50) < 1e-9 and r["eriyen"] == 1
    assert abs(r["olculen"][0]["mae"] + 10) < 1e-9 and r["sonraN"] == 2


@js
def test_dort_hesap_ayri_izlenir():
    """islem.json'dan: aynı hisse iki hesapta; biri satmış, öteki bekliyor. Kayıt dışı fark (recon) eldekine eklenir."""
    I = dict(rows=[dict(acc="midas_usd", act="buy", sym="AAA", qty=40, px=9, d="2026-11-02"), dict(acc="midas_usd", act="sell", sym="AAA", qty=40, px=9, d="2026-12-21"),
                   dict(acc="ibkr", act="open", sym="AAA", qty=5, d="2026-11-01"), dict(acc="midas_tr", act="buy", sym="AAA", qty=7, px=1, d="2026-11-02")],
             recon=[dict(acc="ibkr", sym="AAA", held=8, net=5, diff=3)])
    r = node("K.topla(V.SL,K.kitaplar(V.I,'us'),V.Q,V.B,{})", dict(I=I, Q=dict(quotes={}), B=dict(bars=dict(AAA=[["2026-12-24", 1, 1, 1, 80]])),
             SL=dict(son_bar="2026-12-24", sinyaller=[sig("AAA", "1H", "2026-12-18", 100, 0)])))
    assert [x["ad"] for x in r["uygulanan"]] == ["Midas-USD"] and r["uygulanan"][0]["gun"] == 3
    assert [(x["ad"], x["hedef"]) for x in r["acik"]] == [("IBKR", 8)] and abs(r["acik"][0]["etki"] + 20) < 1e-9   # kotasyon yoksa son günlük kapanış
    y = node("K.topla(V.SL,K.kitaplar(V.I,'us'),{},null,{})", dict(I=I, SL=dict(son_bar="2026-12-18", sinyaller=[sig("AAA", "1H", "2026-12-18", 100, 0)])))
    assert y["acik"][0]["yeni"] and y["toplam"] == 1                                        # yeni sinyal henüz gecikme sayılmaz


@js
def test_porsiyon_boyu_otomatik_gelir():
    """Elle verilmiş boy yalnız Midas'ta; öteki hesapta varsayılan 1.200 $ / 20.000 TL (sinyal fiyatından); kutudaki sayı önceliklidir."""
    I = dict(rows=[dict(acc=a, act="buy", sym="AAA", qty=40, px=9, d="2026-11-02") for a in ("midas_usd", "ibkr")], recon=[], porsiyon=dict(abd=dict(AAA=15)))
    v = dict(I=I, SL=dict(son_bar="2026-12-24", sinyaller=[sig("AAA", "4s", "2026-12-22", 100, 1)]))
    f = "K.topla(V.SL,K.kitaplar(V.I,'us'),{},null,%s).acik.map(function(o){return [o.ad,o.hedef,o.tahmin]})"
    assert node(f % "{}", v) == [["Midas-USD", 25, False], ["IBKR", 28, False]]
    assert node(f % "{'midas_usd:AAA':20}", v)[0] == ["Midas-USD", 20, False]


def test_varsayilan_porsiyon_telefon_ve_analiz_ayni(tmp_path):
    import re
    sys.path.insert(0, str(ROOT / "teknik"))
    import haftalik as HF
    m = re.search(r"PORSIYON=\{us:(\d+),bist:(\d+)\}", (ROOT / "docs/karar.js").read_text())
    assert HF.PORSIYON == {"abd": int(m[1]), "bist": int(m[2])} == {"abd": 1200, "bist": 20000}
    assert [HF.porsiyon_varsayilan("abd", 100), HF.porsiyon_varsayilan("abd", 400), HF.porsiyon_varsayilan("bist", 336), HF.porsiyon_varsayilan("bist", 25000)] == [12, 3, 60, 1]
    f = tmp_path / "p.json"                                   # oto değere eşit sayı elle sayılmaz; değiştirilen sayı korunur
    f.write_text(json.dumps(dict(SASA=8000, THYAO=50, oto=dict(SASA=8000, THYAO=30))))
    assert HF.porsiyon_yukle("bist", str(f)) == {"THYAO": 50}


def test_varsayilan_porsiyonda_eksik_satilmis_sayilmaz():
    sys.path.insert(0, str(ROOT / "teknik"))
    import haftalik as HF
    def o(): return dict(emirler=[dict(tip="al", emir="Sattığını geri al (yarım)"), dict(tip="stop", merdiven=True, kalan=1, emir="SAT")])
    a = o(); HF.porsiyon_doldur(a, 15, 10, True, 0)
    assert "adet" not in a["emirler"][0] and a["emirler"][1]["adet"] == 5 and "satılmış" not in a["gercek"]
    b = o(); HF.porsiyon_doldur(b, 15, 10, True, 6)
    assert b["emirler"][0]["adet"] == 3
    I = [dict(zaman="2026-12-20T10:00", islem="SATIŞ", hisse="A", adet=6), dict(zaman="2026-12-21T10:00", islem="ALIŞ", hisse="A", adet=2), dict(zaman="2026-10-01T10:00", islem="SATIŞ", hisse="A", adet=9)]
    assert HF.son_satilan(I, "A", "2026-12-28") == 4


@js
def test_bir_saatlik_yalniz_uyari():
    """28.12.2026 kararı: 1 saatlik kırılım satış üretmez; eski kayıtlar da gösterilmez."""
    assert calis([sig("AAA", "1s", "2026-12-22", 100, 2)], [], {"AAA": 40}, {"AAA": 95})["hepsi"] == []
    import merdiven as M
    assert set(M.KALAN) == {"4s", "1H"}
    x = dict(yontem="EMA89", seviye=10.0, kapanis=9.0, alti=True, kac_bar=1, gecerli=True, yeni=True, kirilim_kapanis="2026-12-22", kirilim_fiyat=9.0, kirilim_bar="2026-12-22")
    ust, E = M.emirler("AAA", {"1s": x})
    assert ust is None and all(e["tip"] != "stop" for e in E)


@js
def test_sabit_boy_hesap_basina():
    I = dict(rows=[dict(acc=a, act="buy", sym=h, qty=40, px=9, d="2026-11-02") for a in ("midas_tr", "info_tr") for h in ("SASA", "YENI")], recon=[], porsiyon=dict(bist={"SASA": 10, "info_tr:SASA": 5}))
    v = dict(I=I, SL=dict(son_bar="2026-12-24", sinyaller=[sig(h, "4s", "2026-12-22", 1000, 1) for h in ("SASA", "YENI")]))
    r = node("K.topla(V.SL,K.kitaplar(V.I,'bist'),{},null,{}).hepsi.map(function(o){return [o.ad,o.s.hisse,o.p]})", v)
    assert sorted(r) == [["Info-TR", "SASA", 5], ["Info-TR", "YENI", 20], ["Midas-TR", "SASA", 10], ["Midas-TR", "YENI", 20]]
