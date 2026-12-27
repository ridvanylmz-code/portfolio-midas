"""Satış sinyali kaydı: stop merdiveni (1s / 4s / haftalık) ve çekirdek stop kırılımları, kapanışla.

  python3 teknik/kod/sinyal_log.py --pazar abd|bist   (önce: haftalik.py veri --klasor <mumlar>)
→ docs/data/sinyal_log.json · docs/bist/data/sinyal_log.json

Kayıt: {id, hisse, tf, tarih, bar, seviye, fiyat, kalan, donus}. fiyat = kırılım barının kapanışı; donus = çizginin yeniden
üstüne kapanan ilk bar. İlk yazılan tarih/seviye/fiyat sonradan değişmez; yalnız donus eklenir. Adet ya da pozisyon içermez:
uygulanıp uygulanmadığını telefon, şifreli işlem kaydıyla eşler (docs/karar.js).
"""
import argparse, datetime as dt, json, os, sys
import numpy as np

KOD = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.dirname(os.path.dirname(KOD))
sys.path[:0] = [KOD, os.path.join(KOK, 'scripts')]
import merdiven as M  # noqa: E402

YOL = {'abd': os.path.join(KOK, 'docs', 'data', 'sinyal_log.json'), 'bist': os.path.join(KOK, 'docs', 'bist', 'data', 'sinyal_log.json')}
PLAN = os.path.join(KOK, 'docs', 'teknik', 'data', 'salinim.json')
SAKLA_GUN = 400


def kirilimlar(d, L, bas):
    """[(bar no, dönüş bar no | None)]: kapanışın çizginin altına indiği barlar, `bas` tarihinden sonra."""
    alt = ((d.c < L) & L.notna()).to_numpy()
    ts = (d['t_son'] if 't_son' in d else d.t).astype(str).str[:10].to_numpy()
    out = []
    for i in np.where(alt & ~np.r_[False, alt[:-1]])[0]:
        if ts[i] < bas or i == 0:
            continue
        j = np.where(~alt[i:])[0]
        out.append((i, i + j[0] if len(j) else None))
    return out


def merdiven_kaydi(sym, bist, P=None):
    R = []
    for tf, d in M.seriler(sym, bist, P).items():
        if tf not in M.KALAN:
            continue
        L = M.cizgi(d, M.secim(sym, tf))
        ts = (d['t_son'] if 't_son' in d else d.t).astype(str)
        for i, j in kirilimlar(d, L, M.YURURLUK):
            bar = ts.iat[i][:16]
            R.append(dict(id=f'{sym}|{tf}|{bar}', hisse=sym, tf=tf, tarih=bar[:10], bar=bar, seviye=round(float(L.iat[i]), 4),
                          fiyat=round(float(d.c.iat[i]), 4), kalan=M.KALAN[tf],
                          donus=dict(tarih=ts.iat[j][:10], fiyat=round(float(d.c.iat[j]), 4)) if j is not None else None))
    return R


def cekirdek_kaydi(sym, bist, plan, P=None):
    """Plandaki çekirdek stop: plan tarihinden SONRAKİ ilk günlük kapanış altında ise bir kayıt (1 porsiyon)."""
    st = [r for r in plan if r.get('hisse') == sym and r.get('tip') == 'stop' and 'çekirdek' in r.get('emir', '') and r.get('fiyat')]
    P = P or os.environ.get('TA_DATA', 'data/')
    g = M._pkl(P, sym, '1D')
    if g is None:
        h = M._pkl(P, sym, '1h')
        g = M._agg(h, h.t.dt.date) if h is not None else None
    if not st or g is None:
        return []
    f, bas = float(st[0]['fiyat']), st[0]['hafta']
    t = g.t.astype(str).str[:10]; c = g.c[(t > bas) & (g.c < f)]
    if c.empty:
        return []
    i = c.index[0]; k = g[(g.index > i) & (g.c >= f)]
    return [dict(id=f'{sym}|cekirdek|{t[i]}', hisse=sym, tf='cekirdek', tarih=t[i], bar=t[i], seviye=f, fiyat=round(float(c.iloc[0]), 4), kalan=None,
                 donus=dict(tarih=t[k.index[0]], fiyat=round(float(k.c.iloc[0]), 4)) if len(k) else None)]


def birlestir(eski, yeni, bugun):
    """İlk yazılan kayıt sabit; yalnız boş dönüş doldurulur. Aynı çekirdek stop yeni planda yeniden yazılmaz."""
    K = {x['id']: x for x in eski}
    for y in yeni:
        x = K.get(y['id'])
        if x is None:
            if y['tf'] == 'cekirdek' and any(z['hisse'] == y['hisse'] and z['tf'] == 'cekirdek' and not z['donus'] for z in K.values()):
                continue
            K[y['id']] = y
        elif not x['donus'] and y['donus']:
            x['donus'] = y['donus']
    sinir = str(dt.date.fromisoformat(bugun) - dt.timedelta(days=SAKLA_GUN))
    return sorted((x for x in K.values() if x['tarih'] >= sinir), key=lambda x: (x['bar'], x['hisse'], x['tf']))


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument('--pazar', required=True, choices=list(YOL)); a.add_argument('--data')
    a = a.parse_args(argv)
    bist = a.pazar == 'bist'
    P = a.data or os.path.join(KOK, 'teknik', 'is', 'data')
    B = ['BIENY', 'SASA', 'SMRTG', 'MIATK', 'THYAO']
    H = B if bist else sorted({f.split('_')[0] for f in os.listdir(P) if f.endswith('_1h.pkl')} - set(B))   # ABD: mumu çekilen liste (eldekiler + 2 aday)
    def oku(yol):
        try:
            with open(yol, encoding='utf-8') as f: return json.load(f)
        except (OSError, ValueError): return None
    plan, e = oku(PLAN) or [], (oku(YOL[a.pazar]) or {}).get('sinyaller', [])
    Y, son = [], ''
    for s in H:
        r = merdiven_kaydi(s, bist, P) + cekirdek_kaydi(s, bist, plan, P)
        h = M._pkl(P, s, '1h')
        if h is not None: son = max(son, str(h.t.iat[-1])[:10])
        Y += r
    if not son: sys.exit('mum yok: sinyal kaydı yazılmadı')
    once = json.dumps(e, sort_keys=True); K = birlestir(json.loads(once), Y, son)
    if json.dumps(K, sort_keys=True) == once:
        print('sinyal kaydı: değişiklik yok'); return 0
    with open(YOL[a.pazar], 'w', encoding='utf-8') as f:
        json.dump(dict(son_bar=son, baslangic=M.YURURLUK, sinyaller=K), f, ensure_ascii=False, indent=0); f.write('\n')
    print(f'sinyal kaydı {a.pazar}: {len(K)} kayıt ({len(K) - len(e)} yeni), son bar {son}'); return 0


if __name__ == '__main__':
    sys.exit(main())
