"""Birlikte hareket satırı: ilişkili çift bulunur, ilişkisiz veride uydurulmaz, kısa geçmiş atlanır."""
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
np = pytest.importorskip("numpy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "teknik" / "kod"))
import birlikte as B  # noqa: E402


def seri(r):
    return pd.Series(100 * np.cumprod(1 + r), index=pd.bdate_range("2025-01-01", periods=len(r)))


def test_birlikte():
    g = np.random.default_rng(1)
    a, c = g.normal(0, .02, 300), g.normal(0, .02, 300)
    K = {"A": seri(a), "C": seri(c), "B": seri(a + g.normal(0, .01, 300)), "KISA": seri(a[:20])}
    C = B.ciftler(K)
    assert C[0][:2] == ("A", "B") and C[0][2] > .8 and not any("KISA" in x[:2] for x in C)
    assert "A–B" in B.metin(C) and "A–C" not in B.metin(C)
    assert "güçlü çift yok" in B.metin([x for x in C if "C" in x[:2]])
    assert B.metin([]) == ""
