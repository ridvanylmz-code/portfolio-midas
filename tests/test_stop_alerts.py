"""B5 stop kuralı, takip eden stop (yalnız piyasa kapalıyken), B12 hareket alarmı, B32 sınırda, B39."""
import json
import sys
from datetime import date, datetime, timezone

from conftest import SCRIPTS, base_portfolio, write_json


# ------------------------------------------------------------------ B5: ATR stop kuralı
def test_atr_stop_is_close_minus_two_atr_without_clamp_or_high_leg(load):
    m = load()
    mk = m.market
    # eski kural: 3A tepe 150 ise stop = min(150-6, 100-2)=98 ile max(96, 98) = 98 olurdu; yenisi 96
    assert mk.atr_stop({"close": 100, "atr": 2, "high3m": 150}) == 96.0
    assert mk.atr_stop({"close": 56.60, "atr": 6.49, "high3m": 90}) == 43.62
    assert mk.atr_stop({"close": 100, "atr": None}) is None
    assert mk.atr_stop({"close": None, "atr": 2}) is None


def test_bist_generator_uses_same_stop_rule_and_method_text(load):
    m = load("bist")
    assert m.market_bist.mk.atr_stop is m.market.atr_stop
    src = (SCRIPTS / "market_bist.py").read_text(encoding="utf-8")
    assert "kapanış − 2×ATR" in src and "3×ATR" not in src
    src_us = (SCRIPTS / "market.py").read_text(encoding="utf-8")
    assert "kapanış − 2×ATR" in src_us and "3A tepeden 3×ATR" not in src_us


# ------------------------------------------------------------------ takip eden stop
def _market(stop, updated="2026-11-12", **row):
    return {"updated": updated + "T20:00:00+00:00", "stocks": {"AAA": {"stop_atr": stop, **row}}}


TODAY = date(2026, 11, 12)


def test_trail_only_when_market_closed(load):
    c = load().common
    q = {"AAA": {"c": 100.0}}
    for mo in (None, True):
        pf = base_portfolio()
        assert c.trail_stops(pf, q, _market(90), TODAY, market_open=mo) == []
        assert pf["position_levels"] == {}
    assert c.trail_stops(base_portfolio(), q, _market(90), TODAY) == []  # varsayılan: bilinmiyor -> taşıma yok
    pf = base_portfolio()
    out = c.trail_stops(pf, q, _market(90), TODAY, market_open=False)
    assert len(out) == 1 and pf["position_levels"]["AAA"]["stop_loss"] == 90.0


def test_trail_only_upward(load):
    c = load().common
    q = {"AAA": {"c": 100.0}}
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 95.0}})
    assert c.trail_stops(pf, q, _market(90), TODAY, market_open=False) == []   # aşağı inmez
    assert pf["position_levels"]["AAA"]["stop_loss"] == 95.0
    assert c.trail_stops(pf, q, _market(95.2), TODAY, market_open=False) == []  # %0,5'ten az adım
    out = c.trail_stops(pf, q, _market(97), TODAY, market_open=False)
    assert out and pf["position_levels"]["AAA"]["stop_loss"] == 97.0


def test_trail_guards(load):
    c = load().common
    q = {"AAA": {"c": 100.0}}
    run = lambda pf, mk, quotes=q: c.trail_stops(pf, quotes, mk, TODAY, market_open=False)  # noqa: E731
    assert run(base_portfolio(position_levels={"AAA": {"trail": False}}), _market(90)) == []
    assert run(base_portfolio(), _market(90, stale=True)) == []
    assert run(base_portfolio(), _market(90, updated="2026-11-01")) == []        # veri 5 günden eski
    assert run(base_portfolio(), _market(99.9)) == []                              # fiyatın %0,5 altında değil
    assert run(base_portfolio(), _market(90), quotes={}) == []                     # güncel fiyat yok
    assert run(base_portfolio(position_levels={"AAA": {"target": 85.0}}), _market(90)) == []  # hedefin altında kalmalı
    assert run(base_portfolio(), None) == []


# ------------------------------------------------------------------ B12 hareket alarmı
def test_move_alert_only_when_market_open(load):
    c = load().common
    q = {"AAA": {"c": 100.0, "dp": 7.0}}
    keys = lambda mo: {a["key"] for a in c.check_alerts(base_portfolio(), q, mo)}  # noqa: E731
    assert "AAA:move_up" in keys(True)
    assert "AAA:move_up" not in keys(False)
    assert "AAA:move_up" not in keys(None)


def test_stop_target_zone_alerts_unaffected_by_market_state(load):
    c = load().common
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 105.0, "target": 99.0}},
                        buy_zones={"BBB": {"below": 20.0}})
    q = {"AAA": {"c": 100.0, "dp": 9.0}, "BBB": {"c": 19.0}}
    got = {a["key"] for a in c.check_alerts(pf, q, False)}
    assert {"AAA:stop:105.0000", "AAA:target", "BBB:zone_below:20.0"} <= got
    assert not any("move" in k for k in got)


# ------------------------------------------------------------------ B32 sınırda
def test_borderline_flag(load):
    mk = load().market
    assert mk.borderline(3, 7) is True      # 3/7=0,43 < 0,45; bir puan artsa nötr
    assert mk.borderline(4, 7) is True
    assert mk.borderline(5, 7) is True      # 6/7 = 0,857 risk-on
    assert mk.borderline(7, 7) is False
    assert mk.borderline(0, 7) is False
    reg = mk.regime({"SPY": {"close": 100, "SMA50": 90, "SMA200": 80, "Perf.1M": 1},
                     "QQQ": {"close": 100, "SMA50": 90}, "IWM": {"close": 80, "SMA50": 90},
                     "RSP": {"Perf.1M": 1}}, [], {})
    assert reg["borderline"] == mk.borderline(reg["score"], reg["max"])


def test_market_lines_marks_borderline(load, tmp_path, monkeypatch):
    mon = load().monitor
    f = write_json(tmp_path, "m.json", {"regime": {"label": "Nötr / seçici", "score": 3, "max": 7,
                                                   "cash_target": [20, 25], "borderline": True}, "groups": []})
    monkeypatch.setenv("MARKET_JSON", str(f))
    assert "Nötr / seçici (sınırda) (3/7)" in mon.market_lines({"cash_pct": 22.0})[0]
    write_json(tmp_path, "m.json", {"regime": {"label": "Nötr / seçici", "score": 3, "max": 7,
                                               "cash_target": [20, 25], "borderline": False}, "groups": []})
    assert "sınırda" not in mon.market_lines({"cash_pct": 22.0})[0]


# ------------------------------------------------------------------ B39
def test_overlay_recomputes_supertrend_distance(load, monkeypatch):
    mods = load()
    fake = type(sys)("extended")
    fake.session_name = lambda now: "pre"
    fake.fetch = lambda tickers: ({"AAA": {"pre": 98.0, "pre_pct": -1.0}}, None)
    monkeypatch.setitem(sys.modules, "extended", fake)
    trend = mods.trend
    out = {"AAA": {"price": 100.0, "state": "bullish", "st15": {"dir": "up", "line": 95.0, "dist_pct": 5.0}}}
    assert trend.overlay_extended(out) == "pre"
    assert out["AAA"]["price"] == 98.0
    assert out["AAA"]["st15"]["dist_pct"] == round((98.0 - 95.0) / 98.0 * 100, 2)


# ------------------------------------------------------------------ kırılmış stopu yenileme + tekrar uyarısı (28.12.2026)
def test_reset_only_broken_by_close(load):
    c = load().common
    row = {"close": 100.0, "stop_atr": 92.0}
    mk = {"updated": "2026-11-12T20:00:00+00:00", "stocks": {"AAA": row}}
    run = lambda pf, q, mo: c.reset_broken_stops(pf, {"AAA": q}, mk, TODAY, market_open=mo)  # noqa: E731
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 120.0}})
    done, _ = run(pf, {"c": 100.0, "pc": 101.0}, False)
    assert done[0]["new"] == 92.0 and pf["position_levels"]["AAA"]["stop_loss"] == 92.0
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 95.0}})
    assert run(pf, {"c": 100.0, "pc": 101.0}, False) == ([], [])          # kırılmamış stop gevşemez
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 100.5}})
    assert run(pf, {"c": 100.0, "pc": 101.0}, True) == ([], [])           # yalnız gün içi kırılma: kapanış üstte
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 120.0}})
    assert run(pf, {"c": 100.0, "pc": 101.0}, True)[0][0]["new"] == 93.0  # seansta önceki kapanış esas
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 120.0, "trail": False}})
    assert run(pf, {"c": 100.0}, False)[0] == [] and pf["position_levels"]["AAA"]["stop_loss"] == 120.0


def test_stop_reset_action_and_undo(load, tmp_path, monkeypatch):
    up = load().update_position
    now = datetime(2026, 11, 12, 22, tzinfo=timezone.utc)
    f = write_json(tmp_path, "m.json", {"updated": "2026-11-12T20:00:00+00:00", "stocks": {"AAA": {"close": 100.0, "stop_atr": 92.0}}})
    write_json(tmp_path, "docs/data/quotes.json", {"market_open": False, "quotes": {"AAA": {"c": 100.0}}})
    monkeypatch.setenv("MARKET_JSON", str(f))
    pf, hist = base_portfolio(position_levels={"AAA": {"stop_loss": 120.0}}), {"transactions": [], "snapshots": []}
    assert "120.00 → $92.00" in up.apply(pf, hist, "stop_reset", now=now)
    up.apply(pf, hist, "undo", now=now)
    assert pf["position_levels"]["AAA"]["stop_loss"] == 120.0


def test_stop_alert_once_per_level_until_recovered(load):
    m = load()
    pf = base_portfolio(position_levels={"AAA": {"stop_loss": 105.0}})
    al = m.common.check_alerts(pf, {"AAA": {"c": 100.0}}, False)
    k = al[0]["key"]
    assert m.monitor.stop_tekrar([], al, {"AAA": 1}) == ([], [])          # ilk kez: bildirilir
    assert m.monitor.stop_tekrar([k], al, {"AAA": 1}) == ([k], ["AAA"])   # tekrar: yalnız rapor satırı
    assert m.monitor.stop_tekrar([k], [], {"AAA": 1}) == ([], [])         # üstüne döndü: yeniden kurulur
    assert m.monitor.stop_tekrar([k], [], {}) == ([k], [])                # fiyat yok: kayıt korunur


def test_weekly_stop_summary_once_per_week(load, tmp_path, outbox):
    from test_monitor import q, setup_root
    from conftest import at
    mon = load().monitor
    setup_root(tmp_path, pf=base_portfolio(position_levels={"AAA": {"stop_loss": 105.0}}))
    write_json(tmp_path, "docs/teknik/data/meta.json", {"hisseler": {"AAA": {"pazar": "us", "plan": "2026-11-06"},
                                                                     "ZZZ": {"pazar": "us", "plan": "2026-11-06"}}})
    write_json(tmp_path, "docs/teknik/data/salinim.json", [
        {"hisse": h, "tip": "stop", "emir": "SAT — TAMAMEN ÇIK (haftalık stop)", "fiyat": 110, "fiyat_metin": "110"} for h in ("AAA", "ZZZ")])

    def run(day, c=100.0, report=True):
        now = at(2026, 11, day, 16, 30)
        quotes = {t: q(c, now.timestamp()) for t in ("AAA", "BBB")}
        mon.run(report=report, force=True, key="k", fetch=lambda t, k: quotes.get(t), status_fn=lambda k: {"isOpen": False}, now=now)
        return [m for m in outbox() if "Haftalık stop özeti" in m]
    assert run(9, report=False) == []                     # sessiz yenilemede gitmez
    m = run(9)
    assert len(m) == 1 and "AAA: $100.00 · stop $105.00 (%-4.8)" in m[0] and "TAMAMEN ÇIK" in m[0] and "ZZZ" not in m[0]
    assert len(run(9)) == 1 and len(run(11)) == 1         # aynı hafta tekrar yok
    assert len(run(16)) == 2                              # yeni hafta: yeniden hatırlatır
    write_json(tmp_path, "docs/teknik/data/salinim.json", [])
    assert len(run(23, c=200.0)) == 2                     # kırık ve bekleyen satış yok: mesaj yok
