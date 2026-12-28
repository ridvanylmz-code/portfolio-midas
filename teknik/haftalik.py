#!/usr/bin/env python3
"""Haftalık teknik analiz — tek çalıştırıcı (yöntem v2.4).

Kurulum:  git clone https://github.com/ridvanylmz-code/portfolio-midas.git && cd portfolio-midas
          pip install pandas numpy --break-system-packages   (gerekirse)

Akış (ayrıntı: .claude/skills/haftalik-analiz/SKILL.md):
  1) python3 teknik/haftalik.py veri --klasor teknik/is/ham
       `teknik-data` dalından açılan mumları (yedek: MCP get-ohlcv çıktıları) okur, sembol/aralığı kendisi tanır → teknik/is/data/
  2) python3 teknik/haftalik.py puan --pazar abd
       Geçen analizin bölgelerini puan.py ile puanlar (şans 500 tekrar) → kısa özet + is/puan_ozet_<pazar>.txt
  3) python3 teknik/haftalik.py analiz --pazar abd --cfg teknik/cfg/abd_YYYYMMDD.py --tarih YYYY-MM-DD
       ind/struct/run (BIST: indb/runb) → kısa özet + is/plan_<pazar>_<tarih>.json (otomatik öneri: bölgeler,
       B/A tetik ve hedefleri, salınım emirleri, sigorta, çekirdek stop, alarmlar). Claude yalnız planı düzeltir
       (gerçek durum, adet, notlar, geçen haftanın sonuçları).
  4) python3 teknik/haftalik.py yayinla --plan teknik/is/plan_<pazar>_<tarih>.json
       Önce `kontrol` (hata varsa hiçbir dosya yazılmaz), sonra bolgeler.csv / cizgiler.csv / Pine kodu / pano JSON'ları / repo panosu (docs/teknik/data) / haftalık defter
       bölümü / alarm listesi üretir. Claude: git commit+push, update-pine-script, alarmlar, project_write (local_path).
  5) python3 teknik/haftalik.py pano --plan <plan>   → upload_asset listesi; sonra --yukleme/--surumler ile tek db_write ops
  Denetim: python3 teknik/haftalik.py kontrol --plan <plan> [--duzelt]   (bağlayıcı kurallar; --duzelt gevşeyen stopu eskisine çeker, risk-off'ta alım emrini kaldırır)
  Yardımcı: python3 teknik/haftalik.py pozisyon --pazar abd --since YYYY-MM-DD   (tüm günlükler, kesirli adet → is/pozisyon_<pazar>.json; analizden önce)
            python3 teknik/haftalik.py alarm-sil --liste <list-alerts çıktısı> --pazar abd   (eski Claude alarm ID'leri)
"""
import argparse, glob, json, os, pickle, re, shutil, subprocess, sys, datetime as dt

KOK = os.path.dirname(os.path.abspath(__file__))
KOD = os.path.join(KOK, 'kod'); VERI = os.path.join(KOK, 'veri'); IS = os.environ.get('TA_IS') or os.path.join(KOK, 'is')   # TA_IS: testler gerçek çalışma klasörüne yazmasın
REPO = os.path.dirname(KOK); DOCS = os.path.join(REPO, 'docs', 'teknik', 'data')
DATA = os.path.join(IS, 'data') + '/'
os.environ['TA_DATA'] = DATA
sys.path[:0] = [IS, KOD]
import cizgi as CZ
import liste as LS
LISTE = LS.oku(os.path.join(IS, 'ham'))   # ABD: eldekiler + 2 aday (kod/liste.py)

PAZAR = {
    'abd': dict(hisseler=list(LISTE), endeks='SPY', para='USD', exch='NASDAQ',
                ek=['SPY', 'UFO', 'SMH', 'LIT', 'WGMI', 'REMX'], ind='ind.py', struct='struct_.py', run='run.py',
                cfg='cfg.py', indjson='ind.json', res='res.pkl'),
    'bist': dict(hisseler=['BIENY', 'SASA', 'SMRTG', 'MIATK', 'THYAO'], endeks='XU100', para='TRY', exch='BIST',
                 ek=['XU100', 'XTAST', 'XKMYA', 'XUSIN', 'XBLSM', 'XULAS'], ind='indb.py', struct=None, run='runb.py',
                 cfg='cfgb.py', indjson='indb.json', res='resb.pkl'),
}
BIST = set(PAZAR['bist']['hisseler'])
PORSIYON = {'abd': 1200, 'bist': 20000}   # varsayılan 1 porsiyonun para karşılığı, USD / TL (Rıdvan 28.12.2026); BIST'te o gün elde olan hisselerin boyu sabittir (adet/4, pano data/porsiyon/bist); telefonda docs/karar.js PORSIYON ile aynı
EXCH = {h: v['borsa'] for h, v in LISTE.items() if v.get('borsa')}   # pazar varsayılanından farklı borsa


def tr(x, nd=2):
    """Türkçe sayı: 61.53 → '61,53'; 10'un altında 3 haneye kadar."""
    if x is None: return '—'
    if abs(x) < 10: s = ('%.3f' % x).rstrip('0')
    else: s = '%.*f' % (nd, x)
    s = s.rstrip('.')
    if '.' in s and len(s.split('.')[1]) == 1: s += '0'
    return s.replace('.', ',')


def kos(cmd, log):
    env = dict(os.environ, PYTHONPATH=IS + ':' + KOD, TA_DATA=DATA)
    with open(log, 'w') as f:
        r = subprocess.run([sys.executable] + cmd, cwd=IS, env=env, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        print(open(log).read()[-3000:]); sys.exit(f'HATA: {" ".join(cmd)} (log: {log})')


# ---------------------------------------------------------------- veri
def cmd_veri(a):
    os.makedirs(DATA, exist_ok=True)
    import veri as V
    kl = a.klasor or max(glob.glob(os.path.expanduser('~/.claude/projects/*/*/tool-results')) + glob.glob('/root/.claude/projects/*/*/tool-results') + glob.glob('/tmp/claude-tool-results'),
                         key=os.path.getmtime, default=None)
    if not kl: sys.exit('Araç sonucu klasörü bulunamadı: --klasor ver')
    dosyalar = sorted(glob.glob(os.path.join(kl, '*ohlcv*')), key=os.path.getmtime)
    gor = {}
    for f in dosyalar:
        try:
            t = json.loads(open(f).read()); t = json.loads(t[0]['text']) if isinstance(t, list) else t
            ex, sym = t['symbol'].split(':'); iv = t['interval']
        except Exception as e:
            print('atlandı', os.path.basename(f), e); continue
        gor[(sym, iv)] = (f, 'bist' if ex.startswith('BIST') else 'abd')   # aynı sembolde en yeni dosya kalır
    import io, contextlib
    kirpilan = []
    for (sym, iv), (f, pz) in sorted(gor.items()):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            V.main(f, sym, iv, pz, kes=not a.yarim_tut)
        if 'yarım bar kırpıldı' in buf.getvalue(): kirpilan.append(f'{sym} {iv}')
    if kirpilan: print('Seans açık → bugünün yarım barı çıkarıldı:', ', '.join(kirpilan), '(tutmak için --yarim-tut)\n')
    from lib import load
    syms = sorted({s for s, _ in gor})
    for s in syms:
        try:
            d = load(s)
        except Exception:
            continue
        d.reset_index().rename(columns={'date': 'd'})[['d', 'o', 'h', 'l', 'c', 'v']].to_csv(DATA + f'{s}.csv', index=False)
        print(f'{s:6} {len(d):5} gün  son {d.index[-1].date()}  kapanış {d.c.iloc[-1]:.2f}  ({", ".join(i for x, i in gor if x == s)})')


# ---------------------------------------------------------------- puan
def cmd_puan(a):
    """Karne (kod/karne_net.py): tek çizgi emirlerinin masraf sonrası kazancı ve rastgele çizgiyle farkı → veri/karne_<pazar>.txt"""
    if a.eski: return puan_eski(a)
    import pandas as pd, karne_net as KR
    E = pd.read_csv(os.path.join(VERI, 'emirler.csv')); E = E[[(h in BIST) == (a.pazar == 'bist') and os.path.exists(DATA + h + '.csv') for h in E.hisse]]   # listeden düşen hisse de puanlanır
    an = a.analiz or E.analiz.max(); t, X = KR.rapor(E, DATA)
    out = f'Son puanlanan analiz: {an} ({a.pazar})\n' + '\n'.join('  ' + x for x in KR.son_analiz(X, E, an)) + '\n\n' + t
    os.makedirs(IS, exist_ok=True); open(os.path.join(IS, f'puan_ozet_{a.pazar}.txt'), 'w').write(out + '\n')
    open(os.path.join(VERI, f'karne_{a.pazar}.txt'), 'w').write(f'# Karne — {a.pazar.upper()} ({dt.date.today()})\n\n{out}\n'); print(out)


def puan_eski(a):
    """27.12.2026 öncesi bölge isabeti karnesi (puan.py); yalnız ekrana. Resmi karne: cmd_puan."""
    import pandas as pd
    H = PAZAR[a.pazar]['hisseler']
    B = pd.read_csv(os.path.join(VERI, 'bolgeler.csv')); B = B[B.hisse.isin(H)]
    an = a.analiz or B.analiz.max()
    if a.analiz != 'hepsi': B = B[B.analiz == an]
    P = pd.read_csv(os.path.join(VERI, 'pencereler.csv')); P = P[P.hisse.isin(H) & ((P.analiz == an) | (a.analiz == 'hepsi'))]
    os.makedirs(IS, exist_ok=True)
    B.to_csv(os.path.join(IS, '_b.csv'), index=False); P.to_csv(os.path.join(IS, '_p.csv'), index=False)
    log = os.path.join(IS, f'puan_{a.pazar}.log')
    kos([os.path.join(KOD, 'puan.py'), '_b.csv', '_p.csv', DATA, '--n', str(a.n)], log)
    t = open(log).read()
    satir = [l for l in t.splitlines() if re.search(r'(✓|✗|½|dokunmadi|bekliyor)$', l.strip())]
    ozet = t[t.find('ÖZET'):]
    kisa = [re.sub(r'\s+', ' ', l.strip()) for l in satir]
    out = f'Puanlanan analiz: {an} ({a.pazar})\n' + '\n'.join(kisa) + '\n' + ozet
    print(out)


# ---------------------------------------------------------------- analiz + öneri
def oneri(s, R, I, d):
    """Salınım kurallarından otomatik öneri (yöntem 10). Claude adet ve istisnaları düzeltir."""
    c, A, mod = R['c'], R['A'], I['mode']
    nd = 3 if c < 2 else 2
    for z in R['Z']: z['lo'], z['hi'] = round(z['lo'], nd), round(z['hi'], nd)
    Z = [z for z in R['Z'] if abs((z['lo'] + z['hi']) / 2 - c) <= 4 * A]
    Z.sort(key=lambda z: abs((z['lo'] + z['hi']) / 2 - c))
    ana, uzak = Z[:5], Z[5:]
    g = lambda z: {'izleme': 'İzleme'}.get(z['grade_adj'], z['grade_adj'])
    rol = lambda z: 'direnç' if z['role'] == 'direnç' else ('destek' if z['role'] == 'destek' else 'pivot')
    bol = [dict(alt=round(z['lo'], 3), ust=round(z['hi'], 3), guc=g(z), puan=z['score'], rol=rol(z),
                dusuruldu=z['grade'] != z['grade_adj'], not_=z['comp'][:160]) for z in sorted(ana, key=lambda z: -z['lo'])]
    dir_ = sorted([z for z in Z if z['role'] == 'direnç'], key=lambda z: z['lo'])
    sup = sorted([z for z in Z if z['role'] == 'destek'], key=lambda z: -z['hi'])
    piv = [z for z in Z if z['role'] not in ('direnç', 'destek')]
    a3h, a3l = float(d.h.iloc[-3:].max()), float(d.l.iloc[-3:].min())
    E = []
    sig = None
    if dir_:
        z1 = dir_[0]
        E.append(dict(tip='sat', emir='1 porsiyon sat', fiyat=round(z1['lo'], nd), kaynak='Satış çizgisi (en yakın direnç)',
                      kosul='1s RSI 70 / CCI +100 aşağı teyidi'))
        sig, kay = z1['hi'] + 0.15 * A, f"{tr(z1['hi'])} + 0,15 ATR"
        ust = [z for z in dir_ if z['grade'] == 'KRİTİK' and z['lo'] > z1['hi'] and z['lo'] - sig <= 1.5 * A]
        if ust:   # 1,5 ATR içinde KRİTİK direnç → sigorta onun üstüne (bir kez; yeni sigorta yine bir KRİTİK bölgenin içine düşerse bir kez daha)
            z1 = ust[0]; sig, kay = z1['hi'] + 0.15 * A, f"{tr(z1['hi'])} + 0,15 ATR (üstteki KRİTİK direnç)"
            ic = [z for z in dir_ if z['grade'] == 'KRİTİK' and z['lo'] <= sig <= z['hi']]
            if ic: z1 = ic[0]; sig, kay = z1['hi'] + 0.15 * A, f"{tr(z1['hi'])} + 0,15 ATR (üst üste KRİTİK direnç)"
        E.append(dict(tip='sigorta', emir='Sigorta', fiyat=round(sig, 2), kaynak=kay,
                      kosul='Kapanış üstündeyse satılan ticaret porsiyonlarının yarısını ertesi gün geri al'))
    # çekirdek stopun hangi desteğe dayandığı (v2.4 seçimi; stop değişmesin diye eski geri alım bölgesi korunur)
    geri = None
    if mod == 'Savunma':
        k = [z for z in sup if z['grade_adj'] == 'KRİTİK'] + [z for z in piv if z['grade'] == 'KRİTİK']
        if k:
            z = k[0]; lo, hi = (z['lo'], (z['lo'] + z['hi']) / 2) if z in piv else (z['lo'], z['hi']); geri = (z, lo, hi, 'yarım')
    else:
        k = [z for z in sup if z['grade_adj'] in ('KRİTİK', 'ÖNEMLİ')]
        if k: z = k[0]; geri = (z, z['lo'], z['hi'], 'yarım; 4s ST yeşilse tamamla')
    # çekirdek stop
    kr = [z for z in sup + piv if z['grade'] == 'KRİTİK']
    if geri and geri[0] in kr:
        alt = [z for z in kr if z['hi'] < geri[0]['lo']]
        sz = max(alt, key=lambda z: z['hi']) if alt else geri[0]
    elif kr: sz = max(kr, key=lambda z: z['hi'])
    elif sup: sz = min(sup, key=lambda z: z['lo'])
    else: sz = None
    stop = round(sz['lo'] - 0.15 * A, 2) if sz else None
    # geri alım: tek fiyat (kod/cizgi.py)
    sav = mod == 'Savunma'
    _, _, az_, alis = CZ.sec([dict(alt=z['lo'], ust=z['hi'], guc=z['grade'] if sav and z in piv else z['grade_adj']) for z in Z], c, A, sav, stop)
    if az_:
        E.append(dict(tip='al', emir='Sattığını geri al (yarım)', fiyat=round(alis, nd), kaynak='Alış çizgisi (destek ortası)',
                      kosul='Çizgiye gelince 1s RSI 30 üstüne → yarım' + ('' if sav else '; 4s ST yeşilse tamamla') + '. Yalnız satılmış porsiyon'))
    else:
        E.append(dict(tip='not', emir='Sattığını geri al', fiyat=None, metin='Yok', kaynak='', kosul=f'{mod}: satışın en az 0,5 ATR altında uygun destek yok'))
    # B / A
    bz = [z for z in sorted(sup + piv, key=lambda z: -z['hi']) if (z['lo'] + z['hi']) / 2 < a3l]
    az = [z for z in dir_ if z['lo'] > a3h]
    hd = lambda L, i, yon: tr(CZ.tek(L[i]['lo'], L[i]['hi'], yon, a3l if yon == 'asagi' else a3h)) if len(L) > i else '—'
    B = dict(tetik=round(a3l, 2), h1=hd(bz, 0, 'asagi'), h2=hd(bz, 1, 'asagi'),
             alarm=round(bz[0]['hi'], 2) if bz else None)
    Aa = dict(tetik=round(a3h, 2), h1=hd(az, 0, 'yukari'), h2=hd(az, 1, 'yukari'))
    if B['alarm']:
        E.append(dict(tip='uyari', emir='B hedefi 1 (uyarı)', fiyat=B['alarm'], metin=B['h1'], kaynak=B['h1'],
                      kosul=f"{tr(B['tetik'])} altı kapanış B tetiği; hedef 2 {B['h2']}"))
    if stop:
        E.append(dict(tip='stop', emir='1 porsiyon çekirdek sat (kapanış)', fiyat=stop, kaynak=f"{tr(sz['lo'])} − 0,15 ATR",
                      kosul='Günlük kapanış altındaysa ertesi gün; RSI ≤ 25 / z ≤ −2,5 ise bir kez ertele, 5 işlem günü son sınır'))
    E.append(dict(tip='not', emir='Kenardaki porsiyon', fiyat=None, metin='Kullanma' if mod == 'Savunma' else 'Bir alt KRİTİK destekte, yarım',
                  kaynak='', kosul=mod))
    for e in E:
        e.setdefault('metin', tr(e['fiyat']) if e['fiyat'] else '')
        e['adet'] = None
    al = []
    for e in E:
        if e['tip'] in ('sat', 'sigorta', 'al', 'uyari', 'stop') and e['fiyat']:
            yon = 'cross_up' if e['tip'] in ('sat', 'sigorta') else 'cross_down'
            al.append(dict(fiyat=e['fiyat'], yon=yon, ad=f"{s} {tr(e['fiyat'])} — {e['emir']}", mesaj=f"{e['kaynak']}. {e['kosul']}"))
    E3 = I['E']
    bag = (f"{mod} · RSI {tr(I['rsi'],1)} · ADX {tr(I['adx'],1)} (+DI {tr(I['pdi'],1)} / −DI {tr(I['mdi'],1)}) · "
           f"EMA21 {tr(E3['21'])} / 34 {tr(E3['34'])} / 89 {tr(E3['89'])} / 144 {tr(E3['144'])} / 233 {tr(E3['233'])} · "
           f"MACDh {tr(I.get('hist',0),2)} · haftalık RSI {tr(I['w_rsi'],1)}, MACDh {tr(I['w_hist'],2)} · "
           f"RS {I['rs'].lower()} (21g %{tr(I['rs21'],1)}, 63g %{tr(I['rs63'],1)}) · z {tr(I['z'],2)}, {I['nev']} olay 10g %{tr(I['f10'] or 0,1)} · "
           f"4s ST {I['st_4h'][0]} {tr(I['st_4h'][1])} / günlük {I['st_d'][0]} {tr(I['st_d'][1])} · {I['nbars']} bar")
    return dict(kapanis=round(c, 3), atr=round(A, 4), mod=mod, bolgeler=bol,
                uzak=[f"{g(z)} {tr(z['lo'])}–{tr(z['hi'])}" for z in uzak], B=B, A=Aa,
                sigorta=round(sig, 2) if sig else None, stop=stop, emirler=E, alarmlar=al, baglam=bag,
                v1=' · '.join(f"{g_} {tr(x)}–{tr(y)}" for x, y, g_, *_ in R.get('v1', [])),
                gercek='', bilanco='', notlar='')


def db_satirlar(f):
    """db_get / db_list as_file çıktısı → [{id, data, version}] (satır başındaki uyarı atlanır)."""
    out = []
    for l in open(f):
        i = l.find('{')
        if i < 0: continue
        try: j = json.loads(l[i:])
        except Exception: continue
        out.append(j if 'data' in j else dict(id=None, data=j, version=None))
    return out


def merdiven_uygula(s, o, pazar):
    """Stop merdiveni (v2.7, 17.12.2026'dan bağlayıcı; kod/merdiven.py). Haftalık stop → tüm alım/satış emirleri düşer, tek emir TAMAMEN ÇIK;
    4s stop → geri alım 4s kapanış çizgi üstüne dönene kadar yok. Merdiven satırları en üste."""
    import merdiven as MD
    o['merdiven'] = MD.durum(s, pazar == 'bist', DATA)
    o['merdiven_ust'], ME = MD.emirler(s, o['merdiven'])
    E = o['emirler']
    if o['merdiven'].get('1H', {}).get('gecerli'):            # yürürlük (17.12.2026) öncesi eski kırılım emir düşürmez
        E = [e for e in E if e['tip'] == 'uyari']
        o['alarmlar'] = [x for x in o['alarmlar'] if x['yon'] == 'cross_down' and 'B hedefi' in x['ad']]
    elif o['merdiven'].get('4s', {}).get('gecerli'):
        for e in E:
            if e['tip'] == 'al': e['kosul'] += ' · Merdiven: 4s kapanış çizgi üstüne dönmeden geri alım yok'
            if e['emir'] == 'Kenardaki porsiyon': e['metin'] = 'Kullanma (4s stop)'
    o['emirler'] = ME + E


def ilk_stop(s, o):
    """Plana ilk kez giren hisse: çekirdek stop fiyata 1 ATR'den yakınsa kapanış − 2×ATR alınır (plan dışı hisselerin stop kuralı).
    Stop sonradan gevşetilemediği için ilk değer günlük gürültünün içine konmaz."""
    if not o['stop'] or o['kapanis'] - o['stop'] >= o['atr']: return
    y = round(o['kapanis'] - 2 * o['atr'], 2); print(f"{s}: ilk stop {tr(o['stop'])} fiyata çok yakın → {tr(y)} (kapanış − 2×ATR)")
    for e in o['emirler']:
        if e['tip'] == 'stop': e.update(fiyat=y, metin=tr(y), kaynak='Kapanış − 2×ATR (ilk plan)')
    for x in o['alarmlar']:
        if 'çekirdek sat' in x['ad']: x.update(fiyat=y, ad=f"{s} {tr(y)} — 1 porsiyon çekirdek sat (kapanış)", mesaj='Kapanış − 2×ATR (ilk plan)')
    o['stop'] = y


def aday_uygula(s, o):
    """Elde olmayan aday: yalnız alış çizgisi ve alırsan stop; satış, sigorta ve merdiven emri yazılmaz."""
    o['rol'] = 'aday'; o['merdiven_ust'] = None; o['sigorta'] = None; o['gercek'] = 'Elde yok (aday)'
    al = next((e for e in o['emirler'] if e['tip'] == 'al' and e.get('fiyat')), None); E = []
    if al:
        al.update(emir='1 porsiyon al', kosul='Çizgiye gelince 1s RSI 30 üstüne dönerse; bilançoya 2 iş günü kala ve tema payı %30 üstündeyken alma'); E.append(al)
    else: E.append(dict(tip='not', emir='1 porsiyon al', fiyat=None, metin='Yok', adet=None, kaynak='', kosul=f"{o['mod']}: uygun alış çizgisi yok, bekle"))
    if o['stop']: E.append(dict(tip='not', emir='Alırsan stop (kapanış)', fiyat=None, metin=tr(o['stop']), adet=None, kaynak='Çekirdek stop kuralı', kosul='Günlük kapanış altındaysa ertesi gün sat'))
    o['emirler'] = E
    o['alarmlar'] = [dict(fiyat=al['fiyat'], yon='cross_down', ad=f"{s} {tr(al['fiyat'])} — 1 porsiyon al", mesaj=f"{al['kaynak']}. {al['kosul']}")] if al else []


def porsiyon_varsayilan(pazar, fiyat):
    """1 porsiyonun varsayılan adedi: ABD 1.200 $, BIST'te yeni hisse 20.000 TL karşılığı. ABD'de 10 adetten azı kesirli (0,01), BIST'te en az 1 tam adet."""
    x = PORSIYON[pazar] / fiyat
    return round(x, 2) if pazar == 'abd' and x < 10 else float(max(1, round(x)))


def porsiyon_yukle(pazar, dosya):
    """ELLE verilmiş porsiyon boyları: pano veritabanı data/porsiyon/<pazar> (db_get as_file) ya da düz JSON {hisse: adet, oto: {hisse: adet}}.
    'oto' analizin yazdığı varsayılandır; ona eşit sayı elle girilmiş sayılmaz ve her analizde fiyattan yeniden hesaplanır."""
    if not dosya or not os.path.exists(dosya): return {}
    try: j = json.load(open(dosya))
    except Exception:
        r = db_satirlar(dosya); j = r[0]['data'] if r else {}
        if r and r[0].get('version'): open(os.path.join(IS, f'porsiyon_surum_{pazar}.txt'), 'w').write(str(r[0]['version']))
    j = j.get('data', j); oto = j.get('oto') or {}
    return {k: float(v) for k, v in j.items() if k in PAZAR[pazar]['hisseler'] and v and float(v) != float(oto.get(k) or 0)}


def son_satilan(islemler, h, bugun, gun=30):
    """Son `gun` günde net satılan adet: geri alım yalnız gerçekten satılmış porsiyon içindir."""
    bas = str((dt.date.fromisoformat(bugun) - dt.timedelta(days=gun)))
    return max(0.0, sum(float(x['adet']) * (1 if x['islem'] == 'SATIŞ' else -1) for x in islemler if x['hisse'] == h and x['zaman'][:10] >= bas))


def porsiyon_kutu(pz, boy):
    """Porsiyon boylarını şifreli kutuya koyar (defter/inbox); gece defter işi açıp telefondaki karar takibine taşır. Düz sayı commit edilmez."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(KOK), 'scripts')); import defter
        with open(os.path.join(os.path.dirname(KOK), 'defter', 'box_pub.pem'), 'rb') as f: k = defter.box_seal(dict(type='porsiyon', pazar=pz, boy=boy), f.read())
        os.makedirs(os.path.join(os.path.dirname(KOK), 'defter', 'inbox'), exist_ok=True)
        json.dump(k, open(os.path.join(os.path.dirname(KOK), 'defter', 'inbox', f'porsiyon_{pz}.box.json'), 'w'))
    except Exception as e: print(f'porsiyon kutusu yazılamadı ({type(e).__name__}); karar takibi önceki boyu kullanır')


def porsiyon_doldur(o, adet, p, oto=False, satilan=0.0):
    """oto: p varsayılan para karşılığıdır; eksik porsiyon "satılmış" sayılmaz, yalnız `satilan` (son 30 gün) geri alınır. Salınım emirlerine adet yazar. Tam yemek = 4 porsiyon (2 çekirdek + 2 ticaret); 4p üstü 'fazla' ilk dirençte satılır."""
    if adet is None: return
    if not p: p = max(1, int(adet // 4))
    fazla = max(0.0, adet - 4 * p) if p else 0
    artik = fazla if fazla < p / 2 else 0      # yarım porsiyondan küçük artık (kesirli adet dahil) ilk ticaret satışına eklenir
    fazla -= artik
    ticaret = min(2 * p, max(0.0, adet - fazla - artik - 2 * p)) + artik
    cekirdek = adet - fazla - ticaret
    satilmis = max(0.0, 2 * p - ticaret)
    if oto: satilmis = min(satilmis, satilan)
    o['pozisyon'] = dict(adet=num(adet), porsiyon=num(p), oto=oto, fazla=num(fazla), ticaret=num(ticaret), cekirdek=num(cekirdek))
    if not o.get('gercek'):
        o['gercek'] = f"{num(adet)} adet · 1 porsiyon {num(p)} (elde {tr(adet / p, 1)} porsiyon)" + (f" · fazla {num(fazla)}" if fazla else '') + \
                      (f" · ticaretten satılmış {num(satilmis)}" if satilmis else '')
    for e in o['emirler']:
        if e.get('merdiven') and not e.get('seviye') and e.get('kalan') is not None:
            x = max(0.0, adet - e['kalan'] * p); e['adet'] = num(x) if x > 0 else None
            if x <= 0: e['emir'] += ' (zaten en fazla %d porsiyon)' % e['kalan']
    sat = [e for e in o['emirler'] if e['tip'] == 'sat']
    kalan = ticaret
    if sat and fazla:                          # fazla porsiyon aynı çizgide, önce ve ayrı satır (nakit hesabında ilk kademe)
        o['emirler'].insert(o['emirler'].index(sat[0]), dict(sat[0], adet=num(fazla), emir='Fazla porsiyonu sat'))
    for i, e in enumerate(sat):
        x = min(p + (artik if i == 0 else 0), kalan); kalan -= x
        e['adet'] = num(x) if x > 0 else None
        if x <= 0: e['emir'] += ' (ticaret porsiyonu kalmadı)'
    for e in o['emirler']:
        if e['tip'] == 'al' and satilmis > 0: e['adet'] = num(int(satilmis / 2) or satilmis)      # yarım; teyitle kalan yarım
        elif e['tip'] == 'stop' and not e.get('merdiven') and cekirdek > 0: e['adet'] = num(min(p, cekirdek))
        elif e['tip'] == 'sigorta': e['adet'] = None                                              # satılanların yarısı: o gün belli olur


def denge_golge(pazar, s, d, o, bant=0.10):
    """v2.5 taslak (gölge): ticaret bölümü %50 hisse / %50 nakit, ±bant dengeleme (test: teknik/kod/v25_denge.py).
    Durum yalnız çapa fiyatı: teknik/veri/denge_capa_<pazar>.json (adetsiz, repoda). Günlük kapanış çapa×k'yı aşarsa SAT, çapa÷k altına inerse AL; çapa yenilenir.
    k = (0,5+bant)/(0,5−bant) → bant %10 için 1,5. Adet: ticaret adedi (eşit değerde nakit varsayımı) × 1/6 sat, × 1/4 al."""
    f = os.path.join(VERI, f'denge_capa_{pazar}.json')   # yalnız fiyat (adetsiz) → repoda kalıcı
    D = json.load(open(f)) if os.path.exists(f) else {}
    k = (0.5 + bant) / (0.5 - bant)
    st = D.get(s) or dict(capa=float(d.c.iloc[-1]), tarih=str(d.index[-1].date()), olaylar=[])
    yeni = []
    for t, c in d.c[d.index > st['tarih']].items():
        if c >= st['capa'] * k: yeni.append(dict(tarih=str(t.date()), tip='SAT', fiyat=round(float(c), 4)))
        elif c <= st['capa'] / k: yeni.append(dict(tarih=str(t.date()), tip='AL', fiyat=round(float(c), 4)))
        else: continue
        st['capa'] = float(c)
    st['tarih'] = str(d.index[-1].date()); st['olaylar'] = (st.get('olaylar', []) + yeni)[-20:]
    D[s] = st; json.dump(D, open(f, 'w'), indent=1)
    tic = (o.get('pozisyon') or {}).get('ticaret')
    o['denge'] = dict(capa=round(st['capa'], 4), sat=round(st['capa'] * k, 2), al=round(st['capa'] / k, 2), yeni_olay=yeni,
                      sat_adet=num(tic / 6) if tic else None, al_adet=num(tic / 4) if tic else None)
    return o['denge']


# Kullanıcının nakit kuralı (12.12.2026): nakit oranı rejime bağlı. Kişisel oran yalnız teknik/is/ ve özel panoya yazılır.
sys.path.append(os.path.join(REPO, 'scripts'))
import rejim as RJ  # noqa: E402
NAKIT_BANT = RJ.NAKIT   # hedef, alt, üst (%); tek kaynak scripts/rejim.py


def rejim_hesap(pazar, endeks):
    """Bağlayıcı rejim (mini uygulamayla aynı kod: scripts/rejim.py): EMA + VIX/ADX, 3 kapanış teyidi."""
    from lib import load
    e = load(endeks); v = None
    if pazar == 'abd':
        try: v = {str(t.date()): float(x) for t, x in load('VIX').c.items()}
        except Exception: print('UYARI: VIX verisi yok (teknik-data); rejim yalnız EMA ile')
    r = RJ.hesapla(pazar, [(str(t.date()), float(x.h), float(x.l), float(x.c)) for t, x in e.iterrows()], v)
    return RJ.elle(pazar, r)


def nakit_durum(p):
    """Plan + teknik/is/pozisyon_<pazar>.json → hedef nakit; mevcut, ilk kademe satışlar sonrası ve tüm satışlar sonrası oran (%)."""
    kod = p.get('rejim_kod', 'nötr'); hd, al, us = NAKIT_BANT.get(kod, NAKIT_BANT['nötr'])
    r = dict(rejim_kod=kod, hedef=hd, alt=al, ust=us, mevcut=None, ilk=None, tumu=None)
    pf = os.path.join(IS, f"pozisyon_{p['pazar']}.json")
    if not os.path.exists(pf): return r
    PZ = json.load(open(pf)); nk = float(PZ.get('nakit') or 0)
    hs = sum(float(PZ['son'].get(h, 0)) * o['kapanis'] for h, o in p['hisseler'].items())
    ilk = tum = 0.0
    for o in p['hisseler'].values():
        ss = [float(e['adet']) * e['fiyat'] for e in o['emirler'] if e['tip'] == 'sat' and e.get('adet') and e.get('fiyat')]
        if ss: ilk += ss[0]; tum += sum(ss)
    top = nk + hs
    if top > 0:
        r.update(mevcut=round(100 * nk / top, 1), ilk=round(100 * (nk + ilk) / top, 1), tumu=round(100 * (nk + tum) / top, 1))
    return r


def nakit_metin(n):
    y = lambda x: f"%{x:.1f}".replace('.', ',')
    t = f"**Nakit hedefi ({n['rejim_kod']}): %{n['hedef']}** (bant %{n['alt']}–{n['ust']})"
    if n['mevcut'] is None: return t + ' · mevcut oran bilinmiyor (önce `pozisyon`)'
    t += f" · mevcut {y(n['mevcut'])} · ilk kademe satışlar sonrası {y(n['ilk'])} · tüm satışlar sonrası {y(n['tumu'])}"
    if n['mevcut'] < n['alt']: t += ' → bandın altında: yeni alım yok, satışlar sırayla (önce fazla/kaçırılmış stop, sonra ilk kademe)'
    elif n['mevcut'] > n['ust']: t += ' → bandın üstünde: ticaret satışı yok; geri alım kendi destek kurallarıyla (risk-off\'ta yok)'
    else: t += ' → bant içinde'
    if n['tumu'] > n['ust'] >= n['mevcut']: t += f" · üst sınır %{n['ust']}: aşacak ticaret satışları (ikinci kademe) rejim kötüleşmedikçe yapılmaz; stoplar ve fazla porsiyon her zaman"
    return t


def birlikte_metin(hisseler):
    """Haftalık rapordaki korelasyon satırı (bilgi). Hata analizi durdurmaz."""
    try:
        import birlikte as BR
        from lib import load
        return BR.metin(BR.ciftler({h: load(h).c for h in hisseler}))
    except Exception as e:
        print(f'UYARI: birlikte hareket satırı hesaplanamadı ({type(e).__name__})'); return ''


def cmd_analiz(a):
    P = PAZAR[a.pazar]; os.makedirs(IS, exist_ok=True)
    shutil.copy(a.cfg, os.path.join(IS, P['cfg']))
    if a.pazar == 'bist': shutil.copy(a.cfg, os.path.join(IS, 'cfg.py'))   # v1t içe aktarımı için
    os.environ['TA_TODAY'] = a.tarih
    kos([os.path.join(KOD, P['ind'])], os.path.join(IS, f"log_ind_{a.pazar}.txt"))
    if a.pazar == 'bist': shutil.copy(os.path.join(IS, 'indb.json'), os.path.join(IS, 'ind.json'))
    if a.pazar == 'abd':
        if not os.path.exists(os.path.join(IS, 'ham', 'liste_abd.json')): print('UYARI: is/ham/liste_abd.json yok → varsayılan beş hisse')
        open(os.path.join(IS, 'cfg.py'), 'a').write(f'\nimport otocfg\nCFG = otocfg.tamamla(CFG, {P["hisseler"]!r})\n')
    if P['struct']: kos([os.path.join(KOD, P['struct'])], os.path.join(IS, f"log_struct_{a.pazar}.txt"))
    kos([os.path.join(KOD, P['run'])], os.path.join(IS, f"log_run_{a.pazar}.txt"))
    IND = json.load(open(os.path.join(IS, P['indjson']))); RES = pickle.load(open(os.path.join(IS, P['res']), 'rb'))
    from lib import load
    rk = rejim_hesap(a.pazar, P['endeks'])
    rej = f"{rk['endeks']} {tr(rk['kapanis'])} · EMA89 {tr(rk['ema89'])} · EMA233 {tr(rk['ema233'])}"
    if a.pazar == 'bist': rej += f" · ADX {tr(rk['adx'],1)} (+DI {tr(rk['pdi'],1)} / −DI {tr(rk['mdi'],1)})"
    elif rk.get('vix'): rej += f" · VIX {tr(rk['vix'],1)}"
    rej += f" → {rk['kod']}" + (f" (ham sonuç {rk['ham_gun']} gündür {rk['ham']}, 3 kapanış teyidi beklenir)" if rk['ham'] != rk['kod'] and not rk.get('elle') else '') + (' (sınırda)' if rk['sinirda'] else '') + (f" · {rk['uyari']}" if rk.get('uyari') else '')
    ref = None; plan = dict(pazar=a.pazar, tarih=a.tarih, surum='v2.4', rejim=rej, rejim_kod=rk['kod'],
                            hisseler={}, onceki_sonuclar={}, notlar='')
    print(rej)
    st = json.load(open(os.path.join(IS, 'struct.json'))) if P['struct'] else {}
    pf = os.path.join(IS, f'pozisyon_{a.pazar}.json')
    POZ = json.load(open(pf))['son'] if os.path.exists(pf) else {}
    PORS = porsiyon_yukle(a.pazar, a.porsiyon or os.path.join(IS, f'porsiyon_{a.pazar}.json'))
    if not POZ: print('UYARI: teknik/is/pozisyon_%s.json yok → adetler boş kalır (önce `pozisyon`)' % a.pazar)
    if POZ: print(f"Porsiyon: varsayılan {PORSIYON[a.pazar]} {P['para']} karşılığı" + (' · elle: ' + ', '.join(f'{h} {num(v)}' for h, v in PORS.items()) if PORS else ''))
    for h in [h for h in PORS if h in POZ and not float(POZ[h] or 0)]: PORS.pop(h)      # tamamen satılmış hisse yeniden alınırsa yeni sayılır
    ISL = json.load(open(pf)).get('islemler') or [] if os.path.exists(pf) else []
    ESKI_H = {x['hisse'] for x in json.load(open(os.path.join(VERI, 'pano_tahminler.json')))}
    for s in P['hisseler']:
        d = load(s); ref = str(d.index[-1].date()); I = IND[s]
        I['E'] = {str(k): v for k, v in I['E'].items()}
        o = oneri(s, RES[s], I, d); plan['hisseler'][s] = o
        if s not in ESKI_H: ilk_stop(s, o)
        merdiven_uygula(s, o, a.pazar)
        aday = a.pazar == 'abd' and LISTE[s]['rol'] == 'aday' and not float(POZ.get(s) or 0)
        if aday: aday_uygula(s, o)
        elif s in POZ: porsiyon_doldur(o, float(POZ[s]), PORS.get(s) or porsiyon_varsayilan(a.pazar, o['kapanis']), s not in PORS, son_satilan(ISL, s, a.tarih))
        if o.get('merdiven_ust'): print(f"\n⛔ {s}: {o['merdiven_ust']}")
        print(f"\n## {s} {tr(o['kapanis'])} · ATR {tr(o['atr'])} · {o['mod']} · RS {I['rs']}{' · ADAY (elde yok)' if aday else ''} · son 3 gün {tr(o['A']['tetik'])} / {tr(o['B']['tetik'])}")
        for b in o['bolgeler']:
            print(f"  {b['guc']:7} {tr(b['alt'])}–{tr(b['ust'])} {b['rol']:7} {tr(b['puan'],1)}{' (düşürüldü)' if b['dusuruldu'] else ''} | {b['not_'][:110]}")
        if o['uzak']: print('  uzak:', ' · '.join(o['uzak']))
        print(f"  B: <{tr(o['B']['tetik'])} → {o['B']['h1']} / {o['B']['h2']}   A: >{tr(o['A']['tetik'])} → {o['A']['h1']} / {o['A']['h2']}")
        print('  emir:', ' | '.join(f"{x['tip']} {x['metin']}" + (f" ×{x['adet']}" if x.get('adet') else '') for x in o['emirler'] if x['fiyat']))
        if o.get('pozisyon'): print('  pozisyon:', o['gercek'])
        print('  merdiven:', ' · '.join(f"{k} {x['yontem']} {tr(x['seviye'])}{(' ALTINDA' if x['gecerli'] else ' altında (eski kırılım)') if x['alti'] else ''}" for k, x in o['merdiven'].items()) or 'veri yok (1h/4h/1D pkl)')
        if aday: continue
        dg = denge_golge(a.pazar, s, d, o)
        print(f"  denge (gölge): SAT ≥ {tr(dg['sat'])}" + (f" ×{dg['sat_adet']}" if dg['sat_adet'] else '') + f" · AL ≤ {tr(dg['al'])}" +
              (f" ×{dg['al_adet']}" if dg['al_adet'] else '') + f" · çapa {tr(dg['capa'])}" + (' · bu hafta: ' + ', '.join(f"{x['tip']} {tr(x['fiyat'])}" for x in dg['yeni_olay']) if dg['yeni_olay'] else ''))
        if s in st:
            g = st[s]; print('  boşluk:', [(x[0][:1], x[2], x[3]) for x in g['gaps']][-3:], '· hacim:', g['vp'][:3])
    plan['ref'] = ref
    plan['birlikte'] = birlikte_metin(P['hisseler'])
    if plan['birlikte']: print('\n' + plan['birlikte'].replace('**', ''))
    print('\n' + nakit_metin(nakit_durum(plan)).replace('**', ''))
    yol = os.path.join(IS, f"plan_{a.pazar}_{a.tarih.replace('-', '')}.json")
    json.dump(plan, open(yol, 'w'), ensure_ascii=False, indent=1, default=float)
    print(f'\nPlan taslağı: {yol}  (gercek / adet / bilanco / notlar / onceki_sonuclar alanlarını doldur)')


# ---------------------------------------------------------------- yayinla
def _kontrol_girdi(p):
    """kontrol.py girdileri: geçmiş tahminler + hisse başına günlük kapanışlar (is/data)."""
    from lib import load
    K = {}
    for h in p['hisseler']:
        try: d = load(h)
        except Exception: continue
        K[h] = [(str(t.date()), float(c)) for t, c in d.c.items() if str(t.date()) <= p['tarih']]
    return json.load(open(os.path.join(VERI, 'pano_tahminler.json'))), K


def kontrol_yaz(hata, uyari=()):
    for u in uyari: print('UYUŞMAYAN / UYARI:', u)
    for h in hata: print('HATA:', h)
    print(f"KONTROL: {'TEMİZ' if not hata else str(len(hata)) + ' hata'}")
    return bool(hata)


def _pozisyon_uyari(p):
    import kontrol as KN
    pf = os.path.join(IS, f"pozisyon_{p['pazar']}.json")
    hf = os.path.join(REPO, 'docs', *(['bist'] if p['pazar'] == 'bist' else []), 'data', 'holdings.json')
    if not (os.path.exists(pf) and os.path.exists(hf)): return []
    return KN.pozisyon_uyari(p, json.load(open(pf))['son'], json.load(open(hf)).get('holdings'))


def _defter_yolu(p): return os.path.join(IS, f"defter_{p['pazar']}_{p['tarih'].replace('-', '')}.md")


def cmd_kontrol(a):
    """Bağlayıcı kuralların denetimi: plan + (yayınlandıysa) çıktı. Hata varsa çıkış kodu 1."""
    import kontrol as KN
    p = json.load(open(a.plan)); TH, K = _kontrol_girdi(p)
    if a.duzelt:
        for h, eski, yeni, hafta in KN.stop_koru(p, TH, K, tr): print(f'{h}: stop {tr(eski)} yerine {tr(yeni)} ({hafta}) korundu')
        for h in KN.alis_uygula(p): print(f'{h}: geri alış çizgisi stopun altında, kaldırıldı')
        for h in KN.riskoff_uygula(p): print(f'{h}: risk-off, geri alım / kenardaki porsiyon kapatıldı')
        json.dump(p, open(a.plan, 'w'), ensure_ascii=False, indent=1)
    hata, uyari = KN.plan_kontrol(p, TH, K, NAKIT_BANT)
    if os.path.exists(_defter_yolu(p)): hata += KN.cikti_kontrol(p, VERI, DOCS, _defter_yolu(p))
    else: print('(yayın çıktısı yok: yalnız plan denetlendi)')
    if kontrol_yaz(hata, uyari + _pozisyon_uyari(p)): sys.exit(1)


def cmd_yayinla(a):
    import pandas as pd, kontrol as KN
    p = json.load(open(a.plan))
    hata, uyari = KN.plan_kontrol(p, *_kontrol_girdi(p), NAKIT_BANT)
    if hata: kontrol_yaz(hata, uyari); sys.exit('Yayın durdu, hiçbir dosya yazılmadı: planı düzelt.')
    pz = p['pazar']; T = p['tarih']; H = list(p['hisseler']); para = PAZAR[pz]['para']
    mf0 = os.path.join(DOCS, 'meta.json')
    DUSEN = {h for h, m in (json.load(open(mf0))['hisseler'] if os.path.exists(mf0) else {}).items() if (m['pazar'] == 'bist') == (pz == 'bist')} - set(H)
    HD = set(H) | DUSEN          # listeden düşen hisse güncel dosyalardan kalkar; geçmiş kayıtlar (emirler, bölgeler, tahminler) kalır
    if DUSEN: print('Listeden düşen:', ', '.join(sorted(DUSEN)))
    sym = lambda h: f"{EXCH.get(h, PAZAR[pz]['exch'])}:{h}"
    os.makedirs(IS, exist_ok=True); cikti = []
    # 1) bolgeler.csv + cizgiler.csv
    bf = os.path.join(VERI, 'bolgeler.csv'); B = pd.read_csv(bf)
    B = B[~((B.analiz == T) & B.hisse.isin(H))]
    yeni = [dict(analiz=T, ref=p['ref'], hisse=h, alt=b['alt'], ust=b['ust'], guc=b['guc']) for h in H for b in p['hisseler'][h]['bolgeler']]
    pd.concat([B, pd.DataFrame(yeni)]).to_csv(bf, index=False)
    cz = {h: CZ.plan_cizgileri(p['hisseler'][h]) for h in H}          # (satış, alış): planda gerçekten duran emirlerden
    cf = os.path.join(VERI, 'cizgiler.csv'); C = pd.read_csv(cf); C = C[~C.hisse.isin(HD)]
    ek = [dict(hisse=h, fiyat=x, tur=t) for h in H for x, t in [(cz[h][0], 'SAT'), (cz[h][1], 'AL'), (p['hisseler'][h]['sigorta'], 'SIG'), (p['hisseler'][h]['stop'], 'STP')] if x]
    pd.concat([pd.DataFrame(ek), C]).to_csv(cf, index=False)
    import karne_net as KR
    KR.yaz(os.path.join(VERI, 'emirler.csv'), [r for h in H for r in KR.emir_satirlari(T, p['ref'], h, *cz[h], p['hisseler'][h]['sigorta'], p['hisseler'][h]['stop'])], T, H)
    # 2) Pine
    cikti += pine_yaz()
    # 3) seviyeler + tahminler (repo: teknik/veri)
    sf = os.path.join(VERI, 'pano_seviyeler.json'); S = [r for r in json.load(open(sf)) if not (r.get('hafta') == T and r['hisse'] in H)]
    for h in H:
        o = p['hisseler'][h]; rows = []
        for x, ad_, tur in ((cz[h][0], 'Satış çizgisi', 'hedef'), (cz[h][1], 'Geri alış çizgisi', 'destek')):
            if x: rows.append(dict(seviye=x, etiket=f'{ad_} {tr(x)}', tur=tur))
        if o['sigorta']: rows.append(dict(seviye=o['sigorta'], etiket=f"Sigorta (kapanış) {tr(o['sigorta'])}", tur='tetik'))
        rows.append(dict(seviye=o['A']['tetik'], etiket=f"A tetiği: {tr(o['A']['tetik'])} üstü kapanış → {o['A']['h1']}, sonra {o['A']['h2']}", tur='tetik'))
        rows.append(dict(seviye=o['B']['tetik'], etiket=f"B tetiği: {tr(o['B']['tetik'])} altı kapanış → {o['B']['h1']}, sonra {o['B']['h2']}", tur='asagi'))
        if o['stop']: rows.append(dict(seviye=o['stop'], etiket=f"Çekirdek stop (kapanış) {tr(o['stop'])}", tur='stop'))
        rows.sort(key=lambda r: -r['seviye'])
        for i, r in enumerate(rows, 1): S.append(dict(id=f"{h}-{T.replace('-','')}-{i:02d}", hisse=h, sembol=sym(h), sira=i, hafta=T, **r))
    json.dump(S, open(sf, 'w'), ensure_ascii=False, indent=1)
    tf = os.path.join(VERI, 'pano_tahminler.json'); TT = json.load(open(tf))
    for r in TT:
        if r['id'] in p.get('onceki_sonuclar', {}): r['sonuc'], r['isabet'] = p['onceki_sonuclar'][r['id']]
    TT = [r for r in TT if not (r.get('hafta') == T and r['hisse'] in H)]
    for h in H:
        o = p['hisseler'][h]
        don = ' · '.join(f'{ad_} {tr(x)}' for ad_, x in (('Sat', cz[h][0]), ('Geri al', cz[h][1])) if x) or '—'
        TT.append(dict(id=f'{T}-{h}', hafta=T, surum=p['surum'], sembol=sym(h), hisse=h, para=para, analiz_fiyati=o['kapanis'],
                       ana_senaryo=f"B: {tr(o['B']['tetik'])} altı kapanış → {o['B']['h1']}, sonra {o['B']['h2']} / A: {tr(o['A']['tetik'])} üstü kapanış → {o['A']['h1']}, sonra {o['A']['h2']}",
                       olasilik='—', alt_senaryo=o.get('notlar', ''), donus_bolgesi=don, tetik=o['A']['tetik'], stop=o['stop'],
                       hedef1=f"B: {o['B']['h1']} / A: {o['A']['h1']}", hedef2=f"B: {o['B']['h2']} / A: {o['A']['h2']}",
                       zaman='—', momentum=f"{p['surum']} · {p['rejim']} · {o['baglam']}", sonuc='', isabet='—'))
    json.dump(TT, open(tf, 'w'), ensure_ascii=False, indent=1)
    # 3b) yedek fiyat (pano: TradingView bağlantısı yanıt vermezse son analiz fiyatı)
    yf = os.path.join(VERI, 'pano_fiyat_yedek.json')
    YF = [r for r in (json.load(open(yf)) if os.path.exists(yf) else []) if r['hisse'] not in HD]
    for h in H:
        o = p['hisseler'][h]; deg = None
        try:
            d = pd.read_csv(os.path.join(IS, 'data', f'{h}.csv'))
            if len(d) > 1: deg = round((float(d.c.iloc[-1]) / float(d.c.iloc[-2]) - 1) * 100, 2)
        except Exception: pass
        YF.append(dict(sembol=sym(h), hisse=h, fiyat=o['kapanis'], degisim=deg, para=para, atr=o['atr'], tarih=T))
    json.dump(YF, open(yf, 'w'), ensure_ascii=False, indent=1)
    # 4) salınım (adetli: artifact pano + Proje kopyası; adetsiz: repo)
    rows = []
    for h in H:
        o = p['hisseler'][h]; bil = o.get('bilanco', '')
        rows.append(dict(id=f'{h}-00', hisse=h, sira=0, mod=o['mod'], emir='Gerçek durum (repo)', tip='not', fiyat=None,
                         fiyat_metin=o.get('gercek', ''), kosul=o.get('gercek_kosul', ''), kaynak=o.get('gercek_kaynak', 'Repo'), hafta=T, bilanco=bil))
        for i, e in enumerate(o['emirler'], 1):
            em = e['emir'] + (f" ({e['adet']} adet)" if e.get('adet') else '')
            rows.append(dict(id=f'{h}-{i:02d}', hisse=h, sira=i, mod=o['mod'], emir=em, tip=e['tip'], fiyat=e['fiyat'],
                             fiyat_metin=e.get('metin') or tr(e['fiyat']), kosul=e['kosul'], kaynak=e['kaynak'], hafta=T, bilanco=bil))
    sys.argv = ['yayinla.py']; ns = {}
    src = open(os.path.join(KOD, 'yayinla.py')).read().split('rows = []')[0]
    exec(src.replace('src, data, out = sys.argv[1:4]', '').replace('S = json.load(open(src))', ''), ns)
    temiz = []
    for r in rows:
        if r['sira'] == 0: continue
        rr = {k: r.get(k) for k in ['id', 'hisse', 'sira', 'mod', 'fiyat', 'fiyat_metin', 'kaynak', 'hafta', 'bilanco']}
        rr['tip'] = ns['tip'](r); rr['emir'] = ns['temiz'](r['emir']) or r['emir']; rr['kosul'] = ns['temiz'](r['kosul']); temiz.append(rr)
    os.makedirs(DOCS, exist_ok=True)
    rs = os.path.join(DOCS, 'salinim.json'); mf = os.path.join(DOCS, 'meta.json')
    rep = [r for r in (json.load(open(rs)) if os.path.exists(rs) else []) if r['hisse'] not in HD] + temiz
    rep.sort(key=lambda r: (r['hisse'] in BIST, r['hisse'], r['sira']))
    json.dump(rep, open(rs, 'w'), ensure_ascii=False, indent=1)
    meta = json.load(open(mf)) if os.path.exists(mf) else {'hisseler': {}}
    meta['guncelleme'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    for h in DUSEN: meta['hisseler'].pop(h, None)
    for h in H:
        meta['hisseler'][h] = dict(pazar='bist' if h in BIST else 'us', atr=p['hisseler'][h]['atr'], atr_tarih=p['ref'], plan=T, mod=p['hisseler'][h]['mod'],
                                   bilanco=p['hisseler'][h].get('bilanco', ''))
    meta['hisseler'] = dict(sorted(meta['hisseler'].items()))
    json.dump(meta, open(mf, 'w'), ensure_ascii=False, indent=1); cikti.append('docs/teknik/data/salinim.json + meta.json')
    # 4b) adetli salınım (yalnız artifact pano; repoya girmez): bu pazar adetli + diğer pazar önceki pano dosyasından ya da repodan
    ps = os.path.join(IS, 'pano_salinim.json')
    eski = [r for r in (json.load(open(ps)) if os.path.exists(ps) else rep) if r['hisse'] not in HD]
    if not any(r['hisse'] not in H for r in eski): eski = [r for r in rep if r['hisse'] not in H]
    PS = eski + rows; PS.sort(key=lambda r: (r['hisse'] in BIST, r['hisse'], r['sira']))
    json.dump(PS, open(ps, 'w'), ensure_ascii=False, indent=1); cikti.append('is/pano_salinim.json (adetli, pano)')
    pors = {h: p['hisseler'][h]['pozisyon']['porsiyon'] for h in H if p['hisseler'][h].get('pozisyon')}
    oto = {h: v for h, v in pors.items() if p['hisseler'][h]['pozisyon'].get('oto')}
    if pors:   # telefona yalnız elle verilmiş boylar gider; varsayılanı karar.js sinyal fiyatından kendisi hesaplar
        json.dump(dict(pors, oto=oto), open(os.path.join(IS, f'porsiyon_{pz}.json'), 'w'), indent=1); porsiyon_kutu(pz, {h: 0 if h in oto else v for h, v in pors.items()})   # 0: sabit boyu sil, varsayılana dön
    # 5) alarm listesi
    AL, gecti = [], []
    for h in H:
        o = p['hisseler'][h]; f0 = o.get('canli') or o['kapanis']      # plan'a 'canli' yazılırsa canlı fiyata göre elenir
        for x in o['alarmlar']:
            if (x['yon'] == 'cross_up' and x['fiyat'] <= f0) or (x['yon'] == 'cross_down' and x['fiyat'] >= f0):
                gecti.append(f"{h} {tr(x['fiyat'])}"); continue         # fiyat zaten ötesinde: kurulmaz
            AL.append(dict(x, sembol=sym(h), ad=x['ad'] + f" ({p['surum']} {T[8:10]}.{T[5:7]})"))
    if gecti: print('Fiyatın zaten ötesinde, alarm kurulmaz:', ', '.join(gecti))
    json.dump(AL, open(os.path.join(IS, f'alarmlar_{pz}.json'), 'w'), ensure_ascii=False, indent=1); cikti.append(f'is/alarmlar_{pz}.json ({len(AL)} alarm)')
    af = os.path.join(VERI, 'alarmlar.json'); ALL = [x for x in (json.load(open(af)) if os.path.exists(af) else []) if x['sembol'].split(':')[1] not in HD] + AL
    json.dump(ALL, open(af, 'w'), ensure_ascii=False, indent=1)
    dz = os.path.join(VERI, 'defter_dizin.json'); DZ = [x for x in (json.load(open(dz)) if os.path.exists(dz) else []) if not (x['tarih'] == T and x['pazar'] == pz)]
    DZ.append(dict(tarih=T, pazar=pz, surum=p['surum'], dosya=f"claude/defter/{T}_{pz}.md")); DZ.sort(key=lambda x: x['tarih'], reverse=True)
    json.dump(DZ, open(dz, 'w'), ensure_ascii=False, indent=1)
    # 6) haftalık defter bölümü
    po = os.path.join(IS, f'puan_ozet_{pz}.txt')
    md = [f"# Hafta {T} — {pz.upper()} (yöntem {p['surum']}; {p['ref']} kapanışı)\n"]
    md += merdiven_ust_satirlar(p) + [f"**Rejim:** {p['rejim']}\n", nakit_metin(nakit_durum(p)) + '\n']
    if p.get('birlikte'): md.append(p['birlikte'] + '\n')
    if p.get('notlar'): md.append(p['notlar'] + '\n')
    if os.path.exists(po): md.append('**Karne (`karne_net.py`):**\n```\n' + open(po).read().strip() + '\n```\n')
    if p.get('onceki_sonuclar'):
        md.append('**Geçen haftanın senaryo sonuçları:**\n'); md += [f"- {k}: {v[0]} — **{v[1]}**" for k, v in p['onceki_sonuclar'].items()]; md.append('')
    md.append('| Hisse | Kapanış | B (önce) | A | Çizgiler | Sigorta | Çekirdek stop | Bağlam |\n|---|---|---|---|---|---|---|---|')
    for r in TT:
        if r['hafta'] == T and r['hisse'] in H:
            o = p['hisseler'][r['hisse']]
            md.append(f"| {r['hisse']} | {tr(o['kapanis'])} | {tr(o['B']['tetik'])} altı → {o['B']['h1']} / {o['B']['h2']} | {tr(o['A']['tetik'])} üstü → {o['A']['h1']} / {o['A']['h2']} | {r['donus_bolgesi']} | {tr(o['sigorta'])} | {tr(o['stop'])} | {o['baglam']} |")
    md.append('\n**v1 bölgeleri (kontrol):** ' + ' — '.join(f"{h} {p['hisseler'][h]['v1']}" for h in H) + '\n')
    md.append('## Salınım emirleri\n\n| Hisse | Mod | Emir | Tip | Fiyat | Koşul | Kaynak |\n|---|---|---|---|---|---|---|')
    md += [f"| {r['hisse']} | {r['mod']} | {r['emir']} | {r['tip']} | {r['fiyat_metin']} | {r['kosul']} | {r['kaynak']} |" for r in rows]
    md += merdiven_tablo(p)
    if any(p['hisseler'][h].get('denge') for h in H):
        md.append('\n## Denge (gölge · v2.5 taslak, bilgi amaçlı)\n\nTicaret bölümü %50 hisse / %50 nakit; günlük kapanış eşiği geçerse dengelenir, çapa yenilenir.\n\n| Hisse | Çapa | SAT eşiği (kapanış) | AL eşiği (kapanış) | Bu hafta |\n|---|---|---|---|---|')
        for h in H:
            g_ = p['hisseler'][h].get('denge')
            if g_: md.append(f"| {h} | {tr(g_['capa'])} | ≥ {tr(g_['sat'])}" + (f" ×{g_['sat_adet']}" if g_['sat_adet'] else '') + f" | ≤ {tr(g_['al'])}" + (f" ×{g_['al_adet']}" if g_['al_adet'] else '') + " | " + (', '.join(f"{x['tip']} {tr(x['fiyat'])} ({x['tarih'][8:]}.{x['tarih'][5:7]})" for x in g_['yeni_olay']) or '—') + ' |')
    yol = os.path.join(IS, f"defter_{pz}_{T.replace('-','')}.md"); open(yol, 'w').write('\n'.join(md) + '\n'); cikti.append(yol.replace(KOK + '/', '') + f'  → Proje claude/defter/{T}_{pz}.md')
    kisa_defter(p, rows, rep, meta, DZ); izleme(meta, ALL)
    cikti += ['is/tahmin_defteri.md  → Proje claude/tahmin_defteri.md', 'is/izleme_listesi.md  → Proje claude/izleme_listesi.md']
    for l in merdiven_ust_satirlar(p): print(l.replace('**', ''))
    print(nakit_metin(nakit_durum(p)).replace('**', ''))
    if p.get('birlikte'): print(p['birlikte'].replace('**', ''))
    print('Üretildi:\n  ' + '\n  '.join(cikti))
    print('Repo değişiklikleri: teknik/veri/{bolgeler.csv,cizgiler.csv,pano_seviyeler.json,pano_tahminler.json,pano_fiyat_yedek.json}, docs/teknik/data/')
    if kontrol_yaz(KN.cikti_kontrol(p, VERI, DOCS, _defter_yolu(p)), uyari + _pozisyon_uyari(p)): sys.exit('Çıktı denetimi hatalı: commit etme, düzeltip yeniden yayinla.')


def merdiven_ust_satirlar(p):
    """4s / haftalık stop tetiklenen hisseler: defterin ve hissenin EN ÜSTÜNDE net SAT satırı (kullanıcı isteği)."""
    out = []
    for h, o in p['hisseler'].items():
        if not o.get('merdiven_ust'): continue
        e = next((e for e in o['emirler'] if e.get('merdiven') and not e.get('seviye')), {})
        out.append(f"### ⛔ {h}: {o['merdiven_ust']}" + (f" — {e['adet']} adet" if e.get('adet') else '') + f"\n{e.get('kaynak', '')}. {e.get('kosul', '')}\n")
    return out


def merdiven_tablo(p):
    H = [h for h, o in p['hisseler'].items() if o.get('merdiven')]
    if not H: return []
    md = ['\n## Stop merdiveni (v2.7, bağlayıcı)\n', 'Kapanış çizginin altında: 4 s → elde en fazla 1 porsiyon · haftalık (cuma) → tamamen çık · 15 dk ve 1 s yalnız uyarı. Çizgiler hareketli; anlık değer Pine "Claude Stop Merdiveni".\n',
          '| Hisse | 1 saat (uyarı) | 4 saat | Haftalık |', '|---|---|---|---|']
    for h in H:
        M = p['hisseler'][h]['merdiven']
        f = lambda k: (f"{M[k]['yontem']} {tr(M[k]['seviye'])}" + ((' **ALTINDA**' if M[k].get('gecerli', M[k]['alti']) else f" altında (eski kırılım {M[k].get('kirilim_kapanis')}, emir düşmez)") if M[k]['alti'] else '')) if k in M else '—'
        md.append(f"| {h} | {f('1s')} | {f('4s')} | {f('1H')} |")
    return md


HISSE_TABLO = [('BIENY', 'BIST', 'Yapı ürünleri (seramik)', 'BIST:XTAST'), ('RKLB', 'NASDAQ', 'Uzay / roket', 'NASDAQ:UFO'),
               ('CRWV', 'NASDAQ', 'Yapay zekâ bulut altyapısı', 'NASDAQ:SMH'), ('SGML', 'NASDAQ', 'Lityum madenciliği', 'AMEX:LIT'),
               ('SASA', 'BIST', 'Polyester / kimya', 'BIST:XKMYA'), ('SMRTG', 'BIST', 'Güneş enerjisi ekipmanı', 'BIST:XUSIN (zayıf vekil)'),
               ('MIATK', 'BIST', 'Yazılım / güvenlik', 'BIST:XBLSM'), ('WYFI', 'NASDAQ', 'Yapay zekâ veri merkezi (WhiteFiber)', 'NASDAQ:WGMI'),
               ('UAMY', 'NYSE', 'Antimon / kritik mineraller', 'AMEX:REMX'),
               ('THYAO', 'BIST', 'Havayolu', 'BIST:XULAS')]


def kisa_defter(p, rows, rep, meta, DZ):
    """claude/tahmin_defteri.md: dizin + son hafta (bu pazar adetli, diğer pazar repodan adetsiz) + karne. Her hafta baştan üretilir (kısa)."""
    T, pz = p['tarih'], p['pazar']
    md = [f"# Tahmin Defteri — kısa (otomatik, {T})\n",
          "`teknik/haftalik.py yayinla` her analizde bu dosyayı baştan üretir; elle düzenlenmez. Haftalık ayrıntı `claude/defter/<tarih>_<pazar>.md` dosyalarında (Proje), "
          "tablo verisi repoda (`teknik/veri/pano_tahminler.json`, `pano_seviyeler.json`, `docs/teknik/data/salinim.json`). 14.11.2026 öncesi: `claude/tahmin_defteri_arsiv.md`, `_arsiv_2.md`.\n",
          "## Dizin\n", "| Tarih | Pazar | Yöntem | Dosya |", "|---|---|---|---|"]
    md += [f"| {x['tarih']} | {x['pazar'].upper()} | {x['surum']} | `{x['dosya']}` |" for x in DZ[:12]]
    md += ['', f"## Güncel plan — {pz.upper()} ({T}, adetli)\n"] + merdiven_ust_satirlar(p) + [f"**Rejim:** {p['rejim']}\n", nakit_metin(nakit_durum(p)) + '\n',
           '| Hisse | Kapanış | Mod | B (önce) | A | Sigorta | Çekirdek stop | Gerçek durum |', '|---|---|---|---|---|---|---|---|']
    for h, o in p['hisseler'].items():
        md.append(f"| {h} | {tr(o['kapanis'])} | {o['mod']} | {tr(o['B']['tetik'])} altı → {o['B']['h1']} / {o['B']['h2']} | {tr(o['A']['tetik'])} üstü → {o['A']['h1']} / {o['A']['h2']} | {tr(o['sigorta'])} | {tr(o['stop'])} | {o.get('gercek','')} |")
    md += ['', '| Hisse | Emir | Tip | Fiyat | Koşul |', '|---|---|---|---|---|']
    md += [f"| {r['hisse']} | {r['emir']} | {r['tip']} | {r['fiyat_metin']} | {r['kosul']} |" for r in rows if r['sira'] > 0 and r['fiyat'] is not None]
    dg = {h: o['denge'] for h, o in p['hisseler'].items() if o.get('denge')}
    if dg:
        md += ['', '**Denge (gölge, v2.5 taslak):** ' + ' · '.join(f"{h} SAT ≥ {tr(x['sat'])} / AL ≤ {tr(x['al'])}" for h, x in dg.items())]
    diger = [r for r in rep if r['hisse'] not in p['hisseler']]
    if diger:
        md += ['', f"## Güncel plan — diğer pazar (repodan, adetsiz; plan tarihi {max(r['hafta'] for r in diger)})\n", '| Hisse | Emir | Tip | Fiyat | Koşul |', '|---|---|---|---|---|']
        md += [f"| {r['hisse']} | {r['emir']} | {r['tip']} | {r['fiyat_metin']} | {r['kosul']} |" for r in diger if r.get('fiyat') is not None]
    for k in ('abd', 'bist'):
        f = os.path.join(VERI, f'karne_{k}.txt')
        if os.path.exists(f): md += ['', '## ' + open(f).read().lstrip('# ').strip().replace('\n', '\n\n', 1)]
    open(os.path.join(IS, 'tahmin_defteri.md'), 'w').write('\n'.join(md) + '\n')


def izleme(meta, ALL):
    md = [f"# İzleme Listesi (otomatik, {meta['guncelleme'][:10]})\n",
          '`teknik/haftalik.py yayinla` her analizde baştan üretir. Pano: repo `docs/teknik/` (Telegram “📐 Teknik Plan”) ve artifact pano.\n',
          '## Hisseler\n', '| Hisse | Borsa | Sektör | Sektör ETF/endeksi | Mod | Plan | Bilanço |', '|---|---|---|---|---|---|---|']
    T0 = [x for x in HISSE_TABLO if x[1] == 'BIST'] + [(h, v.get('borsa') or '', v['ad'] + (' · aday' if v['rol'] == 'aday' else ''), (v['sek'] or ['—'])[0]) for h, v in LISTE.items()]
    for h, b, sek, etf in T0:
        m = meta['hisseler'].get(h, {})
        md.append(f"| {h} | {b} | {sek} | {etf} | {m.get('mod','')} | {m.get('plan','')} | {m.get('bilanco','') or '—'} |")
    md += ['', 'Endeksler: ABD `AMEX:SPY` + `CBOE:VIX`; BIST `BIST:XU100`. Sektör korelasyonu ayda bir (`ind.py` çıktısı `cor`).', '',
           '## Claude alarmları (adlarında “(v2.x …)” — haftalıkta `alarm-sil` ile silinir)\n', '| Sembol | Seviye | Yön | Ad |', '|---|---|---|---|']
    md += [f"| {x['sembol']} | {tr(x['fiyat'])} | {'↑' if x['yon'] == 'cross_up' else '↓'} | {x['ad']} |" for x in ALL]
    md += ['', '## Grafik', '', 'Bölgeler “Claude Kesişim Bölgeleri” Pine göstergesiyle (`USER;1a93bd48668a4240a5176742bd31f615`; geniş bölgeli eski çizim: “Claude Geniş Bölgeler”, `USER;c0eba2fd632b400fb67b22a734fbdffb`), layout Günlük_2. Grafikteki gösterge eski sürüme sabitlenebilir: kod güncellenince yeni sürüm gelmezse göstergeyi yeniden ekle.']
    open(os.path.join(IS, 'izleme_listesi.md'), 'w').write('\n'.join(md) + '\n')


SAYI = r'([\d.,]+)'


def sayi(x):
    """'1,234.5' / '104.11' / '31' → float (update_position.py İngilizce biçim basar: binlik ',' ondalık '.')."""
    return float(x.replace(',', ''))


def num(x):
    x = round(float(x), 6); return int(x) if x.is_integer() else x


def gunluk_indir(repo, no):
    """Bir iş akışı çalışmasının günlüğü (zip) → düz metin; alınamazsa boş (süresi dolmuş günlük)."""
    import io, zipfile
    b = subprocess.run(['gh', 'api', f'repos/{repo}/actions/runs/{no}/logs'], capture_output=True).stdout
    try: z = zipfile.ZipFile(io.BytesIO(b))
    except zipfile.BadZipFile: return ''
    return '\n'.join(z.read(n).decode('utf-8', 'replace') for n in sorted(z.namelist()) if n.endswith('.txt') and '/' not in n)


def pozisyon_oku(pazar, limit=300):
    """update-position*.yml günlüklerinin tamamından (önbellekli) işlemler + her hissenin son adedi + son nakit."""
    wf = 'update-position.yml' if pazar == 'abd' else 'update-position-bist.yml'
    R = 'ridvanylmz-code/portfolio-midas'
    ham = []                                    # yalnız REST (`gh api`): bulut oturumunda `gh run` komutları kapalı
    for sf in range(1, -(-limit // 100) + 1):
        r = subprocess.run(['gh', 'api', f'repos/{R}/actions/workflows/{wf}/runs?per_page=100&page={sf}'], capture_output=True, text=True)
        if r.returncode: sys.exit('gh erişimi yok: ' + r.stderr.strip()[:200])
        y = json.loads(r.stdout)['workflow_runs']; ham += y
        if len(y) < 100: break
    ham = [dict(databaseId=x['id'], createdAt=x['created_at'], conclusion=x['conclusion']) for x in ham[:limit]]
    onb = os.path.join(IS, 'loglar'); os.makedirs(onb, exist_ok=True)
    son, islem, nakit = {}, [], None
    for run in sorted(ham, key=lambda x: x['createdAt']):
        if run['conclusion'] != 'success': continue
        f = os.path.join(onb, f"{run['databaseId']}.txt")
        if os.path.exists(f): log = open(f).read()
        else:
            log = gunluk_indir(R, run['databaseId'])
            if log: open(f, 'w').write(log)
        gor, hisse = set(), None
        for l in log.splitlines():
            l = re.sub(r'^.*?\d{4}-\d\d-\d\dT[\d:.]+Z\s?', '', l)   # iş/adım/zaman öneki
            if l in gor: continue          # aynı mesaj birden çok adımda basılır
            gor.add(l)
            m = re.search(r'(ALIŞ|SATIŞ) ([A-Z0-9.]+): ' + SAYI + r' adet @ [\$₺]?' + SAYI, l)
            if m:
                hisse = m.group(2)
                islem.append(dict(zaman=run['createdAt'][:16], islem=m.group(1), hisse=hisse, adet=num(sayi(m.group(3))), fiyat=sayi(m.group(4))))
            if hisse:
                m = re.search(r'Yeni pozisyon: ' + SAYI + r' adet|Kalan: ' + SAYI + ' adet', l)
                if m: son[hisse] = num(sayi(m.group(1) or m.group(2)))
                if 'Pozisyon kapandı' in l: son[hisse] = 0
            m = re.search(r'Nakit: [\$₺]?' + SAYI, l)
            if m: nakit = sayi(m.group(1))
    return islem, son, nakit


def cmd_pozisyon(a):
    """Tüm iş akışı günlüklerinden güncel adetler (kesirli dahil); --since sonrası işlemler listelenir. gh erişimi gerekir."""
    islem, son, nakit = pozisyon_oku(a.pazar, a.limit)
    H = PAZAR[a.pazar]['hisseler']
    print(f'İşlemler ({a.since} sonrası):')
    for x in islem:
        if x['zaman'][:10] >= a.since: print(f"  {x['zaman']} {x['islem']:5} {x['hisse']:6} {x['adet']} @ {x['fiyat']}")
    print('\nSon adetler:', ', '.join(f'{h} {son.get(h, "?")}' for h in H))
    diger = {h: v for h, v in son.items() if h not in H and v}
    if diger: print('Listede olmayan pozisyonlar:', diger)
    eksik = [h for h in H if h not in son]
    if eksik: print('Günlüklerde bulunamadı (elle doğrula):', eksik)
    print('Nakit:', nakit)
    json.dump(dict(islemler=islem, son=son, nakit=nakit, tarih=str(dt.date.today())),
              open(os.path.join(IS, f'pozisyon_{a.pazar}.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'→ teknik/is/pozisyon_{a.pazar}.json (analiz bu dosyadan adetleri doldurur)')


PANO = '5a31454e-0a09-4261-a2f4-20a40799b522'
ANAHTAR = os.path.join(IS, 'claude_anahtar.txt')


def cmd_hesaplar(a):
    """Dört hesabın adet ve nakdi: özel kutudan (docs/defter/data/claude_kutu.json, yalnız okuma). Sonuç teknik/is/hesaplar.json; commit edilmez."""
    if not os.path.exists(ANAHTAR):
        sys.exit(f'Anahtar yok. Önce özel panodan oku: db_get slug {PANO} path ozel/claude_anahtar → data.anahtar değerini {ANAHTAR} dosyasına yaz (commit etme, sohbete yazma).')
    sys.path.insert(0, os.path.join(os.path.dirname(KOK), 'scripts')); import claude_kutu
    k = claude_kutu.ac(json.load(open(os.path.join(os.path.dirname(KOK), 'docs', 'defter', 'data', 'claude_kutu.json'))), open(ANAHTAR).read())
    json.dump(k, open(os.path.join(IS, 'hesaplar.json'), 'w'), ensure_ascii=False, indent=1)
    print(f"Kutu: {k['at']} (UTC)")
    for ad, h in k['hesaplar'].items():
        if a.pazar and (h['para'] == 'USD') != (a.pazar == 'abd'): continue
        print(f"\n{ad} · nakit {h['nakit'] if h['nakit'] is not None else '?'} {h['para']}" + (f" · {h['tarih']} raporu" if h.get('tarih') else ''))
        for t, x in sorted(h['adet'].items()): print(f"  {t:6} {num(x['adet'])} adet · maliyet {x['maliyet']}")
    print('→ teknik/is/hesaplar.json')



def pano_dosyalar(T, pz):
    """(yol, asset adı, dataset) — pano panosuna giden dosyalar."""
    return [(os.path.join(IS, 'pano_salinim.json'), 'pano_salinim.json', 'salinim'),
            (os.path.join(VERI, 'pano_seviyeler.json'), 'seviyeler.json', 'seviyeler'),
            (os.path.join(VERI, 'pano_tahminler.json'), 'tahminler.json', 'tahminler'),
            (os.path.join(VERI, 'pano_fiyat_yedek.json'), 'pano_fiyat_yedek.json', 'fiyat_yedek'),
            (os.path.join(IS, 'izleme_listesi.md'), 'izleme_listesi.txt', 'izleme_listesi'),
            (os.path.join(IS, f"defter_{pz}_{T.replace('-', '')}.md"), f'defter_{T}_{pz}.txt', f'defter-{T}-{pz}')]


def cmd_pano(a):
    """1. adım (yalnız --plan): upload_asset için dosya listesi. 2. adım (--yukleme + --surumler): tek db_write için ops."""
    p = json.load(open(a.plan)); T, pz = p['tarih'], p['pazar']; F = pano_dosyalar(T, pz)
    eksik = [y for y, *_ in F if not os.path.exists(y)]
    if eksik: sys.exit('Eksik dosya (önce yayinla): ' + ', '.join(eksik))
    if not a.yukleme:
        up = [dict(path=y, name=n) for y, n, _ in F]
        json.dump(up, open(os.path.join(IS, 'pano_yukle.json'), 'w'), ensure_ascii=False, indent=1)
        print(f'1) upload_asset slug {PANO} files =\n' + json.dumps(up, ensure_ascii=False))
        print(f'2) db_list slug {PANO} collection datasets as_file=true   (+ varsa db_get data/porsiyon/{pz} as_file)')
        print(f'3) python3 teknik/haftalik.py pano --plan {a.plan} --yukleme <upload_asset sonucu (dosya ya da JSON)> --surumler <db_list dosyası> [--porsiyon-surum N]')
        return
    yk = open(a.yukleme).read() if os.path.exists(a.yukleme) else a.yukleme
    yk = json.loads(yk[yk.find('{') if yk.lstrip()[:1] != '[' else yk.find('['):])
    yk = yk.get('assets') or yk.get('files') or yk.get('results') or yk if isinstance(yk, dict) else yk
    url = {x['name']: x['url'] for x in yk if x.get('url')}
    ds = {r['id']: r for r in db_satirlar(a.surumler)} if a.surumler else {}
    simdi = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); upd = dict(at=simdi, by='Claude')
    ops = []
    for y, n, d in F:
        if n not in url: sys.exit(f'Yükleme sonucunda {n} yok')
        if d.startswith('defter-'):
            ops.append(dict(op='set', path=f'datasets/{d}', data=dict(
                title=f"Defter {pz.upper()} {T[8:10]}.{T[5:7]}.{T[:4]}", fixed=True, updated=upd,
                description='Haftalık/ara analiz defteri: karne, senaryo sonuçları, seviye tablosu ve adetli salınım emirleri.',
                source=dict(kind='file', url=url[n], name=n, format='text')), **({'ifVersion': ds[d]['version']} if d in ds else {})))
        else:
            if d not in ds: sys.exit(f'datasets/{d} sürümü yok: --surumler db_list dosyası ver')
            src = dict(ds[d]['data'].get('source') or {}); src.update(kind='file', url=url[n], name=n)
            ops.append(dict(op='update', path=f'datasets/{d}', ifVersion=ds[d]['version'],
                            data=dict(source=src, updated=upd if d in ('izleme_listesi',) else f"{T} ({pz.upper()} {'haftalık' if pz == 'abd' else 'ara güncelleme'})")))
    ops.append(dict(op='set', path=f'data/defter_dizin/{T}_{pz}', data=dict(
        tarih=T, pazar=pz.upper(), baslik='ABD haftalık' if pz == 'abd' else 'BIST ara güncelleme', dataset=f'defter-{T}-{pz}')))
    pf = os.path.join(IS, f'porsiyon_{pz}.json')
    if os.path.exists(pf):
        o = dict(op='merge', path=f'data/porsiyon/{pz}', data=json.load(open(pf)))
        sf = os.path.join(IS, f'porsiyon_surum_{pz}.txt')
        v = a.porsiyon_surum or (int(open(sf).read()) if os.path.exists(sf) else None)
        if v: o['ifVersion'] = v
        ops.append(o)
    out = os.path.join(IS, 'pano_ops.json'); json.dump(ops, open(out, 'w'), ensure_ascii=False, indent=1)
    print(f'db_write slug {PANO} ops = (teknik/is/pano_ops.json, {len(ops)} işlem)\n' + json.dumps(ops, ensure_ascii=False))
    print('Not: data/defter_dizin/<aynı tarih> zaten varsa ve ret gelirse o op\'a ifVersion ekle.')


def cmd_alarm_sil(a):
    t = json.loads(open(a.liste).read()); t = json.loads(t[0]['text']) if isinstance(t, list) else t
    H = PAZAR[a.pazar]['hisseler']
    ids = [x['alert_id'] for x in t['alerts'] if re.search(r'\(v2\.\d', x.get('name') or '') and any(x['symbol'].endswith(':' + h) for h in H)]
    print(json.dumps(ids))


def _alarm_anahtar(sembol, yon, fiyat, ad):
    """Aynı alarm mı? Sembol + yön + fiyat (2 hane) + emir metni (sondaki '(v2.x GG.AA)' etiketi hariç)."""
    ad = re.sub(r'\s*\(v\d+\.\d+[^)]*\)\s*$', '', ad or '').strip()
    return (sembol.split(':')[-1], yon, round(float(fiyat), 2), ad)


# (dosya, son yüklenenin özeti, TradingView kimliği, ad, bölgeli mi). İkincisi geçici: Rıdvan "bir süre" ikisini de istiyor (28.12.2026)
PINE = [('bolgeler.pine', 'pine_son.sha', 'USER;1a93bd48668a4240a5176742bd31f615', 'Claude Kesişim Bölgeleri', False),
        ('genis_bolgeler.pine', 'pine_genis_son.sha', 'USER;c0eba2fd632b400fb67b22a734fbdffb', 'Claude Geniş Bölgeler', True)]


def pine_yaz():
    import pine
    os.makedirs(IS, exist_ok=True)
    for f, _, _, _, bolgeli in PINE:
        with open(os.path.join(IS, f), 'w', encoding='utf-8') as d: d.write(pine.kod(os.path.join(VERI, 'bolgeler.csv'), os.path.join(VERI, 'cizgiler.csv'), bolgeli))
    return ['is/' + x[0] for x in PINE]


def cmd_pine_kontrol(a):
    """İki göstergenin kaynağı repodaki csv'lerden üretilir (is/*.pine); TradingView'den okunmaz (madde 5).
    Son yüklenenlerin özeti veri/pine_*son.sha'da: aynıysa update-pine-script çağrısı atlanır."""
    import hashlib
    pine_yaz()
    for f, sha, kimlik, ad, _ in PINE:
        sf = os.path.join(VERI, sha)
        with open(os.path.join(IS, f), encoding='utf-8') as d: oz = hashlib.sha256(re.sub(r'(?m)^ANALIZ = ".*"$', '', d.read()).encode()).hexdigest()
        if a.kaydet:
            if a.kaydet in ('hepsi', f):
                with open(sf, 'w') as d: d.write(oz + '\n')
                print(f'Kaydedildi: veri/{sha} (commit et)')
            continue
        eski = open(sf).read().strip() if os.path.exists(sf) else ''
        print(f'{ad}: ' + ('DEĞİŞMEDİ → update-pine-script ATLA (0 çağrı)' if oz == eski else
              f'DEĞİŞTİ → update-pine-script {kimlik} ← is/{f} (1 çağrı; get-pine-script-source ÇAĞIRMA), sonra pine-kontrol --kaydet {f}'))


def cmd_alarm_fark(a):
    """Yalnız değişen alarmları sil/kur (madde 2). Aynı kalan aktif alarma dokunulmaz → MCP çağrısı harcanmaz."""
    t = json.loads(open(a.liste).read()); t = json.loads(t[0]['text']) if isinstance(t, list) else t
    pz = a.pazar; H = PAZAR[pz]['hisseler']
    if pz == 'abd':        # listeden düşen hissenin eski Claude alarmı da silinir
        with open(os.path.join(VERI, 'emirler.csv')) as f: H = sorted(set(H) | {x.split(',')[2] for x in f.read().splitlines()[1:]} - BIST)
    yeni = json.load(open(a.yeni or os.path.join(IS, f'alarmlar_{pz}.json')))
    simdi = dt.datetime.now(dt.timezone.utc)
    mevcut, sil = {}, []
    for x in t.get('alerts', []):
        if not re.search(r'\(v\d+\.\d', x.get('name') or ''): continue           # yalnız Claude alarmları
        if not any((x.get('symbol') or '').endswith(':' + h) for h in H): continue
        k = _alarm_anahtar(x['symbol'], x.get('condition_type'), x.get('threshold') or 0, x.get('name'))
        bitis = x.get('expiration') or x.get('expires_at')
        az_kaldi = False
        if bitis:
            try: az_kaldi = (dt.datetime.fromisoformat(str(bitis).replace('Z', '+00:00')) - simdi).days < a.min_gun
            except ValueError: pass
        if x.get('active') is False or az_kaldi or k in mevcut: sil.append(x['alert_id'])   # çalmış / süresi bitiyor / kopya
        else: mevcut[k] = x['alert_id']
    hedef = {_alarm_anahtar(y['sembol'], y['yon'], y['fiyat'], y['ad']): y for y in yeni}
    sil += [i for k, i in mevcut.items() if k not in hedef]
    kur = [y for k, y in hedef.items() if k not in mevcut]
    kalan = len(hedef) - len(kur)
    json.dump(sil, open(os.path.join(IS, f'alarm_sil_{pz}.json'), 'w'))
    json.dump(kur, open(os.path.join(IS, f'alarm_kur_{pz}.json'), 'w'), ensure_ascii=False, indent=1)
    cagri = (1 if sil else 0) + len(kur)
    print(f'Aynı kalan (dokunma): {kalan} · Sil: {len(sil)} (tek delete-alert) · Kur: {len(kur)} (create-alert, her biri 1)')
    print(f'MCP çağrısı (list hariç): {cagri} · eski yöntemle: {1 + len(hedef)} · kazanç: {1 + len(hedef) - cagri}')
    print(f'sil → is/alarm_sil_{pz}.json {json.dumps(sil)}\nkur → is/alarm_kur_{pz}.json')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='k', required=True)
    x = sp.add_parser('veri'); x.add_argument('--klasor'); x.add_argument('--yarim-tut', action='store_true', help='seans açıkken bugünün yarım barını kırpma')
    x = sp.add_parser('puan'); x.add_argument('--pazar', required=True, choices=PAZAR); x.add_argument('--analiz'); x.add_argument('--n', type=int, default=500); x.add_argument('--eski', action='store_true', help='27.12.2026 öncesi bölge isabeti (puan.py)')
    x = sp.add_parser('analiz'); x.add_argument('--pazar', required=True, choices=PAZAR); x.add_argument('--cfg', required=True); x.add_argument('--tarih', required=True); x.add_argument('--porsiyon', help='db_get data/porsiyon/<pazar> as_file çıktısı ya da {hisse: adet} JSON')
    x = sp.add_parser('yayinla'); x.add_argument('--plan', required=True)
    x = sp.add_parser('kontrol', help='bağlayıcı kuralların denetimi'); x.add_argument('--plan', required=True); x.add_argument('--duzelt', action='store_true', help='gevşeyen stopu eskisine çek (stop + emir + alarm + not), risk-off alım emirlerini kaldır')
    x = sp.add_parser('pozisyon'); x.add_argument('--pazar', required=True, choices=PAZAR); x.add_argument('--since', default='0000'); x.add_argument('--limit', type=int, default=300)
    x = sp.add_parser('hesaplar', help='dört hesabın adet ve nakdi (özel kutu)'); x.add_argument('--pazar', choices=PAZAR)
    x = sp.add_parser('pano'); x.add_argument('--plan', required=True); x.add_argument('--yukleme'); x.add_argument('--surumler'); x.add_argument('--porsiyon-surum', type=int)
    x = sp.add_parser('alarm-sil'); x.add_argument('--liste', required=True); x.add_argument('--pazar', required=True, choices=PAZAR)
    x = sp.add_parser('alarm-fark', help='yalnız değişen alarmları sil/kur'); x.add_argument('--liste', required=True); x.add_argument('--pazar', required=True, choices=PAZAR)
    x.add_argument('--yeni', help='varsayılan is/alarmlar_<pazar>.json'); x.add_argument('--min-gun', type=int, default=8, help='süresi bu kadar günden az kalan alarm yenilenir')
    x = sp.add_parser('pine-kontrol', help='Pine değişti mi? değişmediyse update-pine-script atlanır'); x.add_argument('--kaydet', nargs='?', const='hepsi', choices=['hepsi'] + [p[0] for p in PINE], help='update başarılı olduktan sonra; dosya adı verilirse yalnız o')
    a = ap.parse_args(); os.makedirs(IS, exist_ok=True)
    if not os.environ.get('CI'): subprocess.run(['git', '-C', REPO, 'config', 'core.hooksPath', '.githooks'], check=False)   # push öncesi denetim (gonder_kontrol.py)
    {'veri': cmd_veri, 'puan': cmd_puan, 'analiz': cmd_analiz, 'yayinla': cmd_yayinla, 'kontrol': cmd_kontrol, 'pozisyon': cmd_pozisyon, 'hesaplar': cmd_hesaplar, 'pano': cmd_pano, 'alarm-sil': cmd_alarm_sil,
     'alarm-fark': cmd_alarm_fark, 'pine-kontrol': cmd_pine_kontrol}[a.k](a)
