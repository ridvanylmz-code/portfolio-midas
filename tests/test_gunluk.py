"""docs/gunluk.js: günün kararı. Uydurma portföy; plan metinleri gerçek salinim.json ile de denetlenir."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node yok")


def node(kod, veri):
    bas = "global.window={};global.document={};global.localStorage={getItem:function(){return null}};" + "".join(
        f"require({json.dumps(str(ROOT / 'docs' / f))});" for f in ("karar.js", "gunluk.js"))
    r = subprocess.run([NODE, "-e", bas + "var V=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(" + kod + "))"],
                       input=json.dumps(veri), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-700:]
    return json.loads(r.stdout)


def p(tip, f, emir, h="A", **k):
    return dict(hisse=h, tip=tip, fiyat=f, emir=emir, kosul="k · bant", hafta="2026-12-24", **k)


CEK = "1 porsiyon çekirdek sat (kapanış)"


def gun(fiyat, plan, acik=(), sl=(), elde=("A",), **k):
    P = dict(portfolio={t: dict(shares=1, cost_basis=50) for t in elde}, watchlist=k.pop("watch", []), buy_zones=k.pop("zones", {}), position_levels=k.pop("lv", {}))
    v = dict(k="us", ad="ABD", cur="$", P=P, Q=dict(quotes={t: dict(c=c) for t, c in fiyat.items()}), M=dict(regime=dict(cash_target=[20, 40]), stocks=k.pop("st", {})),
             SL=dict(sinyaller=list(sl)), PLAN=plan, acik=list(acik), kitaplar=[dict(ad="", P=P)], bugun="2026-12-28", nakit=k.pop("nakit", 30), **k)
    r = node("Gunluk=window.Gunluk.hesapla(V)", v)
    r["Y"] = [(h["t"], [a["ne"] for a in h["yap"]]) for h in r["yap"]]
    r["K"] = [(h["t"], [a["ne"] for a in h["yakin"]]) for h in r["yakin"]]
    return r


def acik(tf, kalan, h="A"):
    return dict(s=dict(hisse=h, tf=tf, kalan=kalan, tarih="2026-12-24"), ad="Midas-USD", hedef=1, satilan=0)


def test_tamamen_cik_digerlerini_susturur():
    r = gun({"A": 100}, [p("sat", 99, "1 porsiyon sat"), p("al", 100, "Sattığını geri al (yarım)")], [acik("1H", 0), acik("4s", 1)])
    assert r["Y"] == [("A", ["Tamamen çık"])] and r["K"] == []


def test_satis_varken_alim_yok():
    assert gun({"A": 100}, [p("al", 100, "Sattığını geri al (yarım)")], [acik("4s", 1)])["Y"] == [("A", ["En fazla 1 porsiyon kalsın"])]
    assert gun({"A": 100}, [p("al", 100, "Sattığını geri al (yarım)")])["Y"] == [("A", ["Sattığını geri al (yarım)"])]


def test_plandaki_sat_emri_kayitta_yoksa_gosterilir():
    e = [p("stop", 110, "SAT — TAMAMEN ÇIK (haftalık stop)")]
    assert gun({"A": 100}, e)["Y"] == [("A", ["Sat: TAMAMEN ÇIK (haftalık stop)"])]
    assert gun({"A": 100}, e, sl=[dict(hisse="A", tf="1H", tarih="2026-12-24")])["Y"] == []       # kayıtta ve uygulanmış
    assert gun({"A": 100}, [p("uyari", 110, "Merdiven haftalık: ESKİ kırılım (yürürlük öncesi) — emirler düşmez")])["K"] == []


def test_cekirdek_stop_ve_yaklasan():
    assert gun({"A": 99}, [p("stop", 100, CEK)])["Y"] == [("A", ["Kapanış da altındaysa 1 porsiyon sat"])]
    assert gun({"A": 102}, [p("stop", 100, CEK)])["K"] == [("A", ["Çekirdek stop"])] and gun({"A": 104}, [p("stop", 100, CEK)])["K"] == []


def test_nakit_kurallari():
    s = [p("sat", 100, "1 porsiyon sat"), p("sat", 100, "Fazla porsiyonu sat")]
    assert gun({"A": 101}, s, nakit=45)["Y"] == [("A", ["Fazla porsiyonu sat"])]
    r = gun({"A": 101}, s[:1], nakit=30, nakitSonra=48)
    assert r["Y"] == [] and r["satisGizli"] == 1                                                  # stop satışlarından sonra bant aşılıyor
    r = gun({"A": 100}, [p("al", 100, "Sattığını geri al (yarım)")], kapali="Nakit az")
    assert r["Y"] == [] and r["alimGizli"] == 1


def test_plansiz_hisse_izleme_ve_bilanco():
    r = gun({"A": 40, "W": 9, "C": 5}, [], elde=("A", "B"), lv={"A": {"stop_loss": 45}}, watch=["W"], zones={"W": {"below": 10}, "C": 6},
            st={"A": {"earn_next": "2026-12-30"}, "W": {"earn_next": "2027-02-01"}})
    assert r["Y"] == [("A", ["Stop kırıldı", "Bilanço 2 gün sonra"]), ("W", ["Alım bölgesinde"]), ("C", ["Alım bölgesinde"])]
    assert r["fiyatsiz"] == ["B"] and r["plansiz"] == ["A", "B"]


def test_plan_eski():
    assert not gun({"A": 1}, [p("stop", 9, CEK)])["planEski"] and gun({"A": 1}, [dict(p("stop", 9, CEK), hafta="2026-12-10")])["planEski"]


def test_gercek_planda_taninmayan_emir_yok():
    """Haftalık plan yeni bir emir türü yazarsa ekran onu sessizce atlamasın."""
    import re
    T = json.loads((ROOT / "docs" / "teknik" / "data" / "salinim.json").read_text(encoding="utf-8"))
    bilinen = {"stop": r"^(sat — .*\((haftalık|4s|1s) stop\)|.*sat.*)", "sat": r"sat", "al": r"geri al|al", "sigorta": r"sigorta", "uyari": r"^merdiven (1 saat|4 saat|haftalık)|^b hedefi", "not": r""}
    for x in T:
        assert x["tip"] in bilinen and re.search(bilinen[x["tip"]], x["emir"].lower()), (x["tip"], x["emir"])


def test_gunduz_girilen_satis_gece_beklemez():
    I = dict(rows=[dict(acc="midas_usd", sym="A", act="open", qty=10, d="2026-12-01"), dict(acc="midas_usd", sym="A", act="buy", qty=2, px=5, d="2026-12-24")], recon=[dict(acc="midas_usd", sym="A", held=12)])
    H = dict(transactions=[dict(ticker="A", action="buy", shares=2, price=5, date="2026-12-24"), dict(ticker="A", action="sell", shares=12, price=6, date="2026-12-28")])
    k = node("window.KararView.kitaplar(V.I,'us',V.H,{})", dict(I=I, H=H))
    assert k[0]["P"]["portfolio"] == {} and len(k[0]["H"]["transactions"]) == 2 and k[1]["P"]["portfolio"] == {}
    H["transactions"].pop()
    assert node("window.KararView.kitaplar(V.I,'us',V.H,{})", dict(I=I, H=H))[0]["P"]["portfolio"] == {"A": {"shares": 12}}
    # açılış satırı yeterli: eski alımlar ikinci kez eklenmez
    J = dict(rows=[dict(acc="midas_usd", sym="A", act="open", qty=12, d="2026-12-24")], recon=[])
    assert node("window.KararView.kitaplar(V.I,'us',V.H,{})", dict(I=J, H=H))[0]["P"]["portfolio"] == {"A": {"shares": 12}}


def test_haftalik_cikis_onceki_kismi_satista_gizlenmez():
    """28.12.2026: 4s sinyalinden sonra bir kısım satılınca haftalık 'tamamen çık' yerine 4s gösteriliyordu."""
    s = lambda tf, kalan, tarih: dict(id=tf, hisse="A", tf=tf, kalan=kalan, tarih=tarih, bar=tarih + " 10:00", seviye=11, fiyat=10, donus=None)
    v = dict(SL=dict(son_bar="2026-12-24", sinyaller=[s("4s", 1, "2026-12-22"), s("1H", 0, "2026-12-24")]),
             K=[dict(acc="midas_usd", ad="M", P=dict(portfolio={"A": dict(shares=30)}), H=dict(transactions=[dict(action="sell", ticker="A", date="2026-12-23", shares=10, price=10)]))])
    r = node("window.KararView.topla(V.SL,V.K,{quotes:{A:{c:10}}}).acik.map(function(o){return [o.s.tf,o.hedef-o.satilan]})", v)
    assert r == [["1H", 30]]
