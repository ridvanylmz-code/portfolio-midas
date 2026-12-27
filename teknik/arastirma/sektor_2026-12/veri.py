"""Sektör sınaması verisi (GitHub'da çalışır): günlük kapanışlar → veri.json.gz {sembol: {src, d: [gün], c: [kapanış]}}."""
import gzip, json, os, sys, time
from datetime import datetime, timezone
import requests
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import veri_cek as V

ABD = 'SPY XLK XLC XLY XLP XLV XLF XLI XLE XLB XLU XLRE'.split()
BIST = 'XU100 XGIDA XTEKS XKAGT XKMYA XTAST XMANA XMESY XMADN XELKT XULAS XTRZM XTCRT XILTM XSPOR XSGRT XFINK XAKUR XHOLD XGMYO XBLSM XINSA'.split()
gun = lambda t: datetime.fromtimestamp(t, timezone.utc).date().isoformat()


def yahoo(s):
    """Temettü dahil düzeltilmiş kapanış, en uzun geçmiş."""
    r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}', params=dict(period1=0, period2=int(time.time()), interval='1d', events='div,split'),
                     headers={'User-Agent': 'Mozilla/5.0'}, timeout=40)
    r.raise_for_status(); x = r.json()['chart']['result'][0]
    P = [(gun(t), c) for t, c in zip(x['timestamp'], x['indicators']['adjclose'][0]['adjclose']) if c]
    return dict(src='yahoo adjclose', d=[a for a, _ in P], c=[round(b, 5) for _, b in P])


def tv(s):
    b = V.cek('BIST:' + s, '1D', 12000)
    return dict(src='tradingview', d=[gun(x['t']) for x in b], c=[x['c'] for x in b])


out, hata = {}, []
for s, f in [(s, yahoo) for s in ABD] + [(s, tv) for s in BIST]:
    for i in range(3):
        try:
            out[s] = f(s); print(s, out[s]['src'], len(out[s]['d']), out[s]['d'][0], out[s]['d'][-1], flush=True); break
        except Exception as e:
            print(s, type(e).__name__, str(e)[:100], flush=True); time.sleep(4 * (i + 1))
    else: hata.append(s)
    time.sleep(.6)
os.makedirs('out', exist_ok=True)
with gzip.open('out/veri.json.gz', 'wt') as f: json.dump(out, f)
print('eksik:', hata); sys.exit(0 if len(out) > 20 else 1)
