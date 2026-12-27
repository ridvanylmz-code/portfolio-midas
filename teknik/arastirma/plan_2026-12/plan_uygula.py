"""Haftalık plan harfiyen uygulansaydı: 1 Kas 2026'daki adetlerle, plan emirleri 1 saatlik barda sırayla yürütülür.
python3 teknik/arastirma/plan_2026-12/plan_uygula.py   (önce `haftalik.py veri` ve `pozisyon`; adetler yalnız teknik/is/ içinden okunur, dosyaya yazılmaz)

Emirler teknik/veri kayıtlarından: bolgeler.csv + pano_seviyeler.json (sigorta, çekirdek stop) + pano_tahminler.json (mod, rejim). Plan, analiz gününün ertesi günü geçerli.
Porsiyon = 1 Kas adedi / 4 (2 çekirdek + 2 ticaret).
 Sat: en yakın direnç alt kenarı 1 porsiyon (1s RSI 70 / CCI 100 aşağı teyidi), ortası 1 porsiyon (limit). Trend modunda hedefte satış yok, 4s Supertrend(10,2) altı → ticaret satılır.
 Geri al: destek bölgesinde 1s RSI 30 yukarı → satılanın yarısı; 4s Supertrend yeşilken kalan. Savunma: yalnız KRİTİK ve yarım. Risk-off: yok.
 Sigorta: günlük kapanış üstünde → satılanın yarısı ertesi açılışta (12.12'den sonra risk-off'ta yok). Çekirdek stop: günlük kapanış altında → 1 çekirdek porsiyon ertesi açılışta.
 Merdiven (17.12'den): 1s kapanış altı ≤2, 4s yeni kırılım ≤1, haftalık yeni kırılım 0 porsiyon; çizgi üstüne dönmeden geri alım yok.
Uygulanmayan: kenardaki porsiyon, S2 ertelemesi, bilanço öncesi satış, nakit bandı, elle yazılmış istisnalar."""
import json, os, re, sys
import numpy as np, pandas as pd
K = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.environ['TA_DATA'] = K + '/is/data/'; sys.path[:0] = [K + '/kod']
import lib, merdiven as MD
V, B0 = K + '/veri/', pd.Timestamp('2026-11-01')
H = {'abd': 'RKLB CRWV SGML WYFI UAMY'.split(), 'bist': 'BIENY SASA SMRTG MIATK THYAO'.split()}
B = pd.read_csv(V + 'bolgeler.csv'); S = json.load(open(V + 'pano_seviyeler.json')); T = json.load(open(V + 'pano_tahminler.json'))


def planlar(h, d):
    out = []
    for an, b in B[B.hisse == h].groupby('analiz'):
        t = next((x for x in T if x['hafta'] == an and x['hisse'] == h), None); m = (t or {}).get('momentum') or ''
        rj = re.search(r'(?:→|·)\s*\**(risk-off|risk-on|nötr)', m); md = re.search(r'· (Savunma|Bant|Trend)\b', m); c = d.c[d.index <= b.ref.iloc[0]].iloc[-1]
        D = b[b.alt > c].sort_values('alt'); U = b[b.ust < c].sort_values('ust', ascending=False); mod = md[1] if md else 'Bant'
        U = U[U.guc.isin(['KRİTİK'] if mod == 'Savunma' else ['KRİTİK', 'ÖNEMLİ'])]
        sg = [x['seviye'] for x in S if x['hafta'] == an and x['hisse'] == h and re.match(r'(Tam s|S)igorta(?! uyar)', x['etiket'])]
        out.append(dict(t=pd.Timestamp(an), rej=rj[1] if rj else 'nötr', mod=mod, sat=(D.alt.iloc[0], (D.alt.iloc[0] + D.ust.iloc[0]) / 2) if len(D) else None,
                        al=(U.alt.iloc[0], U.ust.iloc[0]) if len(U) else None, sig=sg[0] if sg else None, stop=(t or {}).get('stop')))
    return out


def yurut(h, pz, q0, teyit=True, merdiven=True):
    d = lib.load(h); W = MD.seriler(h, pz == 'bist'); x = W['1s'].copy(); x['t'] = pd.to_datetime(x.t); y = W['4s']; bas = pd.Series(x.t.dt.tz_localize(None) if x.t.dt.tz else x.t)
    gun = bas.dt.normalize().values; tp = (x.h + x.l + x.c) / 3; ma = tp.rolling(20).mean(); cci = (tp - ma) / (.015 * tp.rolling(20).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True)); rsi = lib.rsi(x.c)
    asagi = ((rsi < 70) & (rsi.shift() >= 70)) | ((cci < 100) & (cci.shift() >= 100)); yukari = (rsi > 30) & (rsi.shift() <= 30)
    ty = pd.to_datetime(y.t); ty = ty.dt.tz_localize(None) if ty.dt.tz else ty; son4 = pd.Series(ty.values).shift(-1).values      # 4s bar, sonraki 4s bar başlayınca kapanmıştır
    st, _ = lib.supertrend(y, 10, 2.0); L4 = MD.cizgi(y, MD.secim(h, '4s')); a4 = (y.c < L4).values; L1 = MD.cizgi(x, MD.secim(h, '1s')); a1 = (x.c < L1).values
    w = W['1H']; tw = pd.to_datetime(w.t_son); tw = (tw.dt.tz_localize(None) if tw.dt.tz else tw).dt.normalize(); aw = (w.c < MD.cizgi(w, MD.secim(h, '1H'))).values
    P = planlar(h, d); p = q0 / 4; cek, tic = 2., 2.; I = []; yapilan = set(); bek = []; kod = lambda n: (n, pl['t'])
    def isl(n, f, neden, i):
        if abs(n) > 1e-9: I.append((h, bas.iloc[i], n * p, f, neden))
    N = len(x); kapa = d.c.to_dict()
    for i in range(1, N):
        if bas.iloc[i] < B0: continue
        pl = next((q for q in reversed(P) if pd.Timestamp(gun[i]) > q['t']), None)
        if pl is None: continue
        o, hi, lo, c = x.o[i], x.h[i], x.l[i], x.c[i]; yeni = gun[i] != gun[i - 1]
        g4 = np.searchsorted(son4[:-1], np.datetime64(bas.iloc[i]), side='right') - 1; dun = pd.Timestamp(gun[i - 1]); mer = merdiven and pd.Timestamp(gun[i]) >= pd.Timestamp('2026-12-17')
        if yeni:                                                                         # dünkü kapanış kararları açılışta
            kc = kapa.get(dun)
            if kc is not None and dun >= P[0]['t']:
                if pl['stop'] and kc < pl['stop'] and cek > 0 and ('stop', pl['stop']) not in yapilan: yapilan.add(('stop', pl['stop'])); cek -= 1; isl(-1, o, 'çekirdek stop', i)
                if pl['sig'] and kc > pl['sig'] and tic < 2 and ('sig', pl['sig']) not in yapilan and not (pl['rej'] == 'risk-off' and dun >= pd.Timestamp('2026-12-12')) and not (mer and (a4[g4] or a1[i - 1])):
                    yapilan.add(('sig', pl['sig'])); n = (2 - tic) / 2; tic += n; isl(n, o, 'sigorta', i)
            if mer:
                k = np.flatnonzero(tw.values == np.datetime64(dun))
                if len(k) and aw[k[0]] and not aw[k[0] - 1]: isl(-(cek + tic), o, 'haftalık stop', i); cek = tic = 0
        if mer:
            tav = 1 if g4 > 0 and a4[g4] and not a4[g4 - 1] else 2 if a1[i - 1] else 4
            if cek + tic > tav + 1e-9: f = cek + tic - tav; s1 = min(tic, f); tic -= s1; cek -= f - s1; isl(-f, o, f'merdiven ≤{tav}', i)
        if pl['mod'] == 'Trend':
            if tic > 0 and g4 > 0 and st.iloc[g4] == -1 and st.iloc[g4 - 1] == 1: isl(-tic, o, 'trend izi', i); tic = 0
        elif pl['sat']:
            a, m = pl['sat']; n = min(1, tic)
            if n > 0 and kod('s1') not in yapilan and hi >= a and (asagi[i] or not teyit): yapilan.add(kod('s1')); tic -= n; isl(-n, c if teyit else max(o, a), 'satış 1', i)
            n = min(1, tic)
            if n > 0 and kod('s2') not in yapilan and hi >= m: yapilan.add(kod('s2')); tic -= n; isl(-n, max(o, m), 'satış 2', i)
        if pl['al'] and pl['rej'] != 'risk-off' and tic < 2 and not (mer and (a4[g4] or a1[i])):
            a, u = pl['al']; ic = lo <= u and c >= a - .15 * (u - a)
            if ic and kod('a1') not in yapilan and (yukari[i] or not teyit): yapilan.add(kod('a1')); n = (2 - tic) / 2; tic += n; isl(n, c if teyit else min(o, u), 'geri al', i)
            elif kod('a1') in yapilan and ic and kod('a2') not in yapilan and pl['mod'] != 'Savunma' and st.iloc[g4] == 1: yapilan.add(kod('a2')); n = 2 - tic; tic += n; isl(n, c, 'geri al tamam', i)
    return I, d, cek + tic


def olc(teyit=True, merdiven=True):
    R = []
    for pz in H:
        J = json.load(open(f'{K}/is/pozisyon_{pz}.json'))
        for h in H[pz]:
            ger = [z for z in J['islemler'] if z['hisse'] == h and z['zaman'] >= str(B0) and not (pz == 'abd' and (z['zaman'].startswith('2026-12-05') or z['zaman'] == '2026-11-12T09:40'))]   # geri alınıp yeniden girilenler
            q0 = J['son'][h] - sum(z['adet'] * (1 if z['islem'] == 'ALIŞ' else -1) for z in ger)
            if q0 <= 0: R.append((pz, h, 0, 0., 0., 0., [])); continue
            I, d, kal = yurut(h, pz, q0, teyit, merdiven); Pf, P0 = d.c.iloc[-1], d.c[d.index < B0].iloc[-1]
            R.append((pz, h, len(I), q0 * P0, q0 * (Pf - P0), sum(n * (Pf - f) - (1.5 if pz == 'abd' else .0015 * abs(n) * f) for _, _, n, f, _ in I), I))
    return R


if __name__ == '__main__':
    for te, me in ((True, True), (False, True), (True, False)):
        R = olc(te, me); print(f'\nteyit={te} merdiven={me}')
        for pz in H:
            r = [z for z in R if z[0] == pz]; v = sum(z[3] for z in r); k = sum(z[5] for z in r); print(pz, 'işlem', sum(z[2] for z in r), f'tut %{100 * sum(z[4] for z in r) / v:.1f} · planın eklediği {k:.0f} (%{100 * k / v:.1f}) ·', ', '.join(f'{z[1]} {z[2]}/{z[5]:.0f}' for z in r))
        if te and me and '-v' in sys.argv:
            for z in R:
                for q in z[6]: print(q[0], str(q[1])[:16], round(q[2], 1), round(q[3], 2), q[4])
