"""Stop merdiveni (v2.7, kullanıcı kararıyla 17.12.2026'dan bağlayıcı; araştırma: v27_stop_test.py, v27_merdiven.py).

Her hissede 4 periyot çıkış çizgisi; tetik = o periyodun bar KAPANIŞI çizginin altında (fitil sayılmaz).
  15 dk → yalnız UYARI (satış yok; Pine alarmı)
  1 s   → elde en fazla 2 porsiyon (4 üzerinden)
  4 s   → elde en fazla 1 porsiyon  · analizde hissenin EN ÜSTÜNDE "SAT"
  1 H   → tamamen çık (cuma kapanışı) · analizde hissenin EN ÜSTÜNDE "SAT — TAMAMEN ÇIK"; geri giriş yalnız haftalık kapanış çizgi üstüne dönünce
Satışlar birikimli ve bir kez; çekirdek stop (KRİTİK destek) ayrıca geçerli, hangisi önce gelirse.

Veri: teknik/is/data/<SYM>_<tf>.pkl (haftalik.py veri). 1s: <SYM>_1h.pkl · 4s: BIST <SYM>_4h.pkl, ABD 1s'ten (09:30–13:30, 13:30–16:00)
· 1H: lib.load günlüğünden haftalık (yalnız kapanmış hafta).
`python3 teknik/kod/merdiven.py pine` → Pine kaynağı (teknik/is/merdiven.pine)."""
import os, sys
import numpy as np, pandas as pd

VARSAYILAN = {'15dk': 'EMA200', '1s': 'EMA89', '4s': 'Dip kırılımı n10', '1H': 'EMA10'}
SECIM = {   # v27_stop_test: şans testi (p ≤ 0,10) + iki dönem geçenler; diğerleri varsayılan
    'RKLB': {'15dk': 'Dip kırılımı n20', '4s': 'EMA89'},
    'CRWV': {'4s': 'Chandelier 22·2'},
    'SGML': {'15dk': 'EMA200', '1s': 'Dip kırılımı n10', '4s': 'Chandelier 22·2'},
    'WYFI': {'1s': 'EMA50'},
    'UAMY': {'15dk': 'EMA200', '1s': 'EMA89', '4s': 'Chandelier 22·5', '1H': 'EMA40'},
    'BIENY': {'4s': 'Dip kırılımı n10'},
    'SASA': {'4s': 'Dip kırılımı n10', '1H': 'Kijun 26'},
    'SMRTG': {'4s': 'Dip kırılımı n10', '1H': 'EMA10'},
    'MIATK': {'4s': 'EMA50', '1H': 'EMA10'},
    'THYAO': {'4s': 'EMA89'},
}
KALAN = {'1s': 2, '4s': 1, '1H': 0}
YURURLUK = '2026-12-17'   # 4s ve haftalık: bu tarihten önce kapanışla kırılmış (ve o günden beri altında kalan) stop emir düşürmez (kullanıcı kararı 17.12.2026);
                          # çizgi üstüne kapanıp yeniden altına kapanırsa (yeni kırılım) geçerli olur          # tetikte elde kalacak en fazla porsiyon
# Tam gün kapalı hafta içi günler (yarım günler hariç). Haftalık kapanış buna göre belirlenir; her yıl sonunda güncelle.
TATIL = {
    'abd': {'2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05',
            '2027-09-06', '2027-11-25', '2027-12-24'},
    # Yarım günler (işlem var): 08.03 Ramazan arifesi, 28.10. 01.05, 15.05 (Kurban arifesi) ve 16.05 hafta sonu.
    'bist': {'2027-01-01', '2027-03-09', '2027-03-10', '2027-03-11', '2027-04-23', '2027-05-17', '2027-05-18', '2027-05-19',
             '2027-07-15', '2027-08-30', '2027-10-29'},
}
TF_AD = {'15dk': '15 dk', '1s': '1 saat', '4s': '4 saat', '1H': 'haftalık'}


def secim(h, tf): return SECIM.get(h, {}).get(tf, VARSAYILAN[tf])


def _atr(d, n=14):
    pc = d.c.shift(); tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def cizgi(d, ad):
    """d: o,h,l,c (sıralı). Yöntem adından çizgi serisi."""
    if ad.startswith('EMA'): return d.c.ewm(span=int(ad[3:]), adjust=False).mean()
    if ad.startswith('Chandelier'): return d.h.rolling(22).max() - float(ad.split('·')[1]) * _atr(d)
    if ad.startswith('Dip kırılımı'):
        n = int(ad.split('n')[-1]); l = d.l; pv = l == l.rolling(2 * n + 1, center=True).min()
        return l.where(pv).shift(n).ffill()
    if ad.startswith('Kijun'): return (d.h.rolling(26).max() + d.l.rolling(26).min()) / 2
    raise ValueError(ad)


def _pkl(P, sym, tf):
    f = os.path.join(P, f'{sym}_{tf}.pkl')
    if not os.path.exists(f): return None
    d = pd.read_pickle(f); d = d.rename(columns={'dt': 't'})
    return d[['t', 'o', 'h', 'l', 'c']].sort_values('t').reset_index(drop=True)


def _agg(d, key):
    return d.groupby(key, sort=True).agg(t=('t', 'first'), o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'), t_son=('t', 'last')).reset_index(drop=True)


def hafta_kapandi(son, bist):
    """Son bar haftanın son işlem günü mü? Cuma, ya da cumaya kadar kalan bütün günler borsa tatili.
    Takvimde olmayan eksik gün tatil sayılmaz: eksik veriyle haftalık stop tetiklenmez."""
    d = pd.Timestamp(son).date()
    tatil = TATIL['bist' if bist else 'abd']
    return all(str(d + pd.Timedelta(days=i)) in tatil for i in range(1, 5 - d.weekday()))


def seriler(sym, bist, P=None):
    P = P or os.environ.get('TA_DATA', 'data/')
    V = {}
    h1 = _pkl(P, sym, '1h')
    if h1 is not None: V['1s'] = h1
    if bist: V['4s'] = _pkl(P, sym, '4h')
    elif h1 is not None:
        seg = (h1.t.dt.hour * 60 + h1.t.dt.minute >= 13 * 60 + 30).astype(int); V['4s'] = _agg(h1, [h1.t.dt.date, seg])
    g = _pkl(P, sym, '1D')
    if g is None and h1 is not None: g = _agg(h1, h1.t.dt.date)
    if g is not None:
        w = _agg(g, g.t.dt.tz_localize(None).dt.to_period('W-FRI') if g.t.dt.tz is not None else g.t.dt.to_period('W-FRI'))
        if not hafta_kapandi(g.t.iat[-1], bist): w = w.iloc[:-1]            # yalnız kapanmış haftalar (cuma ya da tatil haftasında son işlem günü)
        V['1H'] = w
    return {k: v for k, v in V.items() if v is not None and len(v) > 30}


def durum(sym, bist, P=None):
    """Her periyot: yöntem, seviye, son kapanış, altında mı, kaç bardır, yeni mi (son barda kırıldı)."""
    out = {}
    for tf, d in seriler(sym, bist, P).items():
        ad = secim(sym, tf); L = cizgi(d, ad); alt = (d.c < L) & L.notna()
        kac = int(alt[::-1].cumprod().sum())
        kir = np.where(alt & ~alt.shift(1, fill_value=False))[0]
        ts = d['t_son'] if 't_son' in d else d.t
        kir_tarih = str(ts.iat[kir[-1]])[:10] if len(kir) and alt.iat[-1] else None
        gecerli = bool(alt.iat[-1]) and (tf not in ('4s', '1H') or (kir_tarih or '') >= YURURLUK)
        out[tf] = dict(gecerli=gecerli, kirilim_kapanis=kir_tarih, yontem=ad, seviye=round(float(L.iat[-1]), 4), kapanis=float(d.c.iat[-1]), alti=bool(alt.iat[-1]), kac_bar=kac,
                       yeni=kac == 1, bar=str(d.t.iat[-1])[:16], kirilim_fiyat=float(d.c.iat[kir[-1]]) if len(kir) and alt.iat[-1] else None,
                       kirilim_bar=str(d.t.iat[kir[-1]])[:10] if len(kir) and alt.iat[-1] else None)
    return out


def emirler(sym, M):
    """Merdiven emirleri (haftalik.py oneri sonrası en üste eklenir; tip stop = tetiklenmiş, uyari = seviye satırı, merdiven=True). En ağır tetik en üstte; tetiklenmeyenler seviye satırı."""
    E, ust = [], None
    if M.get('1H', {}).get('gecerli'):
        x = M['1H']; ust = 'SAT — TAMAMEN ÇIK (haftalık stop)'
        ne = 'bu hafta kırıldı' if x['yeni'] else f"{x['kac_bar']} haftadır altında (kırılım {x['kirilim_bar']}, {x['kirilim_fiyat']:.4g})"
        E.append(dict(tip='stop', merdiven=True, kalan=0, emir='SAT — TAMAMEN ÇIK (haftalık stop)', fiyat=x['seviye'],
                      kaynak=f"Haftalık {x['yontem']} {x['seviye']:.4g}", kosul=f"Haftalık kapanış {x['kapanis']:.4g} çizginin altında; {ne}. Geri giriş yalnız haftalık kapanış çizgi üstüne dönünce"))
    elif M.get('4s', {}).get('gecerli'):
        x = M['4s']; ust = 'SAT — elde en fazla 1 porsiyon kalsın (4 saatlik stop)'
        E.append(dict(tip='stop', merdiven=True, kalan=1, emir='SAT — elde en fazla 1 porsiyon (4s stop)', fiyat=x['seviye'],
                      kaynak=f"4s {x['yontem']} {x['seviye']:.4g}", kosul=f"4s kapanış {x['kapanis']:.4g} çizginin altında ({x['kac_bar']} bar). Geri alım 4s kapanış çizgi üstüne dönmeden yok"))
    for tf in ('1s', '4s', '1H'):
        x = M.get(tf)
        if not x or (ust and tf in ('4s', '1H') and x['gecerli']) or (ust and 'haftalık' in ust): continue
        if tf in ('4s', '1H') and x['alti'] and not x['gecerli']:
            E.append(dict(tip='uyari', merdiven=True, seviye=True, kalan=0, emir=f"Merdiven {TF_AD[tf]}: ESKİ kırılım (yürürlük öncesi) — emirler düşmez",
                          fiyat=x['seviye'], kaynak=f"{TF_AD[tf]} {x['yontem']} {x['seviye']:.4g}",
                          kosul=f"{x['kac_bar']} {'haftadır' if tf == '1H' else 'bardır'} altında (kırılım {x['kirilim_kapanis']}, {x['kirilim_fiyat']:.4g}). " +
                                ("Cuma kapanışı çizgi üstüne çıkıp sonra yeniden altına kapanırsa → TAMAMEN ÇIK" if tf == '1H' else "4s kapanış çizgi üstüne çıkıp sonra yeniden altına kapanırsa → SAT, elde en fazla 1 porsiyon")))
            continue
        if tf == '1s' and x['alti'] and not ust:
            E.append(dict(tip='stop', merdiven=True, kalan=2, emir='Sat — elde en fazla 2 porsiyon (1s stop)', fiyat=x['seviye'], kaynak=f"1s {x['yontem']} {x['seviye']:.4g}",
                          kosul=f"Son 1s kapanış {x['kapanis']:.4g} çizginin altında; geri alım 1s kapanış çizgi üstüne dönünce ve salınım teyidiyle"))
            continue
        E.append(dict(tip='uyari', merdiven=True, seviye=True, kalan=KALAN[tf], emir=f"Merdiven {TF_AD[tf]}: kapanış altı → elde en fazla {KALAN[tf]} porsiyon" if KALAN[tf] else 'Merdiven haftalık: cuma kapanışı altı → tamamen çık',
                      fiyat=x['seviye'], kaynak=f"{TF_AD[tf]} {x['yontem']}", kosul='Çizgi hareketli; güncel değer Pine "Claude Stop Merdiveni"nde'))
    E.append(dict(tip='not', merdiven=True, seviye=True, kalan=None, emir='Merdiven 15 dk', fiyat=None, metin=f"Yalnız uyarı ({secim(sym, '15dk')})", kaynak='Pine', kosul='Satış yok; dikkat'))
    for e in E: e.setdefault('metin', f"{e['fiyat']:.4g}" if e['fiyat'] else ''); e['adet'] = None
    return ust, E


# ---------------------------------------------------------------- Pine
KOD = {'EMA': 0, 'Chandelier': 1, 'Dip kırılımı': 2, 'Kijun': 3}


def _kod(ad):
    for k, v in KOD.items():
        if ad.startswith(k):
            p = int(ad[3:]) if v == 0 else (int(ad.split('n')[-1]) if v == 2 else 22)
            m = float(ad.split('·')[1]) if v == 1 else 0.0
            return v, p, m
    raise ValueError(ad)


def pine():
    hs = list(SECIM)
    sat = []
    for tf, ek in (('15dk', 'a'), ('1s', 'b'), ('4s', 'c'), ('1H', 'd')):
        for i, par in enumerate(('k', 'p', 'm')):
            f = (lambda v: f'{v:.1f}') if par == 'm' else str
            sat.append(f"{par}{ek} = switch syminfo.ticker")
            sat += [f'    "{h}" => {f(_kod(secim(h, tf))[i])}' for h in hs if secim(h, tf) != VARSAYILAN[tf]]
            sat.append(f"    => {f(_kod(VARSAYILAN[tf])[i])}")
    return f'''//@version=6
// Claude Stop Merdiveni (v2.7) — teknik/kod/merdiven.py pine ile üretilir; elle düzenleme.
// Tetik = periyodun bar KAPANIŞI çizginin altında. 15dk: yalnız uyarı · 1s: elde en fazla 2 porsiyon · 4s: en fazla 1 · Haftalık: tamamen çık.
indicator("Claude Stop Merdiveni", overlay = true, max_labels_count = 100)
{chr(10).join(sat)}
f_cizgi(k, p, m) =>
    e = ta.ema(close, math.max(p, 1))
    ch = ta.highest(high, 22) - m * ta.atr(14)
    pl = ta.pivotlow(low, math.max(p, 1), math.max(p, 1))
    dp = ta.valuewhen(not na(pl), pl, 0)
    kj = (ta.highest(high, 26) + ta.lowest(low, 26)) / 2
    k == 0 ? e : k == 1 ? ch : k == 2 ? dp : kj
// kapanmış bar değerleri (yeniden çizmez): [çizgi, kapanış, önceki çizgi, önceki kapanış, bar zamanı]
f_paket(k, p, m) =>
    l = f_cizgi(k, p, m)
    [l[1], close[1], l[2], close[2], time[1]]
f_htf(tf, k, p, m) =>
    request.security(syminfo.tickerid, tf, f_paket(k, p, m), lookahead = barmerge.lookahead_on)
[la, ca, la2, ca2, ta_] = f_htf("15", ka, pa, ma)
[lb, cb, lb2, cb2, tb] = f_htf("60", kb, pb, mb)
[lc, cc, lc2, cc2, tc] = f_htf("240", kc, pc, mc)
[ld, cd, ld2, cd2, td] = f_htf("W", kd, pd, md)
goster15 = input.bool(true, "15 dk çizgisi")
plot(goster15 ? la : na, "15dk (uyarı)", color.new(color.gray, 30), 1, plot.style_stepline)
plot(lb, "1s (→2 porsiyon)", color.new(color.orange, 0), 1, plot.style_stepline)
plot(lc, "4s (→1 porsiyon)", color.new(color.red, 0), 2, plot.style_stepline)
plot(ld, "Haftalık (→hepsi)", color.new(color.maroon, 0), 3, plot.style_stepline)
kir(c, l, c2, l2) => c < l and not (c2 < l2)
varip float s15 = na
varip float s1 = na
varip float s4 = na
varip float sw = na
f_al(kirildi, t, sent, msg) =>
    yeni = kirildi and t != sent
    if yeni and barstate.isrealtime
        alert(syminfo.ticker + " — " + msg, alert.freq_all)
    yeni ? t : sent
s15 := f_al(kir(ca, la, ca2, la2), ta_, s15, "15 dk stop UYARI (satış yok): kapanış " + str.tostring(ca) + " < " + str.tostring(la, format.mintick))
s1 := f_al(kir(cb, lb, cb2, lb2), tb, s1, "1 saat stop: SAT, elde en fazla 2 porsiyon. Kapanış " + str.tostring(cb) + " < " + str.tostring(lb, format.mintick))
s4 := f_al(kir(cc, lc, cc2, lc2), tc, s4, "4 saat stop: SAT, elde en fazla 1 porsiyon. Kapanış " + str.tostring(cc) + " < " + str.tostring(lc, format.mintick))
sw := f_al(kir(cd, ld, cd2, ld2), td, sw, "HAFTALIK STOP: TAMAMEN ÇIK. Cuma kapanışı " + str.tostring(cd) + " < " + str.tostring(ld, format.mintick))
plotshape(ta.change(tc) != 0 and kir(cc, lc, cc2, lc2), "4s kırılım", shape.triangledown, location.abovebar, color.red, text = "4s SAT", size = size.tiny)
plotshape(ta.change(td) != 0 and kir(cd, ld, cd2, ld2), "Haftalık kırılım", shape.xcross, location.abovebar, color.maroon, text = "HAFTALIK ÇIK", size = size.small)
var table tb_ = table.new(position.top_right, 4, 5, bgcolor = color.new(color.black, 85), border_width = 1)
f_sat(r, ad, l, c, eylem) =>
    alti = c < l
    table.cell(tb_, 0, r, ad, text_size = size.small)
    table.cell(tb_, 1, r, str.tostring(l, format.mintick), text_size = size.small)
    table.cell(tb_, 2, r, alti ? "ALTINDA" : "üstünde", text_color = alti ? color.red : color.green, text_size = size.small)
    table.cell(tb_, 3, r, alti ? eylem : "—", text_size = size.small)
if barstate.islast
    table.cell(tb_, 0, 0, "Merdiven", text_size = size.small)
    table.cell(tb_, 1, 0, "Seviye", text_size = size.small)
    table.cell(tb_, 2, 0, "Son kapanış", text_size = size.small)
    table.cell(tb_, 3, 0, "Eylem", text_size = size.small)
    f_sat(1, "15 dk", la, ca, "uyarı")
    f_sat(2, "1 saat", lb, cb, "≤2 porsiyon")
    f_sat(3, "4 saat", lc, cc, "SAT ≤1 porsiyon")
    f_sat(4, "Haftalık", ld, cd, "TAMAMEN ÇIK")
'''


if __name__ == '__main__':
    if sys.argv[1:2] == ['pine']:
        yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'is', 'merdiven.pine')
        os.makedirs(os.path.dirname(yol), exist_ok=True); open(yol, 'w').write(pine()); print(yol)
