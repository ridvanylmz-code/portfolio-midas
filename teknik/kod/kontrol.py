"""Yayın kapısı: bağlayıcı kuralların kodla denetimi (haftalik.py kontrol / yayinla çağırır). Yeni kural koymaz.

plan_kontrol  → yayından ÖNCE, plan üzerinde (hata varsa yayinla hiçbir dosya yazmaz)
cikti_kontrol → yayından SONRA, herkese açık dosyalar + defter üzerinde
İkisi de (hatalar, uyarılar) döndürür. Stop kuralı: yeni stop, önceki stop günlük kapanışla kırılmadıysa ondan düşük olamaz.
"""
import datetime as dt, json, os, re

CEKIRDEK = '1 porsiyon çekirdek sat'
YER_TUTUCU = '(Claude: risk-on'
KISISEL = re.compile(r'\d[\d.,]*\s*(?:adet|lot)\b|nakit[^"\n;]{0,25}(?:[₺$]\s*\d|\d[\d.,]*\s*(?:TL|USD))|mevcut(?: nakit)?(?: oran\w*)?\s*:?\s*%\s*\d'
                     r'|maliyet\w*\s*[:=]?\s*[₺$]?\s*\d', re.I)


def onceki_stop(tahminler, hisse, tarih):
    """Bu analizden önceki son (boş olmayan) stop: (hafta, stop) ya da None."""
    r = [(x['hafta'], x['stop']) for x in tahminler if x['hisse'] == hisse and x['hafta'] < tarih and x.get('stop')]
    return max(r) if r else None


def korunacak_stop(tahminler, hisse, tarih, yeni, kapanislar):
    """Yeni stop gevşemişse korunması gereken (hafta, stop); sorun yoksa None. kapanislar: [(YYYY-AA-GG, kapanış)]."""
    o = onceki_stop(tahminler, hisse, tarih)
    if not o or (yeni and yeni >= o[1] - 1e-9): return None
    if any(g >= o[0] and c < o[1] for g, c in kapanislar): return None      # kapanışla kırıldı: yeni stop aşağıda olabilir
    return o


def _cekirdek(o):
    return next((e for e in o['emirler'] if e['emir'].startswith(CEKIRDEK)), None)


def _stop_alarmi(o):
    return next((x for x in o['alarmlar'] if CEKIRDEK in x['ad']), None)


def stop_koru(p, tahminler, kapanislar, tr=str):
    """Gevşeyen stopları eskisine çeker: stop + emir + alarm + not birlikte. Değişenlerin listesini döndürür."""
    out = []
    for h, o in p['hisseler'].items():
        k = None if o.get('rol') == 'aday' else korunacak_stop(tahminler, h, p['tarih'], o['stop'], kapanislar.get(h, []))
        if not k: continue
        hafta, s = k; eski = o['stop']; o['stop'] = s; kay = f'Eski stop korundu ({hafta[8:]}.{hafta[5:7]})'
        haftalik = (o.get('merdiven') or {}).get('1H', {}).get('gecerli')
        e, a = _cekirdek(o), _stop_alarmi(o)
        if not haftalik:                                    # haftalık SAT'ta diğer emirler zaten düşer
            if not e:
                e = dict(tip='stop', emir=CEKIRDEK + ' (kapanış)', adet=None,
                         kosul='Günlük kapanış altındaysa ertesi gün; RSI ≤ 25 / z ≤ −2,5 ise bir kez ertele, 5 işlem günü son sınır')
                o['emirler'].append(e)
            e.update(fiyat=s, metin=tr(s), kaynak=kay)
            if not a: a = dict(yon='cross_down'); o['alarmlar'].append(a)
            a.update(fiyat=s, ad=f'{h} {tr(s)} — {e["emir"]}', mesaj=f"{kay}. {e['kosul']}")
        o['notlar'] = (o.get('notlar', '') + f" Eski stop {tr(s)} korundu (kural {tr(eski) if eski else 'stop yok'} verdi).").strip()
        out.append((h, eski, s, hafta))
    return out


def alis_stop_alti(o):
    """Geri alış çizgisi çekirdek stopun altında mı? Eski stop korununca sonradan oluşabilir."""
    return [e for e in o['emirler'] if e['tip'] == 'al' and e.get('fiyat') and o.get('stop') and e['fiyat'] <= o['stop']]


def alis_uygula(p):
    """Stopun altındaki geri alış emri + alarmı düşer. Değişen hisseler."""
    out = []
    for h, o in p['hisseler'].items():
        for e in alis_stop_alti(o):
            e.update(tip='not', emir='Sattığını geri al', fiyat=None, metin='Yok', adet=None, kaynak='', kosul='Alış çizgisi çekirdek stopun altında kalıyor'); out.append(h)
        if h in out: o['alarmlar'] = [x for x in o['alarmlar'] if 'geri al' not in x['ad']]
    return out


def riskoff_uygula(p):
    """Risk-off'ta alım yok (nakit kuralı): geri alım emri + alarmı düşer, kenardaki porsiyon 'Kullanma'. Değişen hisseler."""
    out = []
    if p.get('rejim_kod') != 'risk-off': return out
    for h, o in p['hisseler'].items():
        n = 0
        for e in o['emirler']:
            if e['tip'] == 'al':
                e.update(tip='not', emir='Sattığını geri al', fiyat=None, metin='Yok', adet=None, kosul='Risk-off: geri alım yok'); n += 1
            elif e['emir'] == 'Kenardaki porsiyon' and not (e.get('metin') or '').startswith('Kullanma'):
                e.update(metin='Kullanma', kosul='Risk-off'); n += 1
        o['alarmlar'] = [x for x in o['alarmlar'] if 'geri al' not in x['ad']]
        if n: out.append(h)
    return out


def plan_kontrol(p, tahminler, kapanislar, bantlar):
    hata, uyari = [], []
    T = p['tarih']; H = p['hisseler']; kod = p.get('rejim_kod')
    # 1) stop gevşemez; stop = emir = alarm
    for h, o in H.items():
        k = None if o.get('rol') == 'aday' else korunacak_stop(tahminler, h, T, o['stop'], kapanislar.get(h, []))
        if k: hata.append(f"{h}: stop gevşedi {k[1]} ({k[0]}) → {o['stop']}; eski stop kapanışla kırılmadı (kontrol --duzelt eskisine çeker)")
        e, a = _cekirdek(o), _stop_alarmi(o)
        for ad, x in (('emir', e), ('alarm', a)):
            if x and o['stop'] and abs(x['fiyat'] - o['stop']) > 0.005: hata.append(f"{h}: stop {o['stop']} ama {ad} {x['fiyat']}")
        if alis_stop_alti(o): hata.append(f'{h}: geri alış çizgisi çekirdek stopun altında (kontrol --duzelt kaldırır)')
        for t in ('sat', 'al'):                            # tek çizgi: hisse başına bir satış, bir alış fiyatı
            if len({e['fiyat'] for e in o['emirler'] if e['tip'] == t and e.get('fiyat')}) > 1: hata.append(f'{h}: birden fazla {t} fiyatı (tek çizgi kuralı)')
    # 2) 4s / haftalık tetik → SAT en üstte, haftalıkta alım/satış emri kalmaz
    for h, o in H.items():
        M = {} if o.get('rol') == 'aday' else o.get('merdiven') or {}
        hft, s4 = M.get('1H', {}).get('gecerli'), M.get('4s', {}).get('gecerli')
        if not (hft or s4): continue
        if not o.get('merdiven_ust') or not o['emirler'] or not o['emirler'][0]['emir'].startswith('SAT'):
            hata.append(f"{h}: {'haftalık' if hft else '4s'} stop tetikte ama en üstte SAT yok")
        if hft and any(e['tip'] in ('al', 'sat', 'sigorta') for e in o['emirler']): hata.append(f'{h}: haftalık stop tetikte ama alım/satış emri duruyor')
    # 3) herkese açık dosyalara giden serbest metinlerde kişisel veri
    metin = [('rejim', p.get('rejim', ''))]
    for h, o in H.items(): metin += [(f'{h}.{k}', o.get(k) or '') for k in ('notlar', 'bilanco')]
    metin += [(f'onceki_sonuclar.{k}', ' '.join(map(str, v))) for k, v in (p.get('onceki_sonuclar') or {}).items()]
    for ad, m in metin:
        b = KISISEL.search(m)
        if b: hata.append(f'{ad}: kişisel veri herkese açık dosyaya gider: "{b.group(0)}"')
    # 4) alarm sayısı
    for h, o in H.items():
        if len(o['alarmlar']) > 5: hata.append(f"{h}: {len(o['alarmlar'])} alarm (sınır 5)")
        if o.get('rol') != 'aday' and o['B'].get('tetik') and not (o.get('merdiven') or {}).get('1H', {}).get('gecerli') and not any('B hedefi' in x['ad'] for x in o['alarmlar']):
            uyari.append(f"{h}: B hedefi 1 alarmı yok (altta bölge çıkmadı; {o['B']['tetik']} altı için önceki dip gibi bir seviye yaz)")
    # 5) rejim kararı ve risk-off alım yasağı
    if kod not in bantlar: hata.append(f'rejim_kod geçersiz: {kod}')
    if YER_TUTUCU in p.get('rejim', ''): hata.append('rejim sonucu yazılmamış (VIX / ADX ile karar ver, rejim_kod ile aynı olsun)')
    for h, o in H.items():
        if kod == 'risk-off' and any(e['tip'] == 'al' for e in o['emirler']): hata.append(f'{h}: risk-off ama alım emri var')
        ken = next((e for e in o['emirler'] if e['emir'] == 'Kenardaki porsiyon'), None)
        if ken and (kod == 'risk-off' or o['mod'] == 'Savunma') and not (ken.get('metin') or '').startswith('Kullanma'):
            hata.append(f"{h}: {'risk-off' if kod == 'risk-off' else 'Savunma'} ama kenardaki porsiyon kullanılabilir görünüyor")
    # 6) veri güncel, önceki tahminler puanlı
    son = {h: k[-1][0] for h, k in kapanislar.items() if k}
    for h in H:
        if h not in son: hata.append(f'{h}: günlük veri yok')
    if son:
        en = max(son.values()); fark = (dt.date.fromisoformat(T) - dt.date.fromisoformat(en)).days
        for h, g in son.items():
            if g < en: hata.append(f'{h}: verisi eski ({g}, diğerleri {en})')
        if fark > 4: hata.append(f'veri eski: son kapanış {en}, analiz {T}')
        elif fark > 1 and dt.date.fromisoformat(T).weekday() not in (5, 6, 0): uyari.append(f'son kapanış {en}, analiz {T}: tatil değilse veri dalını yenile')
    for h in H:
        r = [x for x in tahminler if x['hisse'] == h and x['hafta'] < T]
        if not r: continue
        x = max(r, key=lambda x: x['hafta'])
        if x['id'] not in (p.get('onceki_sonuclar') or {}) and not x.get('sonuc'): hata.append(f"{x['id']}: önceki tahmin puanlanmadı (onceki_sonuclar)")
    return hata, uyari


def pozisyon_uyari(p, son, elde):
    """Uyuşmayan kaynaklar: iş akışı günlükleri (son: {hisse: adet}) ile herkese açık sembol listesi (elde). Adet yazılmaz."""
    a = {h for h, n in (son or {}).items() if float(n) > 0}; b = set(elde or [])
    if not son or elde is None: return []
    return ([f'{h}: günlüklerde pozisyon var, holdings.json’da yok' for h in sorted(a - b)] +
            [f'{h}: holdings.json’da var, günlüklerde pozisyon yok' for h in sorted(b - a)])


def cikti_kontrol(p, veri, docs, defter):
    """Yayın çıktısı: kişisel veri taraması, alarm listesi, SAT satırı, salinim.json ile plan stopu."""
    hata = []
    for kls in (veri, docs):
        for ad in sorted(os.listdir(kls)):
            if not ad.endswith(('.json', '.csv', '.txt', '.md')): continue
            b = KISISEL.search(open(os.path.join(kls, ad), encoding='utf-8').read())
            if b: hata.append(f'{ad}: herkese açık dosyada kişisel veri: "{b.group(0)}"')
    AL = json.load(open(os.path.join(veri, 'alarmlar.json'), encoding='utf-8'))
    S = json.load(open(os.path.join(docs, 'salinim.json'), encoding='utf-8'))
    for h, o in p['hisseler'].items():
        f0 = o.get('canli') or o['kapanis']; A = [x for x in AL if x['sembol'].endswith(':' + h)]
        if len(A) > 5: hata.append(f'{h}: {len(A)} alarm (sınır 5)')
        for x in A:
            if (x['yon'] == 'cross_up') == (x['fiyat'] <= f0): hata.append(f"{h}: {x['fiyat']} alarmı fiyatın zaten ötesinde")
        for r in S:
            if r['hisse'] == h and r['emir'].startswith(CEKIRDEK) and abs(r['fiyat'] - o['stop']) > 0.005: hata.append(f"{h}: salinim.json stop {r['fiyat']}, plan {o['stop']}")
    tetik = [h for h, o in p['hisseler'].items() if o.get('merdiven_ust')]
    if tetik:
        D = open(defter, encoding='utf-8').read(); bas = D.split('**Rejim:**')[0]
        hata += [f'{h}: defterin en üstünde SAT satırı yok' for h in tetik if f'⛔ {h}: SAT' not in bas]
    return hata
