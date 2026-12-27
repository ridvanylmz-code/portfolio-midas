"""Menü tek yerden (docs/menu.js): iki mini uygulama sayfasındaki sekmeler ve bölümler tanımla aynı mı, eski bağlantılar çalışıyor mu?"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

D = Path(__file__).resolve().parent.parent / "docs"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node yok")


def node(ifade):
    r = subprocess.run([NODE, "-e", f"global.window={{}};require({json.dumps(str(D / 'menu.js'))});console.log(JSON.stringify({ifade}))"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-500:]
    return json.loads(r.stdout)


@pytest.mark.parametrize("sayfa", ["tg.html", "bist/tg.html"])
def test_sayfa_menu_ile_ayni(sayfa):
    s, T = (D / sayfa).read_text(encoding="utf-8"), node("window.Menu.TABS")
    assert re.findall(r'<button data-t="(\w+)"', s) == [t["k"] for t in T] == re.findall(r'<section class="tab(?: on)?" id="t-(\w+)"', s)
    assert re.findall(r'data-nav="(\w+)"', s) == [t["k"] for t in T]
    pane = re.findall(r'data-p="([\w/]+)"', s)
    for t in T:
        if t["k"] not in ("analiz", "piyasa"):       # bu ikisinin içi app.js / sector.js ile çizilir
            assert [p for p in pane if p.startswith(t["k"] + "/")] == [f'{t["k"]}/{a[0]}' for a in t["alt"]]
    assert len(re.findall(r'id="(\w+)"', s)) == len(set(re.findall(r'id="(\w+)"', s)))
    for i in ("kararBox", "gecmisBox", "riskStrip", "riskBody", "taramaBody", "takvimBody", "pozBody", "islemBody", "perfBox", "finviz", "defterBtn"):
        assert f'id="{i}"' in s, i


def test_baglantilar():
    assert node("['#firsat/tarama','#sektor','#poz','#takip','#kayit','#kayit/yok','#tgWebAppData=1',''].map(window.Menu.coz)") == [
        ["firsat", "tarama"], ["piyasa", "sektor"], ["portfoy", "hesap"], ["firsat", "takip"], ["kayit", None], ["kayit", None], None, None]
