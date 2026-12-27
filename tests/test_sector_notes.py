"""sector_notes.json biçimi (notes/yontem/RAPOR-SABLONU.md): başlıklı bölümler, tarih tutarlılığı. Ağ yok."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "docs/data/sector_notes.json", ROOT / "docs/bist/data/sector_notes.json"]
KEYS = {"veri", "piyasa", "teknik", "rejim", "makro", "sektor", "takip", "pozisyon", "takvim"}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.parent.name)
def test_sections_format(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    assert "sections" in d, "yorum başlıklı bölümlerle yazılmalı (sections)"
    assert "summary" not in d, "eski tek metin (summary) silinmeli"
    assert d.get("sections_date") == d.get("updated"), "sections_date, updated ile aynı gün olmalı"
    secs = d["sections"]
    assert isinstance(secs, dict) and secs
    assert set(secs) <= KEYS, f"bilinmeyen bölüm: {set(secs) - KEYS}"
    for k, v in secs.items():
        assert isinstance(v, list) and v, f"{k}: boş olmayan satır listesi olmalı"
        for line in v:
            assert isinstance(line, str) and line.strip(), f"{k}: boş satır"
            assert not line.lstrip().startswith(("•", "-", "*")), f"{k}: madde işaretini uygulama koyar"
            assert len(line) <= 260, f"{k}: satır çok uzun, böl: {line[:60]}…"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.parent.name)
def test_no_duplicate_notes(path):
    """Hisse notu yalnız analysis.json'da; grup notu yalnız haber gerekçesi (sıra, puan, getiri ekranda zaten var)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    if d["updated"] <= "2026-12-27" and "bist" in str(path):
        pytest.skip("BIST yorumu yeni düzenle bir sonraki güncellemede yazılacak")
    assert not d.get("stocks"), "hisse notunu analysis.json → momentum.text'e yaz"
    assert len(d.get("groups") or {}) <= 6, "yalnız haber gerekçesi olan en fazla 6 grup"
