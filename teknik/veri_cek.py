"""Haftalık analiz verisini TradingView'den MCP'siz çeker (Gemini CLI ve başka ajanlar için).

Claude Code'da büyük MCP `get-ohlcv` sonuçları kendiliğinden dosyaya düşer; Gemini CLI'de düşmez (sonuç bağlama
girer, 11 çağrı ≈ 1M token). Bu betik aynı veriyi TradingView websocket'inden (anahtarsız, gayriresmi; botun
`scripts/bist_bars.py` yedeğiyle aynı yol) çekip `haftalik.py veri`nin okuduğu biçimde dosyaya yazar.

Kullanım:
  python3 teknik/veri_cek.py --pazar bist            # 5 hisse 4h 5000 + 6 endeks 1D 1500
  python3 teknik/veri_cek.py --pazar abd             # haftalik-analiz skill'i › Veri
  python3 teknik/veri_cek.py --pazar bist --ekle BIST:EREGL:4h:5000
  python3 teknik/haftalik.py veri --klasor teknik/is/ham   # sonra her zamanki akış

Çıktı: teknik/is/ham/ohlcv_<BORSA>_<SEMBOL>_<aralık>.json  ({symbol, interval, bars:[{t,o,h,l,c,v}]})
Not: Oturumsuz veri BIST'te 15 dk gecikmeli olabilir; analiz kapanıştan sonra yapıldığı için sorun değil.
Çalışmazsa (TradingView websocket'i kapatırsa) yedek: MCP get-ohlcv sonucunu ajan dosyaya yazar → aynı klasör.
"""
import argparse, json, os, re, sys, time

KOK = os.path.dirname(os.path.abspath(__file__))
HAM = os.path.join(KOK, 'is', 'ham')

LISTE = {
    'bist': [(f'BIST:{s}', iv, n) for s in ['BIENY', 'SASA', 'SMRTG', 'MIATK', 'THYAO'] for iv, n in [('4h', 5000), ('1h', 1500)]]   # 1h: stop merdiveni
            + [(f'BIST:{s}', '1D', 1500) for s in ['XU100', 'XTAST', 'XKMYA', 'XUSIN', 'XBLSM', 'XULAS']],
    'abd': [(s, iv, n) for s in ['NASDAQ:RKLB', 'NASDAQ:SGML', 'NYSE:UAMY'] for iv, n in [('1D', 1600), ('1h', 1500)]]
           + [('NASDAQ:CRWV', '1h', 3500), ('NASDAQ:WYFI', '1h', 3500)]
           + [(s, '1D', 1500) for s in ['AMEX:SPY', 'CBOE:VIX', 'NASDAQ:UFO', 'NASDAQ:SMH', 'AMEX:LIT', 'NASDAQ:WGMI', 'AMEX:REMX']],
}


def abd_liste(klasor, market_yolu):
    """ABD analiz listesi: eldekiler (holdings.json, yalnız sembol) + takip listesinin en güçlü 2 adayı → klasor/liste_abd.json."""
    sys.path.insert(0, os.path.join(KOK, 'kod'))
    import liste as LS
    D = os.path.join(os.path.dirname(KOK), 'docs', 'data')
    ok = lambda f: json.load(open(f, encoding='utf-8'))
    try:
        L = LS.kur(ok(os.path.join(D, 'holdings.json'))['holdings'], ok(os.path.join(D, 'symbols.json'))['tickers'], ok(market_yolu), LS.oku(klasor))
    except (OSError, ValueError, KeyError) as e:
        print('Liste kurulamadı, önceki/varsayılan liste:', type(e).__name__, e); L = LS.oku(klasor)
    return L


def abd_isler(L):
    """Listedeki hisseler + listeden düşmüş ama karnesi süren hisseler + endeks, VIX ve sektör vekilleri."""
    is_, var = [], set()
    def ekle(s, iv, n):
        if (s, iv) not in var: var.add((s, iv)); is_.append((s, iv, n))
    yalniz1h = {'CRWV', 'WYFI'}                          # kısa geçmiş: günlük 1 saatlikten derlenir (lib.load)
    sabit = {s.split(':')[1]: s for s, *_ in LISTE['abd']}
    sem = {h: f"{v.get('borsa') or '?'}:{h}" for h, v in L.items()}
    bist = {s.split(':')[1] for s, *_ in LISTE['bist']}
    with open(os.path.join(KOK, 'veri', 'emirler.csv')) as f:
        for h in sorted({x.split(',')[2] for x in f.read().splitlines()[1:]} - bist - set(sem)): sem[h] = sabit.get(h, '?:' + h)
    for h, s in sem.items():
        if h in yalniz1h: ekle(s, '1h', 3500)
        else: ekle(s, '1D', 1600); ekle(s, '1h', 1500)
    for s in ['AMEX:SPY', 'CBOE:VIX'] + [x for v in L.values() for x in v['sek']]: ekle(s, '1D', 1500)
    return is_


COZ = {'1D': '1D', '4h': '240', '1h': '60', '1W': '1W'}


def cek(sembol, aralik, adet, zaman_asimi=40):
    import websocket  # pip install websocket-client
    ws = websocket.create_connection('wss://data.tradingview.com/socket.io/websocket',
                                     origin='https://www.tradingview.com', timeout=zaman_asimi)

    def gonder(m, p):
        g = json.dumps({'m': m, 'p': p}, separators=(',', ':'))
        ws.send(f'~m~{len(g)}~m~{g}')

    try:
        gonder('set_auth_token', ['unauthorized_user_token'])
        gonder('chart_create_session', ['cs', ''])
        gonder('resolve_symbol', ['cs', 'sym', '=' + json.dumps({'symbol': sembol, 'adjustment': 'splits'})])
        gonder('create_series', ['cs', 's1', 's1', 'sym', COZ[aralik], adet, ''])
        bars = {}
        for _ in range(400):
            ham = ws.recv()
            if ham.startswith('~h~') or re.fullmatch(r'~m~\d+~m~~h~\d+', ham):
                ws.send(ham); continue
            for govde in re.split(r'~m~\d+~m~', ham):
                if not govde.startswith('{'):
                    continue
                try:
                    msg = json.loads(govde)
                except ValueError:
                    continue
                if msg.get('m') in ('timescale_update', 'du'):
                    for b in (((msg.get('p') or [None, {}])[1] or {}).get('s1') or {}).get('s') or []:
                        v = b['v']
                        if len(v) >= 5 and v[4]:
                            bars[int(v[0])] = {'t': int(v[0]), 'o': v[1], 'h': v[2], 'l': v[3], 'c': v[4],
                                               'v': (v[5] if len(v) > 5 and v[5] is not None else 0)}
            if 'series_completed' in ham:
                break
            if 'symbol_error' in ham or 'critical_error' in ham:
                raise RuntimeError(f'{sembol}: TradingView hata döndü')
        if not bars:
            raise RuntimeError(f'{sembol}: mum gelmedi')
        return [bars[k] for k in sorted(bars)]
    finally:
        try:
            ws.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pazar', choices=['bist', 'abd'], required=True)
    ap.add_argument('--ekle', action='append', default=[], help='BORSA:SEMBOL:aralık:adet (tekrarlanabilir)')
    ap.add_argument('--klasor', default=HAM)
    ap.add_argument('--market', default='', help='market.json (ABD listesini kurmak için)')
    a = ap.parse_args()
    os.makedirs(a.klasor, exist_ok=True)
    is_ = list(LISTE[a.pazar])
    if a.pazar == 'abd':
        L = abd_liste(a.klasor, a.market); is_ = abd_isler(L)
        print('ABD listesi:', ', '.join(f"{h}{' (aday)' if v['rol'] == 'aday' else ''}" for h, v in L.items()))
    for e in a.ekle:
        b, s, iv, n = e.split(':'); is_.append((f'{b}:{s}', iv, int(n)))
    hata = []
    for sembol, iv, n in is_:
        for deneme in range(3):
            try:
                if sembol.startswith('?:'):              # borsası bilinmeyen: sırayla dene
                    for b in ('NASDAQ', 'NYSE', 'AMEX'):
                        try: bars = cek(b + sembol[1:], iv, n); sembol = b + sembol[1:]; break
                        except Exception: continue
                    else: raise RuntimeError('borsa bulunamadı')
                    if sembol.split(':')[1] in L: L[sembol.split(':')[1]]['borsa'] = sembol.split(':')[0]
                else: bars = cek(sembol, iv, n)
                f = os.path.join(a.klasor, f"ohlcv_{sembol.replace(':', '_')}_{iv}.json")
                json.dump({'symbol': sembol, 'interval': iv, 'count': len(bars), 'bars': bars}, open(f, 'w'))
                print(f'{sembol:14} {iv:3} {len(bars):5} bar → {os.path.relpath(f)}')
                break
            except Exception as e:
                if deneme == 2:
                    hata.append(f'{sembol} {iv}: {e}'); print('HATA', sembol, iv, e)
                time.sleep(2 * (deneme + 1))
    if a.pazar == 'abd': json.dump({'hisseler': L}, open(os.path.join(a.klasor, 'liste_abd.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\nSonraki adım: python3 teknik/haftalik.py veri --klasor {os.path.relpath(a.klasor)}')
    if hata:
        print('Alınamayanlar (MCP get-ohlcv ile çekip aynı klasöre ohlcv_*.json olarak yaz):', *hata, sep='\n  ')
        sys.exit(1)


if __name__ == '__main__':
    main()
