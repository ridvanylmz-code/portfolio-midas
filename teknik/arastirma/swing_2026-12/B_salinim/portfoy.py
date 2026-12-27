"""Eşzamanlı en fazla N pozisyonlu portföy; eşit ağırlık (özsermaye/N) ya da oynaklık boyu (risk/ATR%). Aynı gün dolanlardan rastgele seçilir."""
from motor import *
def fiyatlar(S, g, sinav, bas=None):
    P = {}
    for s in S:
        d = oku(s, sinav)
        if d is not None: P[s] = d.set_index('t').c
    return pd.DataFrame(P).sort_index()
def portfoy(X, C, g, N=8, boy=None, tohum=0, tl=None):
    """X: işlemler (tek kural, üst üste binmeyen). boy: None = 1/N; sayı = 1 ATR hareketin özsermayeye etkisi % (ağırlık=min(boy/ATR%,1/N*1.5))."""
    q = np.random.default_rng(tohum); m = maliyet(None, g)/100; T = C.index; F = C.ffill().values; kol = {s: i for i, s in enumerate(C.columns)}; gi = {t: i for i, t in enumerate(T)}
    X = X.assign(i=X.t.map(gi), j=X.e.map(gi), q=q.random(len(X))).sort_values(['i', 'q']); G = dict(list(X.groupby('i'))); nak = 1.0; ac = []; E = np.ones(len(T)); M = np.zeros(len(T)); alinan = 0; n0 = X.i.min()
    for i in range(n0, len(T)):
        eq0 = E[i-1] if i else 1.0
        for w in (G[i].itertuples() if i in G else []):         # girişler önce: aynı gün boşalan yer kullanılmaz
            if len(ac) >= N: break
            a = min(eq0/N if boy is None else eq0*min(boy/w.atrp, 1.5/N), nak/(1+m))
            if a <= 0: break
            nak -= a*(1+m); ac.append((w.j, kol[w.s], a/w.g, w.x)); alinan += 1
        k = []
        for p in ac:
            if p[0] <= i: nak += p[2]*p[3]*(1-m)
            else: k.append(p)
        ac = k; v = sum(p[2]*F[i, p[1]] for p in ac); E[i] = nak+v; M[i] = v/E[i]
    E = pd.Series(E, T)[n0:]; return E, M[n0:].mean(), alinan
def olc(E):
    r = E.pct_change().dropna(); y = len(E)/252; return 100*((E.iloc[-1]/E.iloc[0])**(1/y)-1), 100*(E/E.cummax()-1).min(), r.mean()/r.std()*252**.5
def altut(C, bas):
    R = C.ffill(limit=5).pct_change(fill_method=None); R = R[R.index >= bas]; R = R.where(R.abs() < 1); return (1+R.mean(axis=1).fillna(0)).cumprod()
def rapor(X, C, g, N=8, boy=None, K=5):
    Z = [portfoy(X, C, g, N, boy, t) for t in range(K)]; o = np.array([olc(z[0]) for z in Z]).mean(0); return dict(yil=o[0], dusus=o[1], sharpe=o[2], piyasada=100*np.mean([z[1] for z in Z]), islem_yil=np.mean([z[2]/(len(z[0])/252) for z in Z]))
