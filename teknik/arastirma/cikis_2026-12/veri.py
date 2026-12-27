"""Çıkış sınaması verisi (GitHub'da çalışır): TradingView 1D, 4h, 1h mumları → out/<pazar>.pkl.xz {(sembol, aralık): DataFrame t,o,h,l,c}."""
import json, lzma, os, pickle, sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests
KOK = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(KOK, '..', '..'), os.path.join(KOK, '..', '..', '..', 'scripts')]
import veri_cek as V, tvscan as T

ON = {'abd': ['NASDAQ:RKLB', 'NASDAQ:CRWV', 'NASDAQ:SGML', 'NASDAQ:WYFI', 'NYSE:UAMY'], 'bist': ['BIST:' + s for s in 'BIENY SASA SMRTG MIATK THYAO'.split()]}
ENDEKS = {'abd': 'AMEX:SPY', 'bist': 'BIST:XU100'}


def evren(p):
    F = [{'left': 'type', 'operation': 'equal', 'right': 'stock'}, {'left': 'typespecs', 'operation': 'has', 'right': ['common']}, {'left': 'is_primary', 'operation': 'equal', 'right': True}]
    if p == 'abd':
        F += [{'left': 'market_cap_basic', 'operation': 'egreater', 'right': 3e8}, {'left': 'exchange', 'operation': 'in_range', 'right': ['NASDAQ', 'NYSE', 'AMEX']}]
    r = requests.post(T.url_for('america' if p == 'abd' else 'turkey'), headers=T.HEADERS, timeout=60, data=json.dumps(
        {'filter': F, 'options': {'lang': 'en'}, 'columns': ['close', 'ATR', 'average_volume_30d_calc'], 'range': [0, 6000]})); r.raise_for_status()
    D = [(x['s'], *x['d']) for x in r.json()['data'] if all(x['d'])]; print(p, 'tarama', len(D))
    D = [(s, c * v) for s, c, a, v in D if p == 'bist' or (a / c >= .04 and c * v >= 20e6)]
    D.sort(key=lambda x: -x[1]); L = [s for s, _ in D][:250 if p == 'abd' else 150]
    return list(dict.fromkeys(L + ON[p]))


def al(x):
    s, iv = x
    for i in range(3):
        try:
            d = pd.DataFrame(V.cek(s, iv, 20000)); d['t'] = pd.to_datetime(d.t, unit='s'); return x, d[['t', 'o', 'h', 'l', 'c']]
        except Exception as e: h = e; time.sleep(3 * (i + 1))
    return x, str(h)[:100]


os.makedirs('out', exist_ok=True); kotu = 0
for p in ('abd', 'bist'):
    L = evren(p); print(p, len(L), L[:12], flush=True)
    I = [(s, iv) for s in L for iv in ('1D', '4h', '1h')] + [(ENDEKS[p], '1D')]
    with ThreadPoolExecutor(6) as ex: R = dict(ex.map(al, I))
    H = {k: v for k, v in R.items() if isinstance(v, str)}; D = {k: v for k, v in R.items() if not isinstance(v, str)}
    print(p, 'tamam', len(D), 'hata', len(H), list(H.items())[:10])
    for iv in ('1D', '4h', '1h'):
        n = pd.Series([len(v) for k, v in D.items() if k[1] == iv]); b = pd.Series([v.t.iat[0] for k, v in D.items() if k[1] == iv]); print(iv, n.describe().round().to_dict(), 'ilk', b.min(), 'medyan', b.median())
    kotu += len(D) < .9 * len(I)
    with lzma.open(f'out/{p}.pkl.xz', 'wb', preset=3) as f: pickle.dump({k: v.to_dict('list') if 0 else (v.t.astype('int64').to_numpy(), v[list('ohlc')].to_numpy('float32')) for k, v in D.items()}, f)
print({f: os.path.getsize('out/' + f) // 10**6 for f in os.listdir('out')}); sys.exit(int(kotu))
