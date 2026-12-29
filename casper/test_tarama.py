"""python3 -m pytest -q casper/test_tarama.py  (internet gerekmez)"""
import os, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pytest.importorskip("numba")
import dip_test as dt, genis_veri as gv, tarama as ta, v3

def gunluk(tohum, n=900):
    g = np.random.default_rng(tohum); c = 50 * np.exp(np.cumsum(g.normal(0, .02, n))); o = np.r_[c[0], c[:-1]]; a = np.abs(g.normal(0, .008, (2, n)))
    return pd.DataFrame(dict(t=pd.bdate_range("2021-01-04", periods=n), o=o, h=np.maximum(o, c) * (1 + a[0]), l=np.minimum(o, c) * (1 - a[1]), c=c, v=g.uniform(1, 2, n)))

@pytest.mark.parametrize("tf", ["1D", "1W"])
def test_ozellikler_ileriye_bakmaz(tf):
    b = gunluk(1); kes = b.iloc[:700]; X = v3.seri("A", "ABD", tf, v3.topla(b, tf), b); Y = v3.seri("A", "ABD", tf, v3.topla(kes, tf), kes); n = Y.n - 1
    for a in ("mom", "mom3", "haf", "zir", "hac", "atr"): np.testing.assert_allclose(getattr(X, a)[:n], getattr(Y, a)[:n], err_msg=a); assert np.isfinite(getattr(Y, a)[:n]).any()

def test_kapanmamis_bar_atilir():
    b = pd.DataFrame(dict(t=pd.to_datetime(["2026-12-21", "2026-12-22"]), c=[1., 2.])); T = pd.Timestamp
    assert len(ta.tamam(b, "ABD", "1D", T("2026-12-22 16:10"))) == 1 and len(ta.tamam(b, "ABD", "1D", T("2026-12-22 16:21"))) == 2
    w = b.iloc[:1]; assert len(ta.tamam(w, "BIST", "1W", T("2026-12-25 18:00"))) == 0 and len(ta.tamam(w, "BIST", "1W", T("2026-12-25 18:31"))) == 1
    s = pd.DataFrame(dict(t=pd.to_datetime(["2026-12-22 09:30", "2026-12-22 13:30"]))); assert len(ta.tamam(s, "ABD", "4h", T("2026-12-22 14:00"))) == 1 and len(ta.tamam(s, "ABD", "4h", T("2026-12-22 16:20"))) == 2

def test_bist_4_saat_tradingview_saatleri():
    y = pd.DataFrame(dict(t=pd.date_range("2026-12-22 09:00", periods=10, freq="h"), o=1., h=np.arange(10.) + 2, l=.5, c=np.arange(10.), v=1.)); x = ta.dort(y)
    assert list(x.t.dt.hour) == [9, 13, 17] and list(x.c) == [3, 7, 9] and list(x.h) == [5, 9, 11]

def test_tarama_seviyeleri_ve_bayat_giris():
    L = []; P = []
    for i in range(200): b = gunluk(i); s = v3.seri(f"H{i}", "ABD", "1D", b, b); s.son = b.t.iloc[-1]; P.append(s)
    e = gunluk(999)[["t", "o", "h", "l", "c", "v"]]; R = pd.DataFrame(ta.durumlar(v3.pazar_kur(P, e))); assert len(R) >= 5 and set(R.durum) <= {"Yeni giriş", "Kırılım bekliyor"}
    for r in R.to_dict("records"):
        s = next(x for x in P if x.sym == r["hisse"]); assert (r["ilk_tepe"] - r["stop"]) / (r["ilk_tepe"] - r["dip"]) >= .382 - 1e-9 and r["dip"] < r["stop"] < r["giris"] and r["h618"] < r["h786"] < r["h100"] < r["h1618"] and r["giris"] == r["ilk_tepe"]
        assert r["h100"] == pytest.approx(r["dip"] + (r["ilk_tepe"] - r["dip"]) / .382) and r["risk_yuzde"] == pytest.approx(100 * (r["giris"] - r["stop"]) / r["giris"])
        assert (s.c[-1] <= r["ilk_tepe"]) if r["durum"] == "Kırılım bekliyor" else (s.c[-ta.TAZE["1D"]:] > r["ilk_tepe"]).any()

def test_indirme_yaz_saatini_borsa_saatine_cevirir(tmp_path, monkeypatch):
    t = [int(pd.Timestamp(x, tz="America/New_York").timestamp()) for x in ("2026-07-14 09:30", "2026-12-14 09:30")]; q = dict.fromkeys(("open", "high", "low", "close", "volume"), [1., 1.])
    class Y:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return dict(chart=dict(result=[dict(timestamp=t, meta=dict(gmtoffset=-18000, exchangeTimezoneName="America/New_York"), indicators=dict(quote=[q]))]))
    monkeypatch.setattr(gv.requests, "get", lambda *a, **k: Y()); gv.indir(("ABD", "X", str(tmp_path)), "60m")
    assert list(pd.read_csv(tmp_path / "ABD_X.csv").t) == ["2026-07-14 09:30", "2026-12-14 09:30"]

def test_yakin_donem_gostergesi_yalniz_dip_penceresi_ve_adla_ayrilir():
    a, b = (open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)).read().split("\n") for f in ("casper.pine", "casper_yakin.pine")); F = [(x, y) for x, y in zip(a, b) if x != y]
    assert len(a) == len(b) and [y.replace("Casper Yakın", "Casper").replace("Casper - Yakın Dönem", "Casper").replace("input.int(20,", "input.int(50,").replace("bottom_right", "top_right").replace("#00CED1  // turkuaz:", "#FF80D5  // açık pembe:").replace("ta.highest(high, N - 1)[1] - low >= KATR * atr and low <= lo // 50 barda bu şart hiçbir dibi elemiyor, 20 barda pek az eliyor", "low <= lo") for _, y in F] == [x for x, _ in F]

def test_basarisiz_kirilimda_ayni_dip_yeni_tepeyle_kurulur():
    """CRWV 23.12.2026: dip 51,05; 52,78 kırılır, stop altında kapanır; dip sağlam, yeni giriş 53,18, stop 51,42."""
    c = np.r_[np.full(60, 55.), 51.3, 52.5, 52.1, 52.83, 52.7, 51.63, 51.7, 52.6]; h = c + .1; l = c - .1; h[61] = 52.78; l[60] = 51.05; l[62] = 51.75; h[64] = 53.18; l[65] = 51.42; a = np.full(len(c), .8)
    G, (p, e, S, hazir) = ta.tekrar(h, l, c, a, 20, 60, 61, 63, 51.75); assert len(G) == 1 and hazir and e == -1 and h[p] == 53.18 and S == 51.42
    G, son = ta.tekrar(np.r_[h, 53.6], np.r_[l, 52.5], np.r_[c, 53.5], np.r_[a, .8], 20, 60, 61, 63, 51.75); assert G[-1] == (64, 68, 51.42) and son[1] == 68
    assert not ta.tekrar(np.r_[h, 51.5], np.r_[l, 51.0], np.r_[c, 51.2], np.r_[a, .8], 20, 60, 61, 63, 51.75)[1][3]          # dip kırıldı: kurulum biter

def test_gecmis_kapaliyken_eski_cizgiler_gizlenir():
    """Grafikte çizilen her plot "Geçmiş işaretler" ayarına bağlı; tarayıcı değerleri her durumda açık."""
    for f in ("casper.pine", "casper_yakin.pine"):
        P = [x for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), encoding="utf-8").read().split("\n") if x.startswith("plot(")]
        G = [x for x in P if not x.endswith("display = display.data_window + display.pine_screener)")]
        assert len(G) == 3 and all("display = GEC ? " in x for x in G)

def test_dipteki_2_atr_sarti_50_barda_islevsiz():
    for i in range(20):
        b = gunluk(i); h, l, c = (b[k].to_numpy() for k in "hlc"); a = dt.wilder(h, l, c, 14)
        assert str(dt.bul(h, l, c, a, 50, 2, 2.0, 0.0, .382)) == str(dt.bul(h, l, c, a, 50, 2, 2.0, 2.0, .382))

def test_ust_periyodun_son_bari():
    T = pd.Timestamp; assert ta.ust_bitti(T("2026-12-25"), "1D") and not ta.ust_bitti(T("2026-12-24"), "1D")                 # cuma, perşembe
    assert ta.ust_bitti(T("2026-12-28"), "1W") and not ta.ust_bitti(T("2026-12-21"), "1W") and not ta.ust_bitti(T("2026-12-25"), "4h")

def test_acik_eski_plan_bildirilir():
    P = []
    for i in range(200): b = gunluk(i); s = v3.seri(f"H{i}", "ABD", "1D", b, b); s.son = b.t.iloc[-1]; P.append(s)
    e = gunluk(999)[["t", "o", "h", "l", "c", "v"]]; R = pd.DataFrame(ta.durumlar(v3.pazar_kur(P, e))); x = R[R.eski_giris.notna()]; assert 0 < len(x) < len(R)
    for r in x.to_dict("records"):
        s = next(q for q in P if q.sym == r["hisse"]); a = ta.acik_plan(s, dt.bul(s.h, s.l, s.c, s.atr, 50, 2, 2.0, 0.0, ta.CEKILME))
        assert a[1] == r["eski_giris"] and a[2] == r["eski_stop"] and (a[3] or s.c[-1] >= a[2])                              # 1.00 öncesi stop altında kapanan plan açık kalmaz
