"""Karne (27.12.2026, kullanıcı kararı; bölge isabetinin yerine): masraf sonrası kazanç ve rastgele çizgiyle fark.

Birim emirdir (veri/emirler.csv: analiz,ref,hisse,yon,fiyat,hedef,stop,kayit). `kayit`: canli = plan yayınlanırken yazıldı;
geri = 27.12.2026'da eski bölgelerden aynı kuralla (cizgi.py) türetildi, yalnız geçmiş fikri verir.
  al : çizgiye limit alış → `hedef`te (satış çizgisi) sat.   sat: çizgide sat → `hedef`te (alış çizgisi) geri al.
  Emir aynı hissenin sonraki analizine kadar, en çok 5 işlem günü geçerli. Hedef yoksa 1,5 ATR. Dolduğu gün hedef sayılmaz.
  Stop günlük kapanışla, işlem ertesi açılışta (al: çekirdek stop, sat: sigorta). En geç 10 işlem günü sonra kapanışta kapanır.
  Net: gidiş-dönüş MALIYET düşülür. Dolmayan emir 0. Süresi dolmamış emir ve açık işlem sayılmaz.
Kıyas: aynı gün, aynı yön, hedefi ve stopuyla birlikte iki yana eşit kaydırılmış (en çok 1 ATR; fiyatı geçmeyecek kadar) 8 rastgele çizgi. Güven aralığı takvim haftası bloklarıyla.
Karar yalnız ≥12 hafta, aralık sıfırın dışında ve iki yarıda aynı işaret varsa verilir.
"""
import os
import numpy as np, pandas as pd
import puan as PU

MALIYET, GECERLI, AZAMI, SAHTE, EN_AZ_HAFTA = 0.30, 5, 10, 8, 12
SUTUN = ['analiz', 'ref', 'hisse', 'yon', 'fiyat', 'hedef', 'stop', 'kayit']


def emir_satirlari(T, ref, h, sat, al, sigorta, stop, kayit='canli'):
    """Bir hissenin planındaki çizgiler → emirler.csv satırları."""
    out = []
    if al: out.append(dict(analiz=T, ref=ref, hisse=h, yon='al', fiyat=al, hedef=sat, stop=stop, kayit=kayit))
    if sat: out.append(dict(analiz=T, ref=ref, hisse=h, yon='sat', fiyat=sat, hedef=al, stop=sigorta, kayit=kayit))
    return out


def yaz(dosya, yeni, T, H):
    """Aynı analiz tarihi + hisseler yeniden yayınlanırsa eski satırların yerine geçer."""
    E = pd.read_csv(dosya) if os.path.exists(dosya) else pd.DataFrame(columns=SUTUN)
    E = E[~((E.analiz == T) & E.hisse.isin(H))]; Y = pd.DataFrame(yeni, columns=SUTUN)
    (pd.concat([E, Y]) if len(E) else Y).to_csv(dosya, index=False)


def islem(o, h, l, c, r, son_gun, y, L, hedef, stop):
    """→ ('dolmadi'|'bekliyor'|'acik', None, None) ya da ('bitti', net %, dolum günü). y: +1 al, −1 sat. son_gun: emrin geçerli olduğu son bar."""
    n = len(c) - 1; f = next((i for i in range(r + 1, min(son_gun, n) + 1) if (l[i] <= L if y > 0 else h[i] >= L)), None)
    if f is None: return ('dolmadi' if son_gun <= n else 'bekliyor'), None, None
    g = min(o[f], L) if y > 0 else max(o[f], L); x = None
    for i in range(f, min(f + AZAMI, n) + 1):
        if i > f:
            if y * (o[i] - hedef) >= 0: x = o[i]; break
            if (h[i] >= hedef) if y > 0 else (l[i] <= hedef): x = hedef; break
        if stop is not None and y * (c[i] - stop) < 0:
            if i == n: return 'acik', None, f
            x = o[i + 1]; break
    if x is None:
        if f + AZAMI > n: return 'acik', None, f
        x = c[f + AZAMI]
    return 'bitti', 100 * y * (x - g) / g - MALIYET, f


def karne(E, klasor):
    """emirler → her gerçek ve sahte çizgi için bir satır."""
    out = []
    for hs, e in E.groupby('hisse'):
        d = PU.yukle(klasor, hs); o, h, l, c, at = [d[k].values for k in ('o', 'h', 'l', 'c', 'atr')]
        e = e.assign(r=[PU.ref_index(d, x) for x in e.ref]); R = sorted(set(e.r))
        for z in e.itertuples():
            r, A, y = z.r, at[z.r], 1 if z.yon == 'al' else -1
            uzak = y * (c[r] - z.fiyat) / A
            if uzak <= 0: continue                                   # çizgi fiyatın yanlış tarafında: emir değil
            sonraki = next((x for x in R if x > r), 10 ** 9); son = min(r + GECERLI, sonraki)
            hd = z.hedef if pd.notna(z.hedef) else z.fiyat + y * 1.5 * A; st = z.stop if pd.notna(z.stop) else None
            rng = np.random.default_rng([r, int(1000 * z.fiyat), y + 1]); K = [0.0]
            tavan = min(1.0, uzak - .05) if uzak > .1 else uzak / 2       # çift yönlü ve simetrik: rastgele çizgi ortalamada daha uzak olmasın
            for q in rng.uniform(.35 * tavan, tavan, SAHTE // 2): K += [q, -q]
            for j, s in enumerate(K):
                k = -y * s * A
                dr, net, f = islem(o, h, l, c, r, son, y, z.fiyat + k, hd + k, None if st is None else st + k)
                out.append((j == 0, hs, z.ref, z.yon, z.kayit, dr, net, d.d[f] if f is not None else None))
    return pd.DataFrame(out, columns=['gercek', 'hisse', 'ref', 'yon', 'kayit', 'durum', 'net', 'gun'])


def _fark(x):
    a, b = x[x.gercek], x[~x.gercek]
    return a.net.mean() - b.net.mean() if len(a) and len(b) else np.nan


def ozet(X, B=2000):
    """Sayılar + karar. Emir başı net: dolmayan emir 0."""
    G = X[X.gercek]; S = X[X.durum.isin(['bitti', 'dolmadi'])]; S = S.assign(net=S.net.astype(float).fillna(0.0), w=pd.to_datetime(S.ref).dt.to_period('W').astype(str))
    a = S[S.gercek]; d = a[a.durum == 'bitti']; r = dict(emir=len(a), dolan=len(d), bekleyen=int(G.durum.isin(['bekliyor', 'acik']).sum()), hafta=S.w.nunique())
    if len(d) < 10: return dict(r, karar='örnek az')
    W = sorted(S.w.unique()); t = lambda x: x.groupby('w').net.agg(['sum', 'count']).reindex(W).fillna(0).values
    ga, gb = t(a), t(S[~S.gercek]); i = np.random.default_rng(0).integers(0, len(W), (B, len(W)))
    bf = ga[i, 0].sum(1) / np.maximum(1, ga[i, 1].sum(1)) - gb[i, 0].sum(1) / np.maximum(1, gb[i, 1].sum(1))
    f = _fark(S); alt, ust = np.quantile(bf, [.025, .975]); yari = [_fark(S[S.w.isin(q)]) for q in (W[:len(W) // 2], W[len(W) // 2:])]
    kesin = r['hafta'] >= EN_AZ_HAFTA and (alt > 0 or ust < 0) and all(np.sign(q) == np.sign(f) for q in yari)
    return dict(r, kazanan=100 * (d.net > 0).mean(), islem=d.net.mean(), medyan=d.net.median(), gunluk=d.groupby('gun').net.mean().mean(), emir_basi=a.net.mean(),
                rastgele=S[~S.gercek].net.mean(), fark=f, alt=alt, ust=ust, karar=('rastgeleden iyi' if f > 0 else 'rastgeleden kötü') if kesin else 'karar için az veri')


def satir(X, ad):
    z = ozet(X); y = lambda v: f'{v:+.2f}'.replace('.', ','); bek = f" · bekleyen {z['bekleyen']}" if z['bekleyen'] else ''
    if 'fark' not in z: return f"{ad}: {z['karar']} (emir {z['emir']}, dolan {z['dolan']}{bek})"
    return (f"{ad}: emir {z['emir']} · dolan {z['dolan']}{bek} · kazanan %{z['kazanan']:.0f} · işlem başı net %{y(z['islem'])} (medyan {y(z['medyan'])}, gün ağırlıklı {y(z['gunluk'])}) · "
            f"emir başı %{y(z['emir_basi'])}, rastgele %{y(z['rastgele'])} → fark {y(z['fark'])} puan [{y(z['alt'])}; {y(z['ust'])}] → {z['karar']} ({z['hafta']} hafta)")


def rapor(E, klasor):
    X = karne(E, klasor); out = [f"Masraf sonrası (gidiş-dönüş %{MALIYET:.2f}".replace('.', ',') + '), rastgele çizgiyle kıyas']
    for k, ad in (('canli', 'Canlı emirler'), ('geri', 'Geriye dönük (eski bölgelerden türetildi)')):
        x = X[X.kayit == k]
        if not len(x): out.append(f'{ad}: henüz yok'); continue
        out += [satir(x, ad), '  ' + satir(x[x.yon == 'al'], 'Alış'), '  ' + satir(x[x.yon == 'sat'], 'Satış + geri alış')]
    return '\n'.join(out), X


def son_analiz(X, E, an):
    """Son analizin her emri tek satır."""
    AD = dict(dolmadi='dolmadı', bekliyor='bekliyor', acik='doldu, açık'); g = X[X.gercek & X.ref.isin(E[E.analiz == an].ref)]
    return [f"{z.hisse} {z.yon}: " + (AD[z.durum] if z.durum != 'bitti' else f'net %{z.net:+.2f}'.replace('.', ',')) for z in g.itertuples()]
