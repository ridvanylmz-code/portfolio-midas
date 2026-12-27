"""Ayrıntılı analiz listesi (Rıdvan kararı 27.12.2026): ABD = eldeki hisseler + takip listesinin en güçlü 2 adayı (farklı temadan).
BIST = sabit beş hisse (değişmedi). Listeyi her gece `veri_cek.py` kurar (`liste_abd.json`, teknik-data dalı); haftalik.py oradan okur.
Aday: henüz alınmamış hisse; planda yalnız alış çizgisi ve "alırsan stop" olur, satış/merdiven emri yazılmaz."""
import json, os

ADAY_SAYISI, AZAMI_ELDE = 2, 8
BILINEN = {   # elle bakılmış borsa, açıklama ve sektör vekilleri; diğerleri market.json'dan gelir
    'RKLB': dict(borsa='NASDAQ', ad='Uzay / roket', sek=['NASDAQ:UFO']),
    'CRWV': dict(borsa='NASDAQ', ad='Yapay zekâ bulut altyapısı', sek=['NASDAQ:SMH']),
    'SGML': dict(borsa='NASDAQ', ad='Lityum madenciliği', sek=['AMEX:LIT']),
    'WYFI': dict(borsa='NASDAQ', ad='Yapay zekâ veri merkezi (WhiteFiber)', sek=['NASDAQ:WGMI', 'NASDAQ:SMH']),
    'UAMY': dict(borsa='NYSE', ad='Antimon / kritik mineraller', sek=['AMEX:REMX']),
}
VARSAYILAN = {h: dict(v, rol='elde') for h, v in BILINEN.items()}


def kur(elde, izlenen, market, onceki=None):
    """→ {hisse: {borsa, ad, sek, rol}}. onceki: geçen liste (aday, ilk 4'te ve trendi ≥5 kaldıkça değişmez)."""
    S = (market or {}).get('stocks') or {}; G = {g['sym']: g for g in (market or {}).get('groups') or []}
    onceki = onceki or {}

    def bilgi(h, rol):
        if h in BILINEN: return dict(BILINEN[h], rol=rol)
        s = S.get(h) or {}; g = G.get(s.get('group')) or {}
        return dict(borsa=s.get('exch'), ad=s.get('group_name') or s.get('sector') or '', rol=rol,
                    sek=[f"{g['exch']}:{g['sym']}"] if g.get('exch') else [])
    el = sorted(elde, key=lambda h: (h not in onceki, h))[:AZAMI_ELDE]
    rs = lambda h: (S[h].get('rs') or {}).get('score') or -999
    uy = sorted([h for h in izlenen if h not in elde and h in S and not S[h].get('stale') and rs(h) > 0
                 and ((S[h].get('trend') or {}).get('points') or 0) >= 5], key=lambda h: -rs(h))
    sira = [h for h in uy[:4] if onceki.get(h, {}).get('rol') == 'aday'] + uy
    ad, grup = [], set()
    for h in sira:
        g = S[h].get('group')
        if h in ad or g in grup: continue
        ad.append(h); grup.add(g)
        if len(ad) == ADAY_SAYISI: break
    return {**{h: bilgi(h, 'elde') for h in sorted(el)}, **{h: bilgi(h, 'aday') for h in ad}}


def oku(klasor):
    """is/ham/liste_abd.json; yoksa varsayılan beş hisse."""
    f = os.path.join(klasor, 'liste_abd.json')
    try:
        L = json.load(open(f, encoding='utf-8'))['hisseler']
        return L or dict(VARSAYILAN)
    except (OSError, ValueError, KeyError):
        return dict(VARSAYILAN)


def is_klasoru():
    return os.environ.get('TA_IS') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'is')
