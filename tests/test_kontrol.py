"""Yayın kapısı (teknik/kod/kontrol.py): her bağlayıcı kural bozulunca hata vermeli, sağlam plan temiz geçmeli."""
import copy
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'teknik', 'kod'))
import kontrol as K  # noqa: E402

BANT = {'risk-on': 1, 'nötr': 1, 'risk-off': 1}
TH = [dict(id='2026-12-11-AAA', hisse='AAA', hafta='2026-12-11', stop=90.0, sonuc='—')]
KAP = {'AAA': [('2026-12-11', 100.0), ('2026-12-17', 99.0), ('2026-12-18', 101.0)]}


def plan():
    return dict(tarih='2026-12-18', pazar='abd', rejim='SPY EMA89 üstünde → nötr', rejim_kod='nötr', onceki_sonuclar={}, hisseler={'AAA': dict(
        kapanis=101.0, mod='Bant', stop=92.0, notlar='', bilanco='', merdiven={}, merdiven_ust=None, B=dict(tetik=98.0),
        emirler=[dict(tip='al', emir='Sattığını geri al (yarım)', fiyat=95.0, metin='94–95', kosul=''),
                 dict(tip='stop', emir='1 porsiyon çekirdek sat (kapanış)', fiyat=92.0, metin='92', kosul='x'),
                 dict(tip='not', emir='Kenardaki porsiyon', fiyat=None, metin='Bir alt KRİTİK destekte', kosul='Bant')],
        alarmlar=[dict(fiyat=95.0, yon='cross_down', ad='AAA 95 — Sattığını geri al (yarım)'),
                  dict(fiyat=94.0, yon='cross_down', ad='AAA 94 — B hedefi 1 (uyarı)'),
                  dict(fiyat=92.0, yon='cross_down', ad='AAA 92 — 1 porsiyon çekirdek sat (kapanış)')])})


def hatalar(p, th=TH, kap=KAP):
    return K.plan_kontrol(p, th, kap, BANT)[0]


def test_saglam_plan_temiz():
    assert K.plan_kontrol(plan(), TH, KAP, BANT) == ([], [])


def _stop(p, s):
    o = p['hisseler']['AAA']; o['stop'] = s; o['emirler'][1]['fiyat'] = s; o['alarmlar'][2]['fiyat'] = s


def test_stop_gevsemez_ve_duzelt():
    p = plan(); _stop(p, 88.0)
    assert any('gevşedi' in h for h in hatalar(p))
    assert K.stop_koru(p, TH, KAP) == [('AAA', 88.0, 90.0, '2026-12-11')]
    assert hatalar(p) == [] and p['hisseler']['AAA']['alarmlar'][2]['fiyat'] == 90.0


def test_stop_kapanisla_kirildiysa_asagi_inebilir():
    p = plan(); _stop(p, 88.0)
    assert hatalar(p, kap={'AAA': [('2026-12-17', 89.5), ('2026-12-18', 101.0)]}) == []


def test_kaybolan_stop_geri_gelir():
    p = plan(); o = p['hisseler']['AAA']; o['stop'] = None; del o['emirler'][1]; del o['alarmlar'][2]
    assert any('gevşedi' in h for h in hatalar(p))
    K.stop_koru(p, TH, KAP)
    assert hatalar(p) == [] and K._cekirdek(o)['fiyat'] == 90.0


def test_risk_off_alim_yok():
    p = plan(); p['rejim_kod'] = 'risk-off'
    assert len(hatalar(p)) == 2
    assert K.riskoff_uygula(p) == ['AAA'] and hatalar(p) == []
    assert not any('geri al' in a['ad'] for a in p['hisseler']['AAA']['alarmlar'])


@pytest.mark.parametrize('tf', ['4s', '1H'])
def test_sat_en_ustte(tf):
    p = plan(); o = p['hisseler']['AAA']; o['merdiven'] = {tf: dict(gecerli=True)}
    assert any('SAT yok' in h for h in hatalar(p))
    o['merdiven_ust'] = 'SAT'; o['emirler'].insert(0, dict(tip='stop', emir='SAT — TAMAMEN ÇIK', fiyat=99.0))
    assert any('alım/satış emri duruyor' in h for h in hatalar(p)) == (tf == '1H')


@pytest.mark.parametrize('metin', ['12 adet satıldı', 'ortalama maliyet 45,2', 'nakit 1.500 TL', 'mevcut oran %23', '30 lot'])
def test_kisisel_veri_yakalanir(metin):
    p = plan(); p['hisseler']['AAA']['notlar'] = metin
    assert any('kişisel' in h for h in hatalar(p))


def test_porsiyon_ve_nakit_hedefi_serbest():
    p = plan(); p['hisseler']['AAA']['notlar'] = '1 porsiyon satıldı; nakit hedef %50 (bant %40–70); bir kısmı 50,58’de satıldı'
    assert hatalar(p) == []


@pytest.mark.parametrize('boz,ara', [
    (lambda p: p['hisseler']['AAA']['alarmlar'].extend([dict(fiyat=1, yon='cross_down', ad='x')] * 3), 'alarm (sınır 5)'),
    (lambda p: p.update(rejim_kod='bilinmiyor'), 'rejim_kod'),
    (lambda p: p.update(rejim='SPY … ' + K.YER_TUTUCU + ' …'), 'rejim sonucu'),
    (lambda p: p.update(tarih='2026-12-28'), 'veri eski'),
])
def test_diger_kurallar(boz, ara):
    p = plan(); boz(p)
    assert any(ara in h for h in hatalar(p))


def test_onceki_tahmin_puansiz():
    th = copy.deepcopy(TH); th[0]['sonuc'] = ''
    p = plan(); assert any('puanlanmadı' in h for h in hatalar(p, th))
    p['onceki_sonuclar'] = {'2026-12-11-AAA': ['Tetik yok', '—']}; assert hatalar(p, th) == []


def test_pozisyon_uyusmazligi():
    u = K.pozisyon_uyari({}, {'AAA': 3, 'BBB': 0}, ['CCC'])
    assert len(u) == 2 and not any('3' in x for x in u)
