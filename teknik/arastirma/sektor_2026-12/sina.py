"""Sektör kuralı sınaması (SINAMA.md ön kaydı). python3 sina.py veri.json.gz → sonuc.json + ekran.
Yuva modeli: 3 yuva, her biri sermayenin 1/3'ü (haftalık eşit ağırlık); masraf giriş ve çıkışta yuva tutarının %0,30'u."""
import gzip, json, os, sys
import numpy as np, pandas as pd

MASRAF, YUVA = .003, 3
BENCH = {'abd': 'SPY', 'bist': 'XU100'}
RNG = np.random.default_rng(20261227)


def oku(yol, pazar):
    d = json.load(gzip.open(yol, 'rt')); b = BENCH[pazar]
    S = {s: pd.Series(x['c'], index=pd.to_datetime(x['d'])) for s, x in d.items() if s != 'FRENCH12' and (x['src'][0] == 'y') == (pazar == 'abd')}
    S = {s: x[~x.index.duplicated(keep='last')] for s, x in S.items()}
    P = pd.DataFrame(S).reindex(S[b].index).sort_index()
    return P.ffill(limit=5).drop(columns=b), P[b]


def trend(c):
    """0–7 puan; hepsi o günün kapanışına kadar olan veriyle. Haftalık ortalama: tamamlanmış haftalar + içinde bulunulan haftanın son kapanışı."""
    c = c.dropna(); e = lambda n: c.ewm(span=n, adjust=False).mean(); m = lambda n: c.rolling(n).mean()
    w = c.groupby(c.index.to_period('W-FRI')).last(); we, wm = w.ewm(span=20, adjust=False).mean(), w.rolling(50).mean()
    son = c.groupby(c.index.to_period('W-FRI')).tail(1).index                      # yalnız hafta sonu kapanışlarında okunur
    X = pd.DataFrame({'a': c > e(20), 'b': e(20) > e(50), 'c': c > m(50), 'd': m(50) > m(200), 'e': c > m(200)}).loc[son]
    X['f'] = (w > we).to_numpy(); X['g'] = (we > wm).to_numpy()
    p = X.sum(axis=1).astype(float); p[m(200).loc[son].isna() | wm.isna().to_numpy()] = np.nan
    return p


def hazirla(P, b, haric=()):
    P = P[[s for s in P if s not in haric]]
    g = sum((P / P.shift(n) - 1).sub(b / b.shift(n) - 1, axis=0) for n in (63, 126, 252)) / 3
    T = pd.DataFrame({s: trend(P[s]) for s in P})
    kar = b.groupby(b.index.to_period('W-FRI')).tail(1).index
    G, T = g.reindex(kar), T.reindex(kar)
    ok = (G.notna() & T.notna()); bas = ok.sum(axis=1).ge(8).idxmax()
    ii = np.array([b.index.get_loc(t) for t in kar if t >= bas]); ii = ii[ii + 1 < len(b)]     # işlem: karardan sonraki gün kapanışı
    kar, ex = b.index[ii], b.index[ii + 1]
    W = (P.loc[ex].shift(-1).to_numpy() / P.loc[ex].to_numpy() - 1)[:-1]; B = (b.loc[ex].shift(-1).to_numpy() / b.loc[ex].to_numpy() - 1)[:-1]
    return dict(ad=list(P), G=G.loc[kar].to_numpy()[:-1], T=T.loc[kar].to_numpy()[:-1], W=W, B=B, t=ex[:-1])


def kural(D, al=(3, 5), cik=(6, 3)):
    """Her hafta yuvalardaki sektör (−1 boş)."""
    n = len(D['B']); Y = np.full((n, YUVA), -1); el = [-1] * YUVA
    for i in range(n):
        g, t = D['G'][i], D['T'][i]; ok = np.isfinite(g) & np.isfinite(t) & np.isfinite(D['W'][i])
        sira = np.full(len(g), 999); o = np.argsort(-np.where(ok, g, -9e9)); sira[o[:ok.sum()]] = np.arange(1, ok.sum() + 1)
        el = [s if s >= 0 and ok[s] and sira[s] <= cik[0] and t[s] >= cik[1] else -1 for s in el]
        for s in o[:min(al[0], ok.sum())]:
            if t[s] >= al[1] and s not in el and -1 in el: el[el.index(-1)] = s
        Y[i] = el
    return Y


def getiri(D, Y, bos_endeks=False):
    n = len(Y); W = np.nan_to_num(D['W']); r = np.zeros(n)
    for k in range(YUVA):
        y = Y[:, k]; dolu = y >= 0; o = np.r_[-1, y[:-1]]
        r += np.where(dolu, W[np.arange(n), y], D['B'] if bos_endeks else 0) / YUVA
        r -= ((y != o) * ((y >= 0) * 1. + (o >= 0) * 1.)) * MASRAF / YUVA
    return r


def rastgele(D, Y, N=2000):
    """Aynı yuva, aynı giriş/çıkış haftaları; sektör o an verisi olan ve başka yuvada olmayanlardan rastgele."""
    n = len(Y); sp = []
    for k in range(YUVA):
        y = Y[:, k]; b = 0
        for i in range(1, n + 1):
            if i == n or y[i] != y[b]:
                if y[b] >= 0: sp.append((b, i, k))
                b = i
    sp.sort(); ok = np.isfinite(D['G']) & np.isfinite(D['T']) & np.isfinite(D['W']); out = []
    for _ in range(N):
        R = np.full_like(Y, -1)
        for b, e, k in sp:
            dolu = set(R[b:e].ravel()); a = [s for s in np.where(ok[b:e].all(axis=0))[0] if s not in dolu]
            onc = R[b - 1, k] if b else -1; a = [s for s in a if s != onc] or a
            if a: R[b:e, k] = RNG.choice(a)
        out.append(sharpe(getiri(D, R)))
    return np.array(out)


def sharpe(r): return float(r.mean() / r.std(ddof=1) * 52 ** .5)


def ozet(r):
    k = np.cumprod(1 + r); return dict(yillik=round((k[-1] ** (52 / len(r)) - 1) * 100, 1), dusus=round(float((k / np.maximum.accumulate(np.r_[1, k])[1:] - 1).min()) * 100, 1), sharpe=round(sharpe(r), 2))


def islem(Y): return int(sum((Y[1:, k] != Y[:-1, k]).sum() for k in range(YUVA)))


def main(yol):
    S = {}
    for pz in ('abd', 'bist'):
        D = hazirla(*oku(yol, pz)); Y = kural(D); r = getiri(D, Y); n = len(r); h = n // 2; R = rastgele(D, Y)
        s1 = sharpe(r[:h]) > sharpe(D['B'][:h]), sharpe(r[h:]) > sharpe(D['B'][h:]); yz = float((R < sharpe(r)).mean() * 100)
        X = dict(donem=[str(D['t'][0].date()), str(D['t'][-1].date())], hafta=n, sektor=len(D['ad']), dolu=round(float((Y >= 0).mean()) * 100), islem_yil=round(islem(Y) / n * 52, 1),
                 kural=ozet(r), endeks=ozet(D['B']), yari=[dict(bas=str(D['t'][a].date()), kural=ozet(r[a:b]), endeks=ozet(D['B'][a:b])) for a, b in ((0, h), (h, n))],
                 rastgele=dict(yuzdelik=round(yz, 1), medyan=round(float(np.median(R)), 2), p95=round(float(np.quantile(R, .95)), 2)),
                 sart1=[bool(x) for x in s1], sart2=yz >= 95, gecti=bool(all(s1) and yz >= 95),
                 bilgi=dict(bos_endekste=ozet(getiri(D, Y, True)), son5=dict(kural=ozet(r[-260:]), endeks=ozet(D['B'][-260:])),
                            esit_sektor=ozet(np.nanmean(np.where(np.isfinite(D['G']), D['W'], np.nan), axis=1)),
                            duyarlilik={f'al{a}/{t} cik{c}/{u}': ozet(getiri(D, kural(D, (a, t), (c, u))))['sharpe'] for a in (2, 3) for t in (4, 5, 6) for c in (5, 6, 8) for u in (2, 3)}))
        if pz == 'abd':
            Z = hazirla(*oku(yol, pz), haric=('XLF',)); X['bilgi']['bankasiz'] = ozet(getiri(Z, kural(Z)))
        S[pz] = X
    json.dump(S, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sonuc.json'), 'w'), ensure_ascii=False, indent=1); return S


if __name__ == '__main__': print(json.dumps(main(sys.argv[1]), ensure_ascii=False, indent=1))
