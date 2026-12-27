#!/usr/bin/env python3
"""Dip limiti: PARASIZ izleme (27.12.2026, kullanıcı kararı; süre sınırı yok). Emir göndermez, plana ve alarmlara dokunmaz.

  python3 teknik/dip_golge.py <klasör>      → <klasör>/dip_golge.csv (bütün sinyaller), son.md (özet), gunler.csv (taranan günler)

Kural (teknik/arastirma/swing_2026-12): kapanış > SMA200, EMA50 > SMA200, ATR14 ≥ kapanışın %4,5'i, kapanış günün alt %20'sinde.
  Ertesi gün tek fiyat limit = kapanış − 1 ATR14; dolmazsa iptal. İlk yükselen kapanışın ertesi açılışında sat, en geç 10 gün.
Liste: NASDAQ + NYSE adi hisse, fiyat ≥ 2 $, piyasa değeri ≥ 300 mn $, 30 günlük ortalama ciro ≥ 20 mn $ (yasaklı sektörler yok: HARIC, HARIC_HISSE).
  Yalnız helal listesindeki hisseler (kod/helal.py: SPUS, HLAL, MNZL fonlarının içerikleri); listede olmayan taranmaz. Son liste <klasör>/helal.csv.
  İzlenen 5 ABD hissesi ciro şartsız dahildir. Sinyal TradingView'in herkese açık tarayıcısından, sonuç Yahoo günlük barından.
Portföy (`yer`=1): 20 eşit yer; her akşam yalnız boş yer kadar emir, fazlaysa güne bağlı kurayla. Diğer sinyaller de izlenir (`yer`=0).
Ek sütunlar, kuralı etkilemez: `fib` limit bir Fibonacci uzatma çizgisine ≤ 0,15 ATR; `net_siki` limitin %0,3 altına inmeyen dolum sayılmazsa; `net_stop3` 3 ATR stopla.
"""
import datetime as dt, os, re, sys, time
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd, requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kod'))
from sektor_tr import tr as sektor_tr
import helal

H = {'User-Agent': 'Mozilla/5.0'}; NY = ZoneInfo('America/New_York')
IZLENEN = ['RKLB', 'CRWV', 'SGML', 'WYFI', 'UAMY']
# Rıdvan'ın yasaklı sektörleri (27.12.2026): banka (yan işi banka olan dahil), kredi, ödeme, varlık yönetimi, alkol, sigorta, aracı kurum, kumar, tütün, kripto.
# Önce sektör etiketi, sonra etiketin kaçırdığı hisseler.
HARIC = {'Major Banks', 'Regional Banks', 'Savings Banks', 'Beverages: Alcoholic', 'Investment Banks/Brokers', 'Casinos/Gaming', 'Tobacco', 'Life/Health Insurance',
         'Multi-Line Insurance', 'Property/Casualty Insurance', 'Specialty Insurance', 'Insurance Brokers/Services', 'Managed Health Care',
         'Finance/Rental/Leasing', 'Investment Managers', 'Investment Trusts/Mutual Funds', 'Financial Conglomerates'}
HARIC_HISSE = {k for t in (
    'FRHC MS UBS NTRS RJF SF AMP SOFI ALLY AXP SYF BFH SLM XP PAGS',          # banka işleten finans şirketleri (CFPB listesi 30.06.2026, şirket raporları)
    'XYZ WEX PBI FISV MELI GRAB CASS PAYC ADP',                              # yan işi banka ya da güven bankası
    'GM F STLA HOG DE CAT PCAR CNH',                                         # araç ve makine üreticisi, kredi için kendi bankası var (Ford, GM, Stellantis: FDIC onayı 2026)
    'PYPL PAYO FLYW RELY STNE WSE CPAY FOUR KLAR PAY EEFT DLO GPN FIS ACIW MQ EVTC RPAY PAYS PRTH TOST BILL SHOP',  # ödeme (son üçünde gelirin çoğu ödemeden)
    'CHYM PGY RHLD',                                                         # tüketici finansı, kredi altyapısı, varlık yönetimi
    'AGNC ARR BXMT DX EFC IVR MFA NLY ORC PMT RITM STWD ADAM ACRE AOMR ARI ABR BRSP CIM CMTG FBRT KREF LADR LFT LOAN MITT NREF NYMT RC REFI RWT SUNS TRTX TWO',  # ipotek kredisi ortaklıkları
    'LIFE EVER HHH CVS',                                                     # sigorta satan ya da sigorta şirketi sahibi
    'MRX ETOR',                                                              # aracı kurum
    'DKNG CHDN RRR GLPI VICI SRAD GENI',                                     # bahis, kumarhane, kumarhane mülkü, bahis verisi
    'MSTR ASST BMNR PURR SBET CRCL BLSH FIGR GEMI ABTC',                     # kripto hazinesi, borsası, altyapısı
    'MARA RIOT CLSK HUT IREN CIFR WULF BTDR CORZ IOND KEEL HIVE CANG',       # kripto madenciliği yapan (yapay zekâya dönenler dahil)
) for k in t.split()}
SERBEST = set('FWONA FWONK PRVA CAR MGRC WSC AER HRI SUNB URI WLFC TPL VNOM BSM KRP SBR PBT DMLP SJT VMET WHK KYIV'.split())  # etiketi yanıltıcı: Formula 1, hekim ağı, araç/makine/uçak kiralama, arazi ve maden payı, telekom
MALIYET, YER, AZAMI, CIRO, HEDEF_ISLEM = 0.30, 20, 10, 2e7, 300
KOLON = ['name', 'description', 'typespecs', 'industry', 'close', 'high', 'low', 'SMA200', 'EMA50', 'ATR', 'average_volume_30d_calc', 'market_cap_basic', 'time']
SUTUN = ['sinyal', 'hisse', 'sirket', 'sektor', 'helal', 'kapanis', 'atr', 'limit', 'yer', 'fib', 'durum', 'dolum', 'giris', 'cikis', 'cikis_fiyat', 'net', 'net_siki', 'net_stop3', 'gordu']


def sinyal_mi(x):
    """Tarayıcı satırı (dict) kurala uyuyor mu?"""
    if any(x.get(k) is None for k in ('close', 'high', 'low', 'SMA200', 'EMA50', 'ATR')) or x['high'] <= x['low']: return False
    c = x['close']
    return c > x['SMA200'] and x['EMA50'] > x['SMA200'] and x['ATR'] >= .045 * c and (c - x['low']) / (x['high'] - x['low']) < .20


def yasak(x): return x['name'] in HARIC_HISSE or (x.get('industry') in HARIC and x['name'] not in SERBEST | set(IZLENEN))


def listede_mi(x):
    if 'common' not in (x.get('typespecs') or []) or yasak(x): return False
    return x['name'] in IZLENEN or (x['close'] >= 2 and (x.get('market_cap_basic') or 0) >= 3e8 and x['close'] * (x.get('average_volume_30d_calc') or 0) >= CIRO)


def tara():
    """→ (son seansın günü, listedeki hisse sayısı, sinyal satırları, bütün hisseler {ad: satır})"""
    r = requests.post('https://scanner.tradingview.com/america/scan', headers=H, timeout=40, json=dict(columns=KOLON, range=[0, 6000], filter=[
        dict(left='type', operation='equal', right='stock'), dict(left='exchange', operation='in_range', right=['NASDAQ', 'NYSE']), dict(left='close', operation='egreater', right=1)]))
    r.raise_for_status(); T = [dict(zip(KOLON, x['d'])) for x in r.json()['data']]
    D = [x for x in T if x.get('close') and x.get('time') and listede_mi(x)]
    if len(D) < 800: raise RuntimeError(f'tarayıcı eksik döndü ({len(D)} hisse)')
    gun = lambda x: dt.datetime.fromtimestamp(x['time'], NY).date()
    son = max(gun(x) for x in D)
    if sum(gun(x) == son for x in D) < .8 * len(D): raise RuntimeError('hisselerin çoğunda son seans yok')
    return son, len(D), [x for x in D if gun(x) == son and sinyal_mi(x)], {x['name']: x for x in T}


def seans_kapali(simdi):
    """Tarayıcıdaki son bar tamamlanmış mı? NY hafta içi 09:30–16:20 arası tarama yapılmaz."""
    return simdi.weekday() >= 5 or not dt.time(9, 30) <= simdi.time() < dt.time(16, 20)


def barlar(s, simdi):
    """Yahoo günlük barları (2 yıl, bölünmeye göre düzeltilmiş); tamamlanmamış bar atılır. Alınamazsa None."""
    for i in range(4):
        try:
            r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}', headers=H, timeout=25, params=dict(range='2y', interval='1d'))
            if r.status_code == 404: return None
            r.raise_for_status(); d = r.json()['chart']['result'][0]; q = d['indicators']['quote'][0]
            b = pd.DataFrame(dict(t=[dt.datetime.fromtimestamp(x, NY).date() for x in d['timestamp']], o=q['open'], h=q['high'], l=q['low'], c=q['close'])).dropna()
            b = b.drop_duplicates('t', keep='last')
            if not seans_kapali(simdi): b = b[b.t < simdi.date()]
            return b.reset_index(drop=True)
        except (requests.RequestException, KeyError, TypeError, ValueError): time.sleep(2 * 2 ** i)
    return None


def kimlik(x):
    ad = re.sub(r'\s+(Class|Series) [A-Z]$', '', x.get('description') or '').strip()
    return dict(sirket=ad or '—', sektor=sektor_tr(x.get('industry')))


def ayikla(D, T, L):
    """Yasaklı ya da helal listesinde (L: {hisse: kaynak}) olmayan hissenin dolmamış emri silinir (dolmuş işlem kayıtta kalır); boş ad/sektör/kaynak tamamlanır."""
    D = D[~((D.durum == 'bekliyor') & D.hisse.map(lambda h: h not in L or yasak(T.get(h, dict(name=h)))).astype(bool))].reset_index(drop=True)
    D['helal'] = D.helal.where(D.helal.notna(), D.hisse.map(L))
    for i, z in D[D.sirket.isna()].iterrows():
        if z.hisse in T:
            for k, v in kimlik(T[z.hisse]).items(): D.at[i, k] = v
    return D


def fib_uzaklik(b, r, limit, atr):
    """r barına kadar 3 ATR zigzag; son bacağın 1 / 1,272 / 1,618 uzatmasının limite uzaklığı (ATR). Çizgi yoksa None."""
    h, l, c = (b[k].values[:r + 1] for k in 'hlc')
    if len(c) < 60: return None
    pc = np.append(np.nan, c[:-1]); tr = np.fmax(h - l, np.fmax(abs(h - pc), abs(l - pc))); A = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    piv, yon, uc = [], 1, h[0]
    for i in range(len(c)):
        if yon == 1:
            uc = max(uc, h[i])
            if l[i] < uc - 3 * A[i]: piv.append(uc); yon, uc = -1, l[i]
        else:
            uc = min(uc, l[i])
            if h[i] > uc + 3 * A[i]: piv.append(uc); yon, uc = 1, h[i]
    if len(piv) < 2 or yon != 1: return None
    ay = abs(piv[-1] - piv[-2]); return min(abs(uc - q * ay - limit) / atr for q in (1, 1.272, 1.618))


def sonuc(b, r, limit, atr):
    """r: sinyal barı. → dict(durum: bekliyor|dolmadi|acik|satilacak|bitti, …). satilacak: ertesi açılışta satılır."""
    n = len(b) - 1; o, h, l, c = (b[k].values for k in 'ohlc'); f = r + 1
    if f > n: return dict(durum='bekliyor')
    if l[f] > limit: return dict(durum='dolmadi')
    g = min(o[f], limit); z = dict(durum='acik', dolum=b.t[f], giris=round(float(g), 4))
    j = next((j for j in range(f + 1, min(f + AZAMI, n) + 1) if c[j] > c[j - 1]), None)
    if j is None and f + AZAMI <= n: j = f + AZAMI
    if j is None: return z
    if j + 1 > n: return dict(z, durum='satilacak')
    net = lambda x: round(100 * (x / g - 1) - MALIYET, 3)
    st, x3 = g - 3 * atr, o[j + 1]
    for i in range(f, j + 1):
        if l[i] <= st: x3 = st if i == f else min(o[i], st); break
    return dict(z, durum='bitti', cikis=b.t[j + 1], cikis_fiyat=round(float(o[j + 1]), 4), net=net(o[j + 1]), net_siki=net(o[j + 1]) if l[f] <= .997 * limit else None, net_stop3=net(x3))


def guncelle(D, bar_al):
    """Bitmemiş kayıtların sonucu yeniden hesaplanır. Bölünme olduysa limit ve ATR aynı oranda ölçeklenir."""
    sorun = []
    for i, z in D[~D.durum.isin(['bitti', 'dolmadi'])].iterrows():
        b = bar_al(z.hisse); r = None if b is None else next(iter(b.index[b.t == dt.date.fromisoformat(z.sinyal)]), None)
        if r is None: sorun.append(z.hisse); continue
        k = b.c[r] / z.kapanis; k = k if abs(k - 1) > .2 else 1.0
        for a, v in sonuc(b, r, z.limit * k, z.atr * k).items(): D.at[i, a] = str(v) if a in ('dolum', 'cikis') else v
    return D, sorun


def ekle(D, gun, S, bar_al, L):
    """O günün sinyalleri. Aynı hissede açık işlem varken yeni sinyal alınmaz (testteki gibi)."""
    if (D.sinyal == str(gun)).any(): return D
    acik = set(D[D.durum == 'acik'].hisse); S = sorted((x for x in S if x['name'] not in acik), key=lambda x: x['name'])
    bos = max(0, YER - int(((D.durum == 'acik') & (D.yer == 1)).sum()))        # 'satilacak' ertesi açılışta boşalır
    # 'bekliyor' kalan emir yok: dünün emirleri bu noktada dolmuş ya da iptal olmuştur
    secim = set(np.random.default_rng(gun.toordinal()).permutation([x['name'] for x in S])[:bos]) if S else set()
    Y = []
    for x in S:
        lim = x['close'] - x['ATR']; b = bar_al(x['name']); r = None if b is None else next(iter(b.index[b.t == gun]), None)
        u = None if r is None else fib_uzaklik(b, r, lim, x['ATR'])
        Y.append(dict(sinyal=str(gun), hisse=x['name'], **kimlik(x), helal=L[x['name']], kapanis=x['close'], atr=round(x['ATR'], 5), limit=round(lim, 4), yer=int(x['name'] in secim), fib=int(u is not None and u <= .15),
                      durum='bekliyor', gordu=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')))
    return pd.concat([D, pd.DataFrame(Y, columns=SUTUN).astype(object)], ignore_index=True) if Y else D


def yz(v): return f'{v:+.2f}'.replace('.', ',')


def satir(x, ad):
    b = x[x.durum == 'bitti']; d = x[x.durum.isin(['bitti', 'acik', 'satilacak'])]; k = x[x.durum != 'bekliyor']
    if not len(b): return f'| {ad} | {len(x)} | {len(d)} | 0 | — | — | — |'
    n = b.net.astype(float)
    return f"| {ad} | {len(x)} | {len(d)} (%{100 * len(d) / max(1, len(k)):.0f}) | {len(b)} | %{100 * (n > 0).mean():.0f} | %{yz(n.mean())} | %{yz(n.groupby(b.dolum).mean().mean())} |"


def ozet(D, gunler, sorun=(), uyari=()):
    b = D[D.durum == 'bitti']; m = [f'# Dip limiti — parasız izleme ({gunler.gun.max()} kapanışı)\n',
        f'Başlangıç {gunler.gun.min()}, taranan gün {len(gunler)}. Süre sınırı yok. Net, gidiş-dönüş %0,30 masraf sonrası. Gerçek emir verilmez.\n',
        f'Yalnız helal listesindeki hisseler taranır: son taramada {gunler.liste.iloc[-1]} hisse.\n',
        '| | Sinyal | Dolan | Biten | Kazanan | İşlem başı net | Gün ağırlıklı |', '|---|---|---|---|---|---|---|', satir(D, 'Bütün sinyaller'), satir(D[D.yer == 1], f'{YER} yerlik portföy'),
        satir(D[D.fib == 1], 'Fibonacci uzatmaya denk gelen'), satir(D[D.hisse.isin(IZLENEN)], 'Senin 5 ABD hissen')]
    if len(b):
        p = b[b.yer == 1]; s = b.net_siki.dropna().astype(float)
        m += ['', f'Portföyün toplam katkısı: %{yz(p.net.astype(float).sum() / YER)} (her işlem portföyün 1/{YER}\'i, bileşiksiz) · sıkı dolumla işlem başı %{yz(s.mean()) if len(s) else "—"} · 3 ATR stopla %{yz(b.net_stop3.astype(float).mean())} · en kötü işlem %{yz(b.net.astype(float).min())}']
    m += ['', f'Karar için en az {HEDEF_ISLEM} biten işlem gerekir: {len(b)}/{HEDEF_ISLEM}.' + ('' if len(b) < HEDEF_ISLEM else ' **Eşik doldu: sonucu birlikte değerlendirme zamanı.**')]
    y = D[D.durum == 'bekliyor'].sort_values(['yer', 'hisse'], ascending=[False, True]); evet = lambda v: 'evet' if v == 1 else '—'
    if len(y):
        m += ['', '## Sıradaki seansın kâğıt emirleri\n', '| Hisse | Şirket | Sektör | Helal kaynağı | Kapanış | Alış limiti | Deneme portföyünde | Fibonacci |', '|---|---|---|---|---|---|---|---|']
        m += [f'| {z.hisse} | {z.sirket} | {z.sektor} | {z.helal} | {z.kapanis:.2f} | {z.limit:.2f} | {evet(z.yer)} | {evet(z.fib)} |' for z in y.itertuples()]
        m += ['', '**Alış limiti:** yalnız sıradaki seansta geçerli kâğıt alış fiyatı (kapanış − 1 günlük ortalama oynaklık); fiyat inmezse emir iptal. **Deneme portföyünde:** 20 yerlik kâğıt portföye kurayla girdi mi; senin portföyün değil. '
              '**Helal kaynağı:** hisseyi tutan İslami endeks fonları (SPUS, HLAL, MNZL). Ölçütleri birbirinden ve Musaffa uygulamasından biraz farklıdır; gerçek alımdan önce Musaffa ile kontrol et. Hiçbir fonda olmayan hisse haram demek değildir, bilinmiyor demektir ve taranmaz. '
              '**Fibonacci:** limit bir Fibonacci uzatma çizgisine denk geliyor mu; yalnız bilgi. Banka, kredi, ödeme, varlık yönetimi, alkol, sigorta, aracı kurum, kumar, tütün ve kripto şirketleri ayrıca elenir.']
    else: m += ['', 'Sıradaki seans için kâğıt emir yok.']
    a = D[D.durum.isin(['acik', 'satilacak'])]
    if len(a): m += ['', '## Açık kâğıt işlemler\n', '| Hisse | Sektör | Giriş | Dolum | Durum |', '|---|---|---|---|---|'] + [f"| {z.hisse} | {z.sektor} | {z.giris:.2f} | {z.dolum} | {'sonraki açılışta satılır' if z.durum == 'satilacak' else 'açık'} |" for z in a.itertuples()]
    if sorun: m += ['', 'Fiyatı alınamayan (sonraki çalışmada yeniden denenir): ' + ', '.join(sorted(set(sorun)))]
    if uyari: m += ['', 'Helal listesi: ' + '; '.join(uyari)]
    return '\n'.join(m) + '\n'


def main(k):
    os.makedirs(k, exist_ok=True); simdi = dt.datetime.now(NY); f, g = os.path.join(k, 'dip_golge.csv'), os.path.join(k, 'gunler.csv')
    if not seans_kapali(simdi): sys.exit('Seans açık: tarama kapanıştan sonra yapılır.')
    D = pd.read_csv(f, dtype=object) if os.path.exists(f) else pd.DataFrame(columns=SUTUN, dtype=object)
    for c in ('sirket', 'sektor', 'helal'):
        if c not in D: D[c] = None                # 27.12.2026 öncesi kayıt
    for c in ('kapanis', 'atr', 'limit', 'giris', 'net', 'net_siki', 'net_stop3', 'cikis_fiyat'): D[c] = D[c].astype(float).astype(object)
    for c in ('yer', 'fib'): D[c] = D[c].astype(int).astype(object)
    G = pd.read_csv(g) if os.path.exists(g) else pd.DataFrame(columns=['gun', 'liste', 'sinyal'])
    onb = {}
    def bar_al(s):
        if s not in onb: onb[s] = barlar(s, simdi); time.sleep(.2)
        return onb[s]
    gun, n, S, T = tara(); L, uyari = helal.liste(os.path.join(k, 'helal.csv'), simdi.date())
    n, S = sum(h in L and bool(x.get('close')) and listede_mi(x) for h, x in T.items()), [x for x in S if x['name'] in L]
    D, sorun = guncelle(ayikla(D, T, L), bar_al)
    D = ekle(D, gun, S, bar_al, L)                 # o günün kaydı varsa değişmez
    G = pd.concat([G[G.gun != str(gun)], pd.DataFrame([dict(gun=str(gun), liste=n, sinyal=len(S))])], ignore_index=True)
    D[SUTUN].to_csv(f, index=False); G.to_csv(g, index=False); m = ozet(D, G, sorun, uyari); open(os.path.join(k, 'son.md'), 'w').write(m); print(m)


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
