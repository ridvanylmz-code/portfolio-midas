"""İki Pine göstergesi: tek çizgili ve geniş bölgeli (Rıdvan 28.12.2026)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "teknik"), str(ROOT / "teknik" / "kod")]
import haftalik  # noqa: E402
import pine  # noqa: E402

V = ROOT / "teknik" / "veri"


def satirlar(bolgeli):
    k = pine.kod(V / "bolgeler.csv", V / "cizgiler.csv", bolgeli)
    return k, [x.split("|") for x in k.split('VERI = "')[1].split('"')[0].split(";")]


def test_iki_gosterge_ayri_ad_ve_icerik():
    tek, a = satirlar(False)
    gen, b = satirlar(True)
    assert 'indicator("Claude Kesişim Bölgeleri"' in tek and 'indicator("Claude Geniş Bölgeler"' in gen
    uzun = {x[0] for x in a if x[3] in ("AT", "BT", "US", "ZO", "ZU")}
    kisa = lambda L: {x[3] for x in L if x[0] not in uzun}  # noqa: E731
    assert not kisa(a) & {"K", "O", "I"} and not kisa(b) & {"SAT", "AL"} and {"K", "O", "STP"} <= kisa(b)
    assert {x[0] for x in a} == {x[0] for x in b}                                   # listeden düşen hisse ikisinde de yok


def test_kimlikler_ayri():
    assert len({x[2] for x in haftalik.PINE}) == len({x[1] for x in haftalik.PINE}) == 2 and all(x[2].startswith("USER;") for x in haftalik.PINE)
