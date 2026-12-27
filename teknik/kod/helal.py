"""Helal hisse listesi (27.12.2026, kullanıcı kararı): İslami endeks fonlarının herkese açık günlük içerikleri.

Bir hisse en az bir fonda varsa listededir; hiçbirinde yoksa "bilinmiyor" sayılır ve taranmaz (haram demek değildir).
Üç fon da büyük ve orta boy ABD şirketlerinden seçer; küçük şirketler çoğunlukla listede yoktur. Fonların endeksleri üç ayda bir gözden geçirilir.
"""
import datetime as dt, html, io, os, re
import pandas as pd, requests

H = {'User-Agent': 'Mozilla/5.0'}
# fon: (adres, en az hisse). SPUS: S&P 500 Shariah Industry Exclusions · HLAL: FTSE Shariah USA · MNZL: Russell IdealRatings, Russell 1000
FON = {'SPUS': ('https://www.sp-funds.com/wp-content/uploads/data/TidalFG_Holdings_SPUS.csv', 150),
       'HLAL': ('https://docs.google.com/spreadsheets/d/1UC1Bk67bGuYsos_i8y_HQpNoHpVHAvqf71MbgrafJOQ/export?format=csv&gid=0', 130),
       'MNZL': ('https://manzilfunds.com/', 300)}
ESKI = 45                      # bir fon alınamazsa son iyi kopyası en fazla bu kadar gün kullanılır
SEMBOL = re.compile(r'[A-Z]{1,5}([./ ][A-Z])?')


def semboller(metin):
    """CSV ya da HTML içerik → hisse sembolleri (nakit, fon ve boş satırlar elenir). Sembol sütunu yoksa boş küme."""
    if '<table' in metin.lower():
        satir = [[html.unescape(re.sub(r'<[^>]+>', '', h)).strip() for h in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, re.S | re.I)] for r in re.findall(r'<tr.*?</tr>', metin, re.S | re.I)]
    else: satir = pd.read_csv(io.StringIO(metin), header=None, dtype=str, names=range(40)).fillna('').values.tolist()
    S, k = set(), None
    for r in satir:
        ad = [re.sub(r'[^a-z]', '', x.lower()) for x in r]
        yeni = next((i for i, a in enumerate(ad) if a in ('stockticker', 'ticker', 'symbol')), None)
        if yeni is not None: k = yeni; continue
        if k is not None and k < len(r) and SEMBOL.fullmatch(r[k].strip()): S.add(re.sub('[/ ]', '.', r[k].strip()))
    return S - {'CASH', 'USD', 'FGXXX'}


def indir(url):
    r = requests.get(url, headers=H, timeout=60); r.raise_for_status(); return r.text


def liste(yol, bugun, al=indir):
    """→ ({hisse: 'SPUS+HLAL'}, uyarılar). yol: son iyi kopyaların CSV'si (fon, gun, hisse); yenilenir."""
    E = pd.read_csv(yol, dtype=str, keep_default_na=False) if os.path.exists(yol) else pd.DataFrame(columns=['fon', 'gun', 'hisse'])
    P, uyari = [], []
    for fon, (url, enaz) in FON.items():
        try:
            S = semboller(al(url))
            if len(S) < enaz: raise ValueError(f'{len(S)} hisse döndü')
            P.append(pd.DataFrame(dict(fon=fon, gun=str(bugun), hisse=sorted(S))))
        except (requests.RequestException, ValueError) as h:
            e = E[E.fon == fon]; yas = (bugun - dt.date.fromisoformat(e.gun.iloc[0])).days if len(e) else None
            if yas is not None and yas <= ESKI: P.append(e); uyari.append(f'{fon} alınamadı, {e.gun.iloc[0]} kopyası kullanıldı')
            else: uyari.append(f'{fon} alınamadı ({type(h).__name__}), kullanılmadı')
    if not P: raise RuntimeError('helal listesi alınamadı: ' + '; '.join(uyari))
    Y = pd.concat(P, ignore_index=True); Y.to_csv(yol, index=False)
    return Y.groupby('hisse').fon.agg(lambda f: '+'.join(sorted(f))).to_dict(), uyari
