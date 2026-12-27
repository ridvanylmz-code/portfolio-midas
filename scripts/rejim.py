"""Bağlayıcı piyasa rejimi ve nakit hedefi — TEK kaynak (Rıdvan kararı: 12.12.2026 nakit tablosu, 27.12.2026 üç gün teyit).

Ham kural (günlük kapanış):
  ABD : risk-on = SPY > EMA89 > EMA233 ve VIX < 20 · risk-off = SPY < EMA89 < EMA233 ya da VIX > 25 · diğer nötr
  BIST: risk-on = XU100 > EMA89 > EMA233 · risk-off = XU100 < EMA89 < EMA233 ve ADX > 40 ve −DI > +DI · diğer nötr
Teyit: yeni rejim ancak arka arkaya TEYIT kapanışta aynı ham sonuç gelince geçerli olur (sınırda gidip gelmeyi önler).
Kullananlar: market.py / market_bist.py (market*.json → regime.kural), teknik/haftalik.py (plan). Yalnız stdlib.
Mumlar: teknik-data dalı (ohlcv_*_1D.json); o günün kapanışı dalda yoksa tarayıcının tamamlanmış kapanışı eklenir.
"""
import json
import os
from datetime import datetime, timezone

import takvim

TEYIT = 3
NAKIT = {'risk-on': (10, 0, 20), 'nötr': (30, 20, 40), 'risk-off': (50, 40, 70)}   # hedef, alt, üst (%)
AD = {'risk-on': 'Risk-on', 'nötr': 'Nötr', 'risk-off': 'Risk-off'}
DOSYA = {'abd': ('ohlcv_AMEX_SPY_1D.json', 'ohlcv_CBOE_VIX_1D.json'), 'bist': ('ohlcv_BIST_XU100_1D.json', None)}
ISINMA = 233
SINIR = 0.005   # EMA89'a %0,5'ten yakınsa "sınırda"


def _ema(v, n):
    k, e, out = 2 / (n + 1), None, []
    for x in v:
        e = x if e is None else x * k + e * (1 - k)
        out.append(e)
    return out


def _rma(v, n):
    e, out = None, []
    for x in v:
        e = x if e is None else x / n + e * (1 - 1 / n)
        out.append(e)
    return out


def _adx(bars, n=14):
    """bars [(gün, h, l, c)] → [(adx, +DI, −DI)] (teknik/kod/lib.py adx ile aynı yumuşatma)."""
    tr, pdm, mdm = [], [], []
    for i, (_, h, lo, _c) in enumerate(bars):
        if not i:
            tr.append(h - lo); pdm.append(0.0); mdm.append(0.0)
            continue
        ph, pl, pc = bars[i - 1][1:4]
        tr.append(max(h - lo, abs(h - pc), abs(lo - pc)))
        up, dn = h - ph, pl - lo
        pdm.append(up if up > dn and up > 0 else 0.0)
        mdm.append(dn if dn > up and dn > 0 else 0.0)
    a, p, m = _rma(tr, n), _rma(pdm, n), _rma(mdm, n)
    pdi = [100 * x / y if y else 0.0 for x, y in zip(p, a)]
    mdi = [100 * x / y if y else 0.0 for x, y in zip(m, a)]
    dx = [100 * abs(x - y) / (x + y) if x + y else 0.0 for x, y in zip(pdi, mdi)]
    return list(zip(_rma(dx, n), pdi, mdi))


def ham_kod(pazar, c, e89, e233, vix=None, adx=None, pdi=None, mdi=None):
    if pazar == 'abd':
        if (vix is not None and vix > 25) or c < e89 < e233:
            return 'risk-off'
        return 'risk-on' if c > e89 > e233 and (vix is None or vix < 20) else 'nötr'
    if c < e89 < e233 and adx is not None and adx > 40 and mdi > pdi:
        return 'risk-off'
    return 'risk-on' if c > e89 > e233 else 'nötr'


def hesapla(pazar, bars, vix=None, teyit=TEYIT):
    """bars: [(YYYY-AA-GG, h, l, c)] eskiden yeniye; vix: {gün: kapanış} (yalnız ABD). Yetersiz veri → None."""
    if len(bars) < ISINMA + teyit:
        return None
    c = [b[3] for b in bars]
    e89, e233 = _ema(c, 89), _ema(c, 233)
    dmi = _adx(bars) if pazar == 'bist' else None
    kod, dizi, v = None, [], None
    for i in range(ISINMA, len(bars)):
        v = (vix or {}).get(bars[i][0], v)
        h = ham_kod(pazar, c[i], e89[i], e233[i], v, *(dmi[i] if dmi else ()))
        dizi.append(h)
        if kod is None or (len(dizi) >= teyit and all(x == h for x in dizi[-teyit:])):
            kod = h
    ham, n = dizi[-1], 0
    for x in reversed(dizi):
        if x != ham:
            break
        n += 1
    hd, al, us = NAKIT[kod]
    out = {'kod': kod, 'ad': AD[kod], 'hedef': hd, 'alt': al, 'ust': us, 'ham': ham, 'ham_gun': n, 'teyit': teyit,
           'tarih': bars[-1][0], 'endeks': 'SPY' if pazar == 'abd' else 'XU100', 'kapanis': round(c[-1], 2),
           'ema89': round(e89[-1], 2), 'ema233': round(e233[-1], 2),
           'sinirda': ham != kod or abs(c[-1] / e89[-1] - 1) < SINIR}
    if pazar == 'abd':
        out['vix'] = None if v is None else round(v, 2)
        if v is None:
            out['uyari'] = 'VIX verisi yok; yalnız EMA kuralı'
    else:
        out.update(adx=round(dmi[-1][0], 1), pdi=round(dmi[-1][1], 1), mdi=round(dmi[-1][2], 1))
    return out


ELLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'market', 'rejim_elle.json')
SERT = ['risk-on', 'nötr', 'risk-off']


def elle(pazar, r):
    """Rıdvan'ın elle koyduğu taban (market/rejim_elle.json): kuraldan daha temkinliyse o geçerlidir. Kaldırmak: kaydı sil."""
    try:
        with open(ELLE, encoding='utf-8') as f:
            e = json.load(f).get(pazar)
    except (OSError, ValueError):
        e = None
    if not r or not e or SERT.index(e['kod']) <= SERT.index(r['kod']):
        return r
    hd, al, us = NAKIT[e['kod']]
    return {**r, 'kural_kod': r['kod'], 'kod': e['kod'], 'ad': AD[e['kod']], 'hedef': hd, 'alt': al, 'ust': us, 'elle': e['tarih'],
            'uyari': f"yazılı kural {r['kod']} diyor; {e['neden']}"}


def _oku(yol, pazar):
    with open(yol, encoding='utf-8') as f:
        rows = json.load(f)['bars']
    d = {}
    for b in rows:
        d[datetime.fromtimestamp(b['t'], timezone.utc).astimezone(takvim.TZ[pazar]).date().isoformat()] = (b['h'], b['l'], b['c'])
    return [(g, *map(float, d[g])) for g in sorted(d)]


def dosyadan(klasor, pazar, canli=None, vix_canli=None, now=None):
    """teknik-data dosyalarından bağlayıcı rejim. canli=(h, l, c): tarayıcının son kapanışı; yalnız seans tamamlandıysa eklenir."""
    ana, vf = DOSYA[pazar]
    son = takvim.son_tamamlanan(pazar, now).isoformat()
    try:
        bars = [b for b in _oku(os.path.join(klasor, ana), pazar) if b[0] <= son]   # yarım bar girmez
    except (OSError, ValueError, KeyError):
        return None
    vix = {}
    if vf:
        try:
            vix = {b[0]: b[3] for b in _oku(os.path.join(klasor, vf), pazar)}
        except (OSError, ValueError, KeyError):
            pass
    if bars and bars[-1][0] < son and canli and all(canli) and _bir_onceki(son, pazar) == bars[-1][0] and _seans_disi(pazar, son, now):
        bars.append((son, *map(float, canli)))
        if vix_canli:
            vix.setdefault(son, float(vix_canli))
    r = hesapla(pazar, bars, vix)
    r = elle(pazar, r)
    if r and r['tarih'] < son:
        r['uyari'] = f"kapanış verisi eski ({r['tarih']}, beklenen {son})"
    return r


def _bir_onceki(g, pazar):
    from datetime import timedelta
    d = takvim.gun(g) - timedelta(days=1)
    while not takvim.islem_gunu(d, pazar):
        d -= timedelta(days=1)
    return d.isoformat()


def _seans_disi(pazar, son, now):
    """Tarayıcı fiyatı hâlâ `son` gününün kapanışı mı? (sonraki seans başlamadıysa evet)"""
    t = (now or datetime.now(timezone.utc)).astimezone(takvim.TZ[pazar])
    return t.date().isoformat() == son or not takvim.islem_gunu(t.date(), pazar) or t.hour < 9


def uygula(reg, kural, onceki=None):
    """Bot puanı sözlüğüne bağlayıcı kuralı yazar: label ve cash_target kuraldan, bot etiketi `bot_label`da bilgi olarak kalır."""
    reg = dict(reg or {})
    if not kural and onceki:
        kural = {**onceki, 'uyari': 'yeni hesap yapılamadı, önceki rejim korunuyor'}
    reg['bot_label'], reg['bot_borderline'] = reg.get('label'), reg.pop('borderline', None)
    if not kural:   # hiç veri yok: nakit tablosu yine bağlayıcı tablodan, etiket bot puanından
        kod = {'Risk-on': 'risk-on', 'Risk-off': 'risk-off'}.get((reg.get('label') or '').split(' ')[0], 'nötr')
        hd, al, us = NAKIT[kod]
        reg.update(cash_target=[al, us], cash_hedef=hd, borderline=True, kural=None)
        return reg
    reg.update(label=kural['ad'], cash_target=[kural['alt'], kural['ust']], cash_hedef=kural['hedef'],
               borderline=kural['sinirda'], kural=kural)
    return reg
