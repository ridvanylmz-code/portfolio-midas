"""Swing / gün içi sistem taraması (işlem bazlı, yalnız alış yönü, nakitten giriş). MCP'siz, 1s veri.

python3 teknik/kod/v25_swing.py [--klasor teknik/is/test] [--maliyet 0.10]

Kurallar 1s barlarda sırayla işlenir (ileriye bakma yok): sinyal bar kapanışında → giriş SONRAKİ barın açılışında;
stop/hedef emirleri bar içinde; aynı barda ikisi de değerse önce STOP varsayılır (kötümser).
Günlük göstergeler DÜNE kadarki veriden. Maliyet: işlem başına tek yön %maliyet (gidiş-dönüş 2×).
Şans kıyası: her hisse/sistem için aynı sayıda ve aynı süre dağılımında rastgele işlem (300 tekrar) → ortalama işlem getirisinin yüzdeliği.
Eğitim = ilk %60 zaman, test = son %40.
"""
import argparse, glob, os
import numpy as np
import pandas as pd

RNG = np.random.default_rng(11)


def rsi(s, n):
    d = s.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())


def hazirla(yol):
    d = pd.read_csv(yol); d['t'] = pd.to_datetime(d.t); d['gun'] = d.t.dt.normalize()
    g = d.groupby('gun').agg(O=('o', 'first'), H=('h', 'max'), L=('l', 'min'), C=('c', 'last'))
    tr = pd.concat([g.H - g.L, (g.H - g.C.shift()).abs(), (g.L - g.C.shift()).abs()], axis=1).max(axis=1)
    g['ATR'] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    for n in (21, 34, 89): g[f'E{n}'] = g.C.ewm(span=n, adjust=False).mean()
    g['SMA5'] = g.C.rolling(5).mean(); g['RSI2'] = rsi(g.C, 2)
    g['TREND'] = (g.C > g.E21) & (g.E21 > g.E34) & (g.E34 > g.E89)
    g['UST89'] = g.C > g.E89
    dun = g.shift(1).add_prefix('d_')             # dünkü değerler (gün içi kullanım)
    d = d.join(dun, on='gun')
    d['ilk'] = d.gun != d.gun.shift(1); d['son'] = d.gun != d.gun.shift(-1)
    # 1s göstergeler
    d['e21h'] = d.c.ewm(span=21, adjust=False).mean(); d['e5h'] = d.c.ewm(span=5, adjust=False).mean()
    d['rsi2h'] = rsi(d.c, 2); m, s = d.c.rolling(20).mean(), d.c.rolling(20).std()
    d['bbl'], d['bbm'] = m - 2 * s, m
    d['dch'] = d.h.rolling(20).max().shift(1); d['dcl'] = d.l.rolling(10).min().shift(1)
    return d.dropna(subset=['d_E89']).reset_index(drop=True), g


# ---------- sistemler: işlem listesi [(giriş_i, giriş_f, çıkış_i, çıkış_f)] ----------
def gunici_kirilim(d, ust_fn, stop_fn=None, filtre=None):
    """Gün içinde üst seviye kırılınca al (stop emri), stop seviyesi ya da gün kapanışında çık."""
    o, h, l, c = (d[x].to_numpy() for x in 'ohlc'); ilk = d.ilk.to_numpy(); son = d.son.to_numpy()
    T = []; i = 0; n = len(d)
    while i < n:
        if not ilk[i]: i += 1; continue
        j = i; U = ust_fn(d, i); S = stop_fn(d, i) if stop_fn else None
        if np.isnan(U) or (filtre is not None and not filtre(d, i)):
            while j < n and not (son[j]): j += 1
            i = j + 1; continue
        bas = i + 1 if ust_fn.__name__ == 'orb' else i   # ORB: ilk bar aralığı belirler, sonraki barlarda kırılım
        giris = None; k = bas
        while k < n:
            if giris is None:
                if h[k] >= U:
                    gf = max(o[k], U); giris = (k, gf)
                    if S is not None and l[k] <= S:   # aynı barda stop da değdi: kötümser (önce giriş, sonra stop)
                        T.append((k, gf, k, S)); break
            else:
                if S is not None and l[k] <= S: T.append((giris[0], giris[1], k, min(o[k], S))); break
            if son[k]:
                if giris is not None: T.append((giris[0], giris[1], k, c[k]))
                break
            k += 1
        while k < n and not son[k]: k += 1
        i = k + 1
    return T


def orb(d, i): return d.h.iat[i]
def orb_stop(d, i): return d.l.iat[i]
def williams(k):
    f = lambda d, i: d.o.iat[i] + k * (d.d_H.iat[i] - d.d_L.iat[i]); f.__name__ = 'williams'; return f
def dun_yuksek(d, i): return d.d_H.iat[i]


def gap_donus(d, esik=0.5):
    """Açılış dünkü dibin altında (boşlukla düşüş, en az esik·ATR) → açılışta al, gün kapanışında sat."""
    T = []; o, c = d.o.to_numpy(), d.c.to_numpy(); son = d.son.to_numpy()
    for i in np.where(d.ilk.to_numpy())[0]:
        if o[i] < d.d_L.iat[i] and (d.d_C.iat[i] - o[i]) >= esik * d.d_ATR.iat[i]:
            k = i
            while not son[k]: k += 1
            T.append((i, o[i], k, c[k]))
    return T


def gece(d):
    """Gün kapanışında al, ertesi açılışta sat (gece taşıma)."""
    son = np.where(d.son.to_numpy())[0]; c, o = d.c.to_numpy(), d.o.to_numpy()
    return [(k, c[k], k + 1, o[k + 1]) for k in son if k + 1 < len(d)]


def sinyal_cikis(d, giris_sinyali, cikis_sinyali, stop_atr=None, hedef_atr=None, max_bar=35):
    """Bar kapanışında sinyal → sonraki açılışta giriş; çıkış: çıkış sinyali (sonraki açılış), stop/hedef (bar içi), süre."""
    o, h, l, c = (d[x].to_numpy() for x in 'ohlc'); atr = d.d_ATR.to_numpy(); n = len(d)
    gs = giris_sinyali(d); cs = cikis_sinyali(d) if cikis_sinyali else np.zeros(n, bool)
    T = []; i = 0
    while i < n - 1:
        if not gs[i]: i += 1; continue
        e = i + 1; gf = o[e]; S = gf - stop_atr * atr[e] if stop_atr else -np.inf; H = gf + hedef_atr * atr[e] if hedef_atr else np.inf
        k = e; cik = None
        while k < n:
            if l[k] <= S: cik = (k, min(o[k], S)) if k > e else (k, S); break
            if h[k] >= H: cik = (k, max(o[k], H) if k > e else H); break
            if cs[k] and k + 1 < n: cik = (k + 1, o[k + 1]); break
            if k - e >= max_bar: cik = (k, c[k]); break
            k += 1
        if cik is None: break
        T.append((e, gf, cik[0], cik[1])); i = cik[0] + 1
    return T


SISTEMLER = {
    # --- gün içi ---
    'ORB (ilk saat kırılımı, stop ilk saat dibi)': lambda d: gunici_kirilim(d, orb, orb_stop),
    'ORB + günlük trend (kapanış>EMA89)': lambda d: gunici_kirilim(d, orb, orb_stop, lambda d, i: bool(d.d_UST89.iat[i])),
    'Williams kırılım k=0,5 (gün kapanışı çıkış)': lambda d: gunici_kirilim(d, williams(0.5)),
    'Williams kırılım k=0,5 + trend': lambda d: gunici_kirilim(d, williams(0.5), None, lambda d, i: bool(d.d_UST89.iat[i])),
    'Williams kırılım k=0,3 + trend': lambda d: gunici_kirilim(d, williams(0.3), None, lambda d, i: bool(d.d_UST89.iat[i])),
    'Dünün yükseği kırılımı (gün içi)': lambda d: gunici_kirilim(d, dun_yuksek),
    'Boşlukla düşüş dönüşü (gap ≥0,5 ATR)': lambda d: gap_donus(d, 0.5),
    'Gece taşıma (kapanışta al, açılışta sat)': gece,
    # --- swing (1s barlarla) ---
    'RSI2 dip (günlük <10, trend üstü) → SMA5 üstü çıkış': lambda d: sinyal_cikis(
        d, lambda d: (d.son & (rsi_gun(d) < 10) & (d.c > d.d_E89)).to_numpy(), lambda d: (d.son & (d.c > sma5_gun(d))).to_numpy(), max_bar=70),
    '1s RSI2<5 + günlük trend → 1s EMA5 üstü çıkış': lambda d: sinyal_cikis(
        d, lambda d: ((d.rsi2h < 5) & d.d_TREND.astype(bool)).to_numpy(), lambda d: (d.c > d.e5h).to_numpy(), stop_atr=1.0, max_bar=21),
    '1s RSI2<5 (filtresiz) → EMA5 üstü': lambda d: sinyal_cikis(
        d, lambda d: (d.rsi2h < 5).to_numpy(), lambda d: (d.c > d.e5h).to_numpy(), stop_atr=1.0, max_bar=21),
    'Trendde 1s EMA21 geri çekilmesi (hedef 1 ATR, stop 0,7 ATR)': lambda d: sinyal_cikis(
        d, lambda d: (d.d_TREND.astype(bool) & (d.l <= d.e21h) & (d.c > d.e21h)).to_numpy(), None, stop_atr=0.7, hedef_atr=1.0, max_bar=21),
    'Bollinger 1s alt bant dönüşü → orta bant': lambda d: sinyal_cikis(
        d, lambda d: ((d.c.shift(1) < d.bbl.shift(1)) & (d.c > d.bbl)).to_numpy(), lambda d: (d.c > d.bbm).to_numpy(), stop_atr=1.0, max_bar=21),
    'Donchian 1s 20 bar kırılımı → 10 bar dibi': lambda d: sinyal_cikis(
        d, lambda d: (d.c > d.dch).to_numpy(), lambda d: (d.c < d.dcl).to_numpy(), max_bar=70),
}


def rsi_gun(d):
    """O günün kapanışıyla günlük RSI2 (yalnız gün sonu barında kullanılır; kapanışta bilinir)."""
    return d._rsi2


def sma5_gun(d): return d._sma5


def ek_gunluk(d, g):
    """Gün sonu barı için o günün kapanışıyla günlük RSI2 ve SMA5 (kapanışta bilinen değerler)."""
    m = g[['RSI2', 'SMA5']]; x = d.join(m, on='gun')
    d['_rsi2'] = x.RSI2.to_numpy(); d['_sma5'] = x.SMA5.to_numpy()
    return d


def olc(T, c, maliyet):
    if not T: return None
    T = np.array(T, float)
    r = T[:, 3] / T[:, 1] - 1 - 2 * maliyet
    return r, (T[:, 2] - T[:, 0]).astype(int), T[:, 0].astype(int)


def sans(sure, n_bar, c, o, maliyet, tekrar=300):
    """Aynı sayıda/süre dağılımında rastgele işlemler: giriş bar açılışı, çıkış süre sonu kapanışı."""
    out = np.empty(tekrar)
    for t in range(tekrar):
        s = RNG.choice(sure, len(sure)); bas = RNG.integers(0, n_bar - s.max() - 2, len(s))
        out[t] = np.mean(c[bas + s] / o[bas] - 1 - 2 * maliyet)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--klasor', default='teknik/is/test'); ap.add_argument('--maliyet', type=float, default=0.10)
    a = ap.parse_args(); M = a.maliyet / 100
    satir = []
    for p in sorted(glob.glob(f'{a.klasor}/*_1h.csv')):
        hs = os.path.basename(p).split('_')[0]
        d, g = hazirla(p); d = ek_gunluk(d, g)
        o, c = d.o.to_numpy(), d.c.to_numpy(); n = len(d); b = int(n * 0.6); yil = d.gun.nunique() / 252
        for ad, f in SISTEMLER.items():
            x = olc(f(d), c, M)
            if x is None: continue
            r, sure, gi = x
            for don, m in (('egitim', gi < b), ('test', gi >= b)):
                if m.sum() < 5: continue
                rr = r[m]; ss = np.maximum(sure[m], 0)
                lo, hi = (0, b) if don == 'egitim' else (b, n)
                sh = sans(ss, hi - lo, c[lo:hi], o[lo:hi], M)
                satir.append(dict(sistem=ad, hisse=hs, donem=don, n=len(rr), yil_islem=len(rr) / (yil * (0.6 if don == 'egitim' else 0.4)),
                                  isabet=(rr > 0).mean(), ort=100 * rr.mean(), pf=rr[rr > 0].sum() / max(1e-9, -rr[rr < 0].sum()),
                                  toplam=100 * (np.prod(1 + rr) - 1), sans_ort=100 * sh.mean(), yuzdelik=(sh < rr.mean()).mean()))
    t = pd.DataFrame(satir); t.to_csv(f'{a.klasor}/swing_sonuc_{a.maliyet}.csv', index=False)
    o = t.groupby(['sistem', 'donem']).agg(islem_yil=('yil_islem', 'mean'), isabet=('isabet', 'mean'), ort=('ort', 'mean'),
                                           sans=('sans_ort', 'mean'), pf=('pf', 'median'), yuzdelik=('yuzdelik', 'mean'),
                                           iyi=('yuzdelik', lambda x: int((x > 0.5).sum())), n=('hisse', 'count')).unstack()
    o.columns = [f'{x}_{y[:2]}' for x, y in o.columns]
    kol = ['islem_yil_te', 'isabet_eg', 'ort_eg', 'sans_eg', 'yuzdelik_eg', 'iyi_eg', 'isabet_te', 'ort_te', 'sans_te', 'pf_te', 'yuzdelik_te', 'iyi_te']
    pd.set_option('display.width', 260); pd.set_option('display.max_colwidth', 60)
    print(f'maliyet tek yön %{a.maliyet} · ort = işlem başına net % · sans = aynı süreli rastgele işlem ort % · yüzdelik = sistemin şans dağılımındaki yeri (0,5 = şans; >0,95 iyi) · iyi = yüzdelik>0,5 olan hisse sayısı')
    print(o[kol].sort_values('yuzdelik_eg', ascending=False).round(2).to_string())


if __name__ == '__main__':
    main()
