"""Tek çizgi seçimi, masraf sonrası karne ve dip limiti parasız izlemesi."""
import datetime as dt
import os
import sys

import numpy as np
import pandas as pd

K = os.path.join(os.path.dirname(__file__), '..', 'teknik')
sys.path[:0] = [K, os.path.join(K, 'kod')]
import cizgi as CZ  # noqa: E402
import dip_golge as DG  # noqa: E402
import helal as HE  # noqa: E402
import karne_net as KR  # noqa: E402

HL = {**{f'S{i:02d}': 'SPUS' for i in range(25)}, 'YENI': 'MNZL', 'X': 'HLAL'}
Z = [dict(alt=103, ust=105, guc='ÖNEMLİ'), dict(alt=110, ust=112, guc='KRİTİK'), dict(alt=98.6, ust=99.6, guc='KRİTİK'),
     dict(alt=94, ust=96, guc='ÖNEMLİ'), dict(alt=88, ust=90, guc='KRİTİK')]


def test_en_yakin_direnc_alti_ve_yeterince_uzak_destek_ortasi():
    assert CZ.sec(Z, 100, 10)[1::2] == (103, 95)            # 99,1 satışa 0,5 ATR'den yakın → sıradaki destek


def test_savunmada_yalniz_kritik_ve_stopun_altinda_alis_yok():
    assert CZ.sec(Z, 100, 10, savunma=True)[3] == 89
    assert CZ.sec(Z, 100, 10, savunma=True, stop=92)[3] is None


def test_hedef_tetigin_otesinde_tek_fiyat():
    assert CZ.tek(6.30, 6.76, 'asagi', 6.75) == 6.30 and CZ.tek(6.30, 6.76, 'asagi', 7) == 6.76 and CZ.tek(10, 11, 'yukari', 9) == 10


def _b(*x):
    o, h, l, c = map(np.array, zip(*[tuple(map(float, q)) for q in x])); return o, h, l, c


def test_alis_hedefte_satilir_ve_masraf_duser():
    b = _b((100, 101, 99, 100), (99, 99, 94, 96), (97, 104, 96, 103))
    d, net, f = KR.islem(*b, 0, 5, 1, 95, 103, None)
    assert d == 'bitti' and f == 1 and abs(net - (100 * 8 / 95 - KR.MALIYET)) < 1e-9


def test_dolum_gunundeki_hedef_sayilmaz_ve_stop_ertesi_acilista():
    b = _b((100, 101, 99, 100), (99, 104, 90, 91), (90, 120, 89, 118))
    d, net, _ = KR.islem(*b, 0, 5, 1, 95, 103, 92)          # gün içi 104 görüldü ama dolumdan önce olabilir; kapanış 91 < stop
    assert d == 'bitti' and abs(net - (100 * (90 / 95 - 1) - KR.MALIYET)) < 1e-9


def test_satis_geri_alis_yonu():
    b = _b((100, 101, 99, 100), (101, 106, 100, 104), (103, 104, 94, 95))
    d, net, _ = KR.islem(*b, 0, 5, -1, 105, 95, None)
    assert d == 'bitti' and abs(net - (100 * 10 / 105 - KR.MALIYET)) < 1e-9


def test_bekleyen_ve_dolmayan():
    b = _b(*[(100, 101, 99, 100)] * 4)
    assert KR.islem(*b, 0, 5, 1, 95, 103, None)[0] == 'bekliyor' and KR.islem(*b, 0, 3, 1, 95, 103, None)[0] == 'dolmadi'


def _bar(*x):
    return pd.DataFrame([(dt.date(2027, 1, 4 + i), *map(float, q)) for i, q in enumerate(x)], columns=list('tohlc'))


def test_dip_limiti_ilk_yukselen_kapanisin_ertesi_acilisinda_satar():
    b = _bar((100, 101, 99, 100), (97, 98, 94, 95), (95, 96, 93, 94), (94, 97, 94, 96), (97, 98, 96, 97))
    z = DG.sonuc(b, 0, 95, 5)
    assert z['durum'] == 'bitti' and z['giris'] == 95 and z['cikis_fiyat'] == 97 and abs(z['net'] - (100 * (97 / 95 - 1) - .3)) < 1e-3
    assert DG.sonuc(b[:4], 0, 95, 5)['durum'] == 'satilacak' and DG.sonuc(b[:3], 0, 95, 5)['durum'] == 'acik'
    assert DG.sonuc(b[:1], 0, 95, 5)['durum'] == 'bekliyor' and DG.sonuc(b, 0, 93.5, 5)['durum'] == 'dolmadi'


def test_dip_limiti_dolum_gunu_kapanisi_cikis_saymaz_ve_azami_gun():
    b = _bar((100, 101, 99, 100), (96, 106, 94, 105), *[(105 - i, 105 - i, 90, 104 - i) for i in range(12)])
    z = DG.sonuc(b, 0, 95, 50)
    assert z['cikis'] == b.t[1 + DG.AZAMI + 1]


def test_golge_yer_siniri_ve_acik_hisse_tekrar_alinmaz():
    D = pd.DataFrame(columns=DG.SUTUN, dtype=object); s = lambda n: dict(name=n, close=50.0, ATR=3.0)
    D = DG.ekle(D, dt.date(2027, 1, 4), [s(f'S{i:02d}') for i in range(25)], lambda x: None, HL)
    assert len(D) == 25 and D.yer.sum() == DG.YER
    D.loc[D.yer == 1, 'durum'] = 'acik'; D.loc[D.yer == 0, 'durum'] = 'dolmadi'; ac = D[D.yer == 1].hisse.iloc[0]
    D = DG.ekle(D, dt.date(2027, 1, 5), [s(ac), s('YENI')], lambda x: None, HL)
    y = D[D.sinyal == '2027-01-05']
    assert list(y.hisse) == ['YENI'] and y.yer.sum() == 0
    assert len(DG.ekle(D, dt.date(2027, 1, 5), [s('X')], lambda x: None, HL)) == len(D)


def test_sinyal_kurali():
    x = dict(close=100.0, high=110.0, low=99.0, SMA200=90.0, EMA50=95.0, ATR=5.0)
    assert DG.sinyal_mi(x) and not DG.sinyal_mi(dict(x, SMA200=101)) and not DG.sinyal_mi(dict(x, ATR=4)) and not DG.sinyal_mi(dict(x, low=90)) and not DG.sinyal_mi(dict(x, SMA200=None))


def test_yasakli_sektor_taranmaz_ve_bekleyen_emri_silinir():
    x = dict(name='ABC', typespecs=['common'], industry='Packaged Software', close=50.0, market_cap_basic=1e9, average_volume_30d_calc=1e6, description='Abc Corp. Class A')
    assert DG.listede_mi(x) and not DG.listede_mi(dict(x, industry='Regional Banks')) and not DG.listede_mi(dict(x, industry='Beverages: Alcoholic'))
    assert not DG.listede_mi(dict(x, name='FRHC')) and not DG.listede_mi(dict(x, name='PURR', industry='Financial Conglomerates'))
    assert not any(DG.listede_mi(dict(x, industry=i)) for i in ('Multi-Line Insurance', 'Investment Banks/Brokers', 'Casinos/Gaming', 'Tobacco')) and DG.listede_mi(dict(x, name='FWONK', industry='Casinos/Gaming'))
    assert not any(DG.listede_mi(dict(x, name=n)) for n in ('XYZ', 'PYPL', 'F', 'NLY', 'HHH')) and not any(DG.listede_mi(dict(x, industry=i)) for i in ('Finance/Rental/Leasing', 'Investment Managers'))
    assert DG.listede_mi(dict(x, name='URI', industry='Finance/Rental/Leasing')) and not DG.HARIC_HISSE & (DG.SERBEST | set(DG.IZLENEN))
    assert DG.kimlik(x) == dict(sirket='Abc Corp.', sektor='Yazılım')
    D = pd.DataFrame([dict(sinyal='2027-01-04', hisse=h, durum=d) for h, d in (('FRHC', 'bekliyor'), ('FRHC', 'acik'), ('ABC', 'bekliyor'), ('YOK', 'bekliyor'))], columns=DG.SUTUN, dtype=object)
    D = DG.ayikla(D, {'ABC': x}, {'ABC': 'SPUS', 'FRHC': 'SPUS'})
    assert list(D.hisse) == ['FRHC', 'ABC'] and D.durum[0] == 'acik' and D.sektor[1] == 'Yazılım' and D.helal[1] == 'SPUS'      # helal listesinde olmayan (YOK) silinir


def test_helal_listesi_fonlardan_okunur_ve_alinamayinca_son_kopya_kullanilir(tmp_path, monkeypatch):
    csv = 'Date,Account,StockTicker,CUSIP\n12/28/2026,SPUS,AAPL,1\n12/28/2026,SPUS,BRK/B,2\n12/28/2026,SPUS,Cash&Other,3\n'
    htm = 'Ticker,Name\nAAPL,Apple\n AYI ,Acuity\n'
    assert HE.semboller(csv) == {'AAPL', 'BRK.B'} and HE.semboller(htm) == {'AAPL', 'AYI'} and HE.semboller('<html>hata</html>') == set()
    monkeypatch.setattr(HE, 'FON', {'SPUS': ('a', 2), 'MNZL': ('b', 2)}); yol = str(tmp_path / 'helal.csv')
    L, u = HE.liste(yol, dt.date(2027, 1, 4), dict(a=csv, b=htm).get)
    assert L == {'AAPL': 'MNZL+SPUS', 'AYI': 'MNZL', 'BRK.B': 'SPUS'} and not u
    bozuk = dict(a=csv, b='<html>hata</html>').get
    L, u = HE.liste(yol, dt.date(2027, 1, 20), bozuk); assert 'AYI' in L and '2027-01-04' in u[0]
    L, u = HE.liste(yol, dt.date(2027, 3, 20), bozuk); assert 'AYI' not in L and 'kullanılmadı' in u[0]
    elle = 'gun,hisse\n2027-01-02,AAPL\n2027-01-02,LEN.B\n'
    L, u = HE.liste(yol, dt.date(2027, 4, 1), dict(a=csv, b=elle).get); assert L['LEN.B'] == 'MNZL' and not u
    L, u = HE.liste(yol, dt.date(2027, 5, 1), dict(a=csv, b=elle).get); assert 'LEN.B' not in L and 'yenilenmeli' in u[0]
