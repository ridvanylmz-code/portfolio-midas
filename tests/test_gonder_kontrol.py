"""Otomatik denetim (teknik/kod/gonder_kontrol.py): kural bozan gönderim durmalı, normal olan geçmeli."""
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'teknik', 'kod'))
import gonder_kontrol as G  # noqa: E402


@pytest.mark.parametrize('dosyalar,hata', [
    (['teknik/is/plan_abd_20261222.json'], True),
    (['.env'], True),
    (['teknik/veri/bolgeler.csv', 'state.json'], True),
    (['docs/teknik/data/salinim.json', 'docs/bist/data/quotes.json'], True),
    (['teknik/veri/bolgeler.csv', 'docs/teknik/data/salinim.json', 'CLAUDE.md'], False),
    (['state.json', 'docs/data/quotes.json'], False),
])
def test_dosya_kurallari(dosyalar, hata):
    assert bool(G.dosya_hatalari('abc', dosyalar)) == hata


@pytest.fixture
def repo(tmp_path):
    r = str(tmp_path)
    def g(*a): return subprocess.run(['git', '-C', r, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True, text=True).stdout.strip()
    def commit(ad):
        yol = tmp_path / ad; yol.parent.mkdir(parents=True, exist_ok=True); yol.write_text(ad)
        g('add', '-f', '-A'); g('commit', '-qm', ad); return g('rev-parse', 'HEAD')
    g('init', '-q'); return r, g, commit


def test_gizli_dosya_sonradan_silinse_de_yakalanir(repo):
    r, g, commit = repo
    a = commit('a.txt'); commit('teknik/is/x.json'); g('rm', '-q', 'teknik/is/x.json'); g('commit', '-qm', 'sil')
    h = G.commit_hatalari(['HEAD', '^' + a], repo=r)
    assert len(h) == 1 and 'teknik/is/x.json' in h[0]


def test_main_gecmisi_ezilemez(repo):
    r, g, commit = repo
    a = commit('a.txt'); b = commit('b.txt'); g('checkout', '-q', '--detach', a); c = commit('c.txt')
    M = 'refs/heads/main'
    assert G.main_hatalari(M, b, a, repo=r) == []
    assert G.main_hatalari(M, c, b, repo=r) and G.main_hatalari(M, '0' * 40, b, repo=r)
    assert G.main_hatalari('refs/heads/claude/x', c, b, repo=r) == []


def test_yalniz_yeni_tahminler_kontrol_edilir():
    a = dict(id='1', hafta='2026-12-18', hisse='AAA'); b = dict(id='2', hafta='2026-12-22', hisse='BBB')
    assert G.yeni_planlar([a], [dict(a, sonuc='puanlandı'), b]) == [('2026-12-22', 'BBB')]


@pytest.mark.parametrize('ids,sor', [([1, 2], False), ([1, 9], True), ([], True), (None, True)])
def test_alarm_silme(ids, sor):
    assert bool(G.alarm_karari(ids, {1, 2})) == sor
