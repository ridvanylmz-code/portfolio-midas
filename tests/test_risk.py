"""docs/risk.js: alım boyu sınırları, birlikte hareket, kötü gün. Uydurma portföy; gerçek adet yok."""
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "teknik" / "kod"))
sys.path.insert(0, str(ROOT / "scripts"))
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node yok")


def node(ifade, veri):
    kod = f"global.window={{}};require({json.dumps(str(ROOT / 'docs' / 'risk.js'))});var V=JSON.parse(require('fs').readFileSync(0,'utf8')),R=window.RiskView;console.log(JSON.stringify({ifade}))"
    r = subprocess.run([NODE, "-e", kod], input=json.dumps(veri), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


def _b(nakit=40000, **v):
    eq = nakit + sum(v.values())
    return dict(rows=[dict(t=t, v=x, w=x / eq * 100) for t, x in v.items()], cash=nakit, eq=eq, cashPct=nakit / eq * 100)


M = dict(regime=dict(cash_target=[20, 40], kural=dict(kod="nötr")), stocks=dict(A=dict(group_name="X"), B=dict(group_name="X"), C=dict(group_name="Y")))


@pytest.mark.parametrize("b,t,stop,adet,neden", [
    (_b(C=60000), "A", 90, 100, "risk"),            # 100.000'in %1'i = 1.000; adet başı kayıp 10
    (_b(C=60000), "A", 98, 200, "hisse"),           # tek hisse %20
    (_b(A=15000, C=45000), "A", 98, 50, "hisse"),   # eldeki düşülür
    (_b(25000, C=75000), "A", 98, 50, "nakit"),     # nakit %20'nin altına inmez
    (_b(B=28000, C=32000), "A", 98, 20, "tema"),    # tema %30
    (_b(15000, C=85000), "A", 90, 0, "nakit"),
])
def test_alim_boyu_en_dar_sinir(b, t, stop, adet, neden):
    r = node("R.boy(V.b,V.M,V.t,100,V.s,1)", dict(b=b, M=M, t=t, s=stop))
    assert (r["adet"], r["neden"]) == (adet, neden)


def test_risk_off_ve_nakit_kapatir():
    m = dict(M, regime=dict(cash_target=[40, 70], kural=dict(kod="risk-off")))
    assert node("R.boy(V.b,V.M,'A',100,90,1).adet", dict(b=_b(90000, C=10000), M=m)) == 0
    assert "risk-off" in node("R.kapali(V.b,V.M)", dict(b=_b(90000, C=10000), M=m))
    assert "alt sınır" in node("R.kapali(V.b,V.M)", dict(b=_b(15000, C=85000), M=M)) and node("R.kapali(V.b,V.M)", dict(b=_b(C=60000), M=M)) is None


def _bars():
    rnd = random.Random(3); p = dict(A=100., B=50., C=20.); o = {k: [] for k in p}
    for i in range(150):
        x = rnd.gauss(0, .02); g = dict(A=x + rnd.gauss(0, .005), B=x + rnd.gauss(0, .005), C=rnd.gauss(0, .02))
        for k in p:
            p[k] *= 1 + g[k]
            if not (k == "B" and i == 40): o[k].append([f"2026-{i // 28 + 1:02d}-{i % 28 + 1:02d}", 0, 0, 0, p[k]])   # eksik gün hizayı bozmasın
    return dict(bars=o)


def test_birlikte_hareket_python_ile_ayni():
    pd = pytest.importorskip("pandas")
    import birlikte
    B = _bars(); C = node("R.ciftler(V,['A','B','C'])", B)
    py = {(a, b): (y, c) for a, b, y, c in birlikte.ciftler({k: pd.Series([x[4] for x in v], index=[x[0] for x in v]) for k, v in B["bars"].items()})}
    for c in C:
        assert (c["uzun"], c["kisa"]) == pytest.approx(py[(c["a"], c["b"])], abs=1e-9)
    assert node("R.gruplar(R.ciftler(V,['A','B','C']),['A','B','C'])", B) == [["A", "B"]]


def test_kotu_gun_elle_hesapla_ayni():
    B = _bars(); r = node("R.kotuGun(V,[{t:'A',w:60},{t:'C',w:20},{t:'YOK',w:5}])", B)
    a, c = ([y[4] / x[4] - 1 for x, y in zip(B["bars"][k], B["bars"][k][1:])] for k in "AC")
    g = sorted(60 * x + 20 * y for x, y in zip(a, c))[:round(149 * .05)]
    assert r["kayip"] == pytest.approx(-sum(g) / len(g)) and r["eksik"] == ["YOK"] and sum(x["pay"] for x in r["pay"]) == pytest.approx(100)


def test_zayif_sektor():
    m = dict(stocks=dict(A=dict(group="G"), B=dict(group="H"), C=dict()), groups=[dict(sym="G", close=9, sma200=10), dict(sym="H", close=None, trend=dict(checks=[["Üyelerin %60'i SMA200 üstünde (>%50)", True]]))])
    assert node("['A','B','C'].map(function(t){return R.zayif(V,t)})", m) == [True, False, None]


def test_bist_yanlis_sektorler_duzeltildi():
    import market_bist
    u = json.loads((ROOT / "market" / "universe_bist.json").read_text(encoding="utf-8"))
    g = lambda t, s: market_bist.group_of(u, dict(name=t, sector=s))
    assert (g("SMRTG", "Electronic Technology"), g("DOHOL", "Retail Trade"), g("KAYSE", "Health Technology"), g("GMSTR", "Miscellaneous")) == ("SANAYI", "HOLDING", "GIDA", None)
