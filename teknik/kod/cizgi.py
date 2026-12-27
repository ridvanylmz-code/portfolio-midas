"""Tek çizgi (27.12.2026, kullanıcı kararı): bölge yerine hisse başına bir satış ve bir geri alış fiyatı.

  Satış  = fiyatın üstündeki en yakın direncin alt kenarı (v2.4'teki ilk satış fiyatıyla aynı).
  Alış   = satışın en az 0,5 ATR altındaki en yakın uygun desteğin ortası; çekirdek stopun üstünde kalmalı, yoksa alış yok.
           Uygun: KRİTİK ya da ÖNEMLİ; Savunma modunda yalnız KRİTİK (v2.4'teki uygunluk kuralı).
  KRİTİK/ÖNEMLİ derecesi porsiyonu büyütmez.
0,5 ATR ara (masrafın kat kat üstü) ve bölge ortası kazanç kanıtı değil, netlik tercihidir (teknik/arastirma/swing_2026-12/F_denetci/RAPOR.md).
1 ATR denendi: geçmiş 153 planın yalnız 27'sinde alış çizgisi kalıyordu; 0,5 ile 39.
"""
ARA = 0.5                     # satış ile alış arasında en az bu kadar ATR


def rol(alt, ust, c): return 'direnç' if alt > c else 'destek' if ust < c else 'pivot'


def sec(Z, c, atr, savunma=False, stop=None):
    """Z: [dict(alt, ust, guc)] (guc: düşürme uygulanmış derece) → (satış bölgesi, satış fiyatı, alış bölgesi, alış fiyatı); yoksa None."""
    D = sorted((z for z in Z if rol(z['alt'], z['ust'], c) == 'direnç'), key=lambda z: z['alt'])
    sz, sat = (D[0], D[0]['alt']) if D else (None, None)
    tavan = (sat if sat is not None else c + ARA * atr) - ARA * atr
    for z in sorted(Z, key=lambda z: -z['ust']):
        r, m = rol(z['alt'], z['ust'], c), (z['alt'] + z['ust']) / 2
        uygun = (r == 'destek' and z['guc'] in (('KRİTİK',) if savunma else ('KRİTİK', 'ÖNEMLİ'))) or (r == 'pivot' and savunma and z['guc'] == 'KRİTİK')
        if uygun and m < c and m <= tavan + 1e-9 and (not stop or m > stop): return sz, sat, z, m
    return sz, sat, None, None


def tek(alt, ust, yon, tetik=None):
    """Hedef bölgeyi tek fiyata indirir: fiyatın önce değeceği kenar (aşağı hedef → üst, yukarı hedef → alt); o kenar tetiğin ötesinde değilse uzak kenar."""
    ilk, son = (ust, alt) if yon == 'asagi' else (alt, ust)
    if tetik is None: return ilk
    return ilk if (ilk < tetik if yon == 'asagi' else ilk > tetik) else son


def plan_cizgileri(o):
    """Plandaki (elle düzeltme, risk-off ya da stop satışından sonra) duran satış ve geri alış fiyatı; emir yoksa None."""
    f = lambda t: next((e['fiyat'] for e in o['emirler'] if e['tip'] == t and e.get('fiyat')), None)
    return f('sat'), f('al')
