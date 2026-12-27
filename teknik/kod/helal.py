"""Helal hisse listesi (27.12.2026, kullanıcı kararı): İslami endeks fonlarının herkese açık günlük içerikleri.

Bir hisse en az bir fonda varsa listededir; hiçbirinde yoksa "bilinmiyor" sayılır ve taranmaz (haram demek değildir).
SPUS ve HLAL her çalışmada indirilir. MNZL'nin sitesi otomatik erişime kapalı: içeriği `teknik/veri/helal_mnzl.csv`ye elle alınır (üç ayda bir, mart/haziran/eylül/aralık üçüncü cumasından sonra).
Üç fon da büyük ve orta boy ABD şirketlerinden seçer; küçük şirketler çoğunlukla listede yoktur. Fonların endeksleri üç ayda bir gözden geçirilir.
"""
import csv, datetime as dt, io, os, re
import pandas as pd, requests

H = {'User-Agent': 'Mozilla/5.0'}
# fon: (adres, en az hisse). SPUS: S&P 500 Shariah Industry Exclusions · HLAL: FTSE Shariah USA · MNZL: Russell IdealRatings, Russell 1000
FON = {'SPUS': ('https://www.sp-funds.com/wp-content/uploads/data/TidalFG_Holdings_SPUS.csv', 150),
       'HLAL': ('https://docs.google.com/spreadsheets/d/1UC1Bk67bGuYsos_i8y_HQpNoHpVHAvqf71MbgrafJOQ/export?format=csv&gid=0', 130),
       'MNZL': (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'veri', 'helal_mnzl.csv'), 300)}   # kaynak: manzilfunds.com
ELLE = 100                     # elle alınan kopya en fazla bu kadar gün kullanılır
ESKI = 45                      # bir fon alınamazsa son iyi kopyası en fazla bu kadar gün kullanılır
SEMBOL = re.compile(r'[A-Z]{1,5}([./ ][A-Z])?')


def semboller(metin):
    """Fonun CSV içeriği → hisse sembolleri (nakit ve fon satırları elenir). Sembol sütunu yoksa boş küme."""
    S, k = set(), None
    for r in csv.reader(io.StringIO(metin)):
        ad = [re.sub(r'[^a-z]', '', x.lower()) for x in r]
        yeni = next((i for i, a in enumerate(ad) if a in ('stockticker', 'ticker', 'symbol', 'hisse')), None)
        if yeni is not None: k = yeni; continue
        if k is not None and k < len(r) and SEMBOL.fullmatch(r[k].strip()): S.add(re.sub('[/ ]', '.', r[k].strip()))
    return S - {'CASH', 'USD', 'FGXXX'}


def indir(url):
    if not url.startswith('http'):
        with open(url, encoding='utf-8') as f: return f.read()
    r = requests.get(url, headers=H, timeout=60); r.raise_for_status(); return r.text


def liste(yol, bugun, al=indir):
    """→ ({hisse: 'SPUS+HLAL'}, uyarılar). yol: son iyi kopyaların CSV'si (fon, gun, hisse); yenilenir."""
    E = pd.read_csv(yol, dtype=str, keep_default_na=False) if os.path.exists(yol) else pd.DataFrame(columns=['fon', 'gun', 'hisse'])
    P, uyari = [], []
    for fon, (url, enaz) in FON.items():
        try:
            m = al(url); S = semboller(m); g = re.search(r'^(\d{4}-\d\d-\d\d),', m, re.M)       # yalnız elle alınan kopyada: alındığı gün
            if g and (bugun - dt.date.fromisoformat(g[1])).days > ELLE: uyari.append(f'{fon} kopyası eski ({g[1]}), kullanılmadı; yenilenmeli'); continue
            if len(S) < enaz: raise ValueError(f'{len(S)} hisse döndü')
            P.append(pd.DataFrame(dict(fon=fon, gun=g[1] if g else str(bugun), hisse=sorted(S))))
        except (requests.RequestException, ValueError) as h:
            e = E[E.fon == fon]; yas = (bugun - dt.date.fromisoformat(e.gun.iloc[0])).days if len(e) else None
            if yas is not None and yas <= ESKI: P.append(e); uyari.append(f'{fon} alınamadı, {e.gun.iloc[0]} kopyası kullanıldı')
            else: uyari.append(f'{fon} alınamadı ({type(h).__name__}), kullanılmadı')
    if not P: raise RuntimeError('helal listesi alınamadı: ' + '; '.join(uyari))
    Y = pd.concat(P, ignore_index=True); Y.to_csv(yol, index=False)
    return Y.groupby('hisse').fon.agg(lambda f: '+'.join(sorted(f))).to_dict(), uyari
