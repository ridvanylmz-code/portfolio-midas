"""scripts/rejim.py + takvim.py: bağlayıcı rejim, 3 kapanış teyidi, elle taban, yarım bar; saat hafızası ve tatil; sektör kaydı."""
import json
from datetime import date, datetime, timedelta, timezone

import pytest

import rejim
import saat
import sektor_log
import takvim
from conftest import IST, at


def bars(kapanislar, son=date(2026, 12, 24)):
    g, out = son, []
    for c in reversed(kapanislar):
        while g.weekday() > 4:
            g -= timedelta(days=1)
        out.append((g.isoformat(), c + 1, c - 1, c))
        g -= timedelta(days=1)
    return out[::-1]


YUKARI = [100 + i * 0.5 for i in range(400)]


def test_ham_kural():
    h = rejim.ham_kod
    assert h("abd", 3, 2, 1, vix=15) == "risk-on" and h("abd", 3, 2, 1, vix=22) == "nötr" and h("abd", 3, 2, 1, vix=26) == "risk-off"
    assert h("abd", 1, 2, 3, vix=15) == "risk-off" and h("abd", 2, 3, 1, vix=15) == "nötr"
    assert h("bist", 1, 2, 3, adx=45, pdi=10, mdi=20) == "risk-off" and h("bist", 1, 2, 3, adx=30, pdi=10, mdi=20) == "nötr"


def test_uc_kapanis_teyidi():
    b = bars(YUKARI)
    v = {x[0]: 15 for x in b}
    assert rejim.hesapla("abd", b, v)["kod"] == "risk-on"
    for n, beklenen in ((1, "risk-on"), (2, "risk-on"), (3, "risk-off")):
        w = dict(v, **{x[0]: 30 for x in b[-n:]})
        r = rejim.hesapla("abd", b, w)
        assert (r["kod"], r["ham"], r["ham_gun"]) == (beklenen, "risk-off", n)
    r = rejim.hesapla("abd", b, w)
    assert (r["hedef"], r["alt"], r["ust"]) == (50, 40, 70)


def test_yetersiz_veri_ve_vix_yok():
    assert rejim.hesapla("abd", bars(YUKARI[:200])) is None
    assert "VIX" in rejim.hesapla("abd", bars(YUKARI))["uyari"]


def test_elle_taban_yalniz_daha_temkinliyse(tmp_path, monkeypatch):
    f = tmp_path / "e.json"
    f.write_text(json.dumps({"bist": {"kod": "nötr", "tarih": "2026-12-25", "neden": "x"}}), encoding="utf-8")
    monkeypatch.setattr(rejim, "ELLE", str(f))
    assert rejim.elle("bist", {"kod": "risk-on"})["kod"] == "nötr"
    assert rejim.elle("bist", {"kod": "risk-off"}) == {"kod": "risk-off"}
    assert rejim.elle("abd", {"kod": "risk-on"}) == {"kod": "risk-on"}


def _yaz(kls, b):
    def t(g):
        return int(datetime.fromisoformat(g + "T14:30:00+00:00").timestamp())
    (kls / "ohlcv_AMEX_SPY_1D.json").write_text(json.dumps({"bars": [{"t": t(g), "h": h, "l": lo, "c": c} for g, h, lo, c in b]}))


def test_yarim_bar_girmez_eksik_kapanis_tamamlanir(tmp_path):
    b = bars(YUKARI)                                        # son bar 24 Aralık
    _yaz(tmp_path, b)
    seans = at(2026, 12, 24, 12, 0)
    assert rejim.dosyadan(tmp_path, "abd", now=seans)["tarih"] == "2026-12-23"
    pzt_seans, pzt_aksam = at(2026, 12, 28, 12, 0), at(2026, 12, 28, 17, 0)
    canli = (301, 299, 300)
    assert rejim.dosyadan(tmp_path, "abd", canli, now=pzt_seans)["tarih"] == "2026-12-24"   # 25 Aralık tatil
    assert rejim.dosyadan(tmp_path, "abd", canli, now=pzt_aksam)["tarih"] == "2026-12-28"
    assert "eski" in rejim.dosyadan(tmp_path, "abd", now=pzt_aksam)["uyari"]
    assert rejim.dosyadan(tmp_path / "yok", "abd") is None


def test_uygula_nakit_tek_tablodan():
    bot = {"score": 6, "max": 7, "label": "Risk-on (yükseliş)", "cash_target": [10, 15], "borderline": False}
    k = rejim.hesapla("abd", bars(YUKARI), {bars(YUKARI)[-1][0]: 15})
    r = rejim.uygula(bot, k)
    assert r["cash_target"] == [0, 20] and r["cash_hedef"] == 10 and r["bot_label"] == "Risk-on (yükseliş)"
    assert "önceki rejim" in rejim.uygula(bot, None, k)["kural"]["uyari"]
    assert rejim.uygula({**bot, "label": "Risk-off (savunma)"}, None)["cash_target"] == [40, 70]


# ---------------------------------------------------------------- takvim + saat
def test_hafta_sonu_ve_tatil():
    assert takvim.hafta_sonu_mu(date(2026, 12, 24), "abd") and not takvim.hafta_sonu_mu(date(2026, 12, 24), "bist")
    assert takvim.son_tamamlanan("abd", at(2026, 12, 26, 9, 0)) == date(2026, 12, 24)


def test_saat_tatilde_yalniz_o_piyasayi_durdurur():
    st = {"start": at(2026, 12, 25, 1, 0), "last": {}}
    k = {e["key"] for e in saat.due(saat.ENTRIES, st, at(2026, 12, 25, 10, 0, IST))}
    assert "monitor-bist.yml" in k
    k = {e["key"] for e in saat.due(saat.ENTRIES, st, at(2026, 12, 25, 12, 0))}
    assert not k & {"monitor.yml", "market.yml", "intraday.yml", "dilution.yml@06:30"}


def test_saat_hafizasi_yeniden_baslatmada_tekrar_etmez():
    rows = {"dilution.yml": [{"createdAt": "2026-12-22T11:30:05Z", "status": "completed", "conclusion": "success", "displayTitle": "x"}],
            "technicals.yml": [{"createdAt": "2026-12-22T22:30:05Z", "status": "completed", "conclusion": "failure", "displayTitle": "x"}],
            "defter.yml": [{"createdAt": "2026-12-22T23:30:05Z", "status": "completed", "conclusion": "success", "displayTitle": "Defter · oto"}]}

    class R:
        returncode = 0

    def gh(a, **k):
        r = R()
        r.stdout = json.dumps(rows.get(a[4], []))
        return r
    now = datetime(2026, 12, 22, 23, 35, tzinfo=timezone.utc)        # 18:35 ET
    last = saat.gecmis(saat.ENTRIES, "main", now, run_fn=gh)
    k = {e["key"] for e in saat.due(saat.ENTRIES, {"start": now, "last": last}, now)}
    assert "dilution.yml@06:30" not in k and "defter.yml:oto@18:30" not in k
    assert "technicals.yml@17:30" in k                               # başarısız iş yeniden denenir
    assert "defter.yml:ibkr@09:15" not in last


# ---------------------------------------------------------------- sektör kaydı
@pytest.mark.parametrize("an,beklenen", [("2026-12-24T22:00:00+00:00", "2026-12-24"), ("2026-12-26T01:22:00+00:00", "2026-12-24"),
                                         ("2026-12-23T22:00:00+00:00", None), ("2026-12-28T13:00:00+00:00", "2026-12-24"),
                                         ("2026-12-28T17:00:00+00:00", None)])
def test_sektor_kaydi_haftanin_son_kapanisi(an, beklenen):
    assert sektor_log.hafta("abd", {"updated": an}, None) == beklenen


def test_sektor_kaydi_bir_kez(tmp_path, monkeypatch):
    y = tmp_path / "log.json"
    monkeypatch.setitem(sektor_log.YOL, "abd", str(y))
    monkeypatch.setitem(sektor_log.sektor_sira.YOL, "abd", tmp_path / "sira.json")
    m = tmp_path / "m.json"
    m.write_text(json.dumps({"updated": "2026-12-26T01:22:00+00:00", "benchmarks": {"SPY": {"close": 740}}, "regime": {"score": 4, "max": 7},
                             "groups": [{"sym": "CIBR", "rank": 1, "rs": {"score": 22}, "trend": {"points": 7}, "verdict": "Ol", "close": 119}],
                             "picks": {"CIBR": [{"t": "S", "close": 34, "rs": 50}]}}), encoding="utf-8")
    a = ["--pazar", "abd", "--market", str(m)]
    assert sektor_log.main(a + ["--kontrol"]) == 0 and sektor_log.main(a) == 0 and sektor_log.main(a) == 1
    d = json.loads(y.read_text(encoding="utf-8"))
    assert len(d["haftalar"]) == 1 and d["haftalar"][0]["adaylar"] == {"CIBR": [["S", 34, 50]]}


# ---------------------------------------------------------------- etiket, aday eleği, büyüme, liste
def test_dip_ariyor_ve_durgun_aday(load):
    mk = load().market
    rs = {"m3": -20, "m1": 5}
    assert mk.quadrant(rs, {"points": 1}) == "Dip arıyor" and mk.quadrant(rs, {"points": 3}) == "Toparlanan"
    assert mk.verdict("Dip arıyor", {"points": 1}) == "İzle"
    assert mk.durgun({"atr_pct": 0.56}, "BRZE") and not mk.durgun({"atr_pct": 3.1}, "X") and not mk.durgun({"atr_pct": None}, "X")


def test_buyume_12_ay():
    import fundamentals as F
    rows = [(554.6 - 0, "2025-01-01", "2025-12-31"), (436.2, "2024-01-01", "2024-12-31"), (422.2, "2025-01-01", "2025-09-30"),
            (303.8, "2024-01-01", "2024-09-30"), (700.0, "2026-01-01", "2026-09-30")]
    f = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [{"val": v, "start": s, "end": e, "form": "10-K", "filed": e} for v, s, e in rows]}}}}}
    g, d = F.growth_ttm(f, F.REV)
    simdi, once = 554.6 + 700 - 422.2, 436.2 + 422.2 - 303.8
    assert d == "son 12 ay" and g == pytest.approx((simdi / once - 1) * 100, abs=0.05)


def test_analiz_listesi():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "teknik" / "kod"))
    import liste as LS
    def s(rs, g, t=7):
        return {"rs": {"score": rs}, "trend": {"points": t}, "group": g, "exch": "NYSE"}
    m = {"stocks": {"S": s(50, "CIBR"), "TENB": s(44, "CIBR"), "GKOS": s(46, "XLV"), "KNSA": s(27, "XLV"), "ZAY": s(90, "SMH", 2), "TSLA": s(2, "XLY")},
         "groups": [{"sym": "CIBR", "exch": "NASDAQ"}]}
    L = LS.kur(["RKLB", "TSLA"], ["RKLB", "TSLA", "S", "TENB", "GKOS", "KNSA", "ZAY"], m)
    assert {h: v["rol"] for h, v in L.items()} == {"RKLB": "elde", "TSLA": "elde", "S": "aday", "GKOS": "aday"}
    assert L["S"]["sek"] == ["NASDAQ:CIBR"] and L["TSLA"]["borsa"] == "NYSE" and L["RKLB"]["sek"] == ["NASDAQ:UFO"]
    L2 = LS.kur(["RKLB"], ["S", "TENB", "GKOS"], m, {"TENB": {"rol": "aday"}})      # mevcut aday güçlü kaldıkça değişmez
    assert [h for h, v in L2.items() if v["rol"] == "aday"] == ["TENB", "GKOS"]
