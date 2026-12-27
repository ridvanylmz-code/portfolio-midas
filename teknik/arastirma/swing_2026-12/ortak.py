"""Ortak veri + ölçüm motoru (bütün ajanlar bunu kullanır; değiştirme, gerekiyorsa kendi klasöründe genişlet).

DÖNEM KİLİDİ: yukle(..., sinav=False) sınav dönemini HİÇ vermez.
  saatlik: geliştirme < 2026-03-01 <= sınav   | günlük: geliştirme < 2022-01-01 <= sınav
Gruplar: ON (Rıdvan'ın 10 hissesi), OYNAK (ABD yüksek oynaklık), SP, BIST100.
"""
import os, functools, numpy as np, pandas as pd
from numba import njit
K = os.path.dirname(os.path.abspath(__file__)); KES = {'h1': '2026-03-01', 'd1': '2022-01-01'}
ON = ['BIST_BIENY','BIST_SASA','BIST_SMRTG','BIST_MIATK','BIST_THYAO','ABD_RKLB','ABD_CRWV','ABD_SGML','ABD_WYFI','ABD_UAMY']
_oy = ['_'.join(x.strip().split(',')) for x in open(f'{K}/oynak.csv')]
BOZUK = ['ABD_BNY','ABD_IP','BIST_ENTRA']
ENDEKS = BOZUK + ['ABD_'+x for x in 'SPY QQQ IWM SMH LIT REMX UFO WGMI ^VIX'.split()] + ['BIST_XU100']
def liste(g):
    H = sorted(f[:-4] for f in os.listdir(f'{K}/h1'))
    if g == 'ON': return ON
    if g == 'OYNAK': return [x for x in _oy if x in H and x not in ON]
    if g == 'BIST100': return [x for x in H if x.startswith('BIST_') and x not in ON + ENDEKS]
    if g == 'SP': return [x for x in H if x.startswith('ABD_') and x not in ON + ENDEKS + _oy]
def _temiz(d):
    d = d.dropna(subset=['o','h','l','c']); d = d[(d[['o','h','l','c']] > 0).all(axis=1)].copy()
    d['h'] = d[['o','h','l','c']].max(axis=1); d['l'] = d[['o','h','l','c']].min(axis=1); return d.drop_duplicates('t')
def yukle(s, ara='h1', sinav=False):
    """DataFrame t,o,h,l,c,v (t: yerel borsa saati, barın AÇILIŞI). sinav=True yalnız kural dondurulduktan sonra, bir kez."""
    d = _temiz(pd.read_csv(f'{K}/{ara}/{s}.csv')); d['t'] = pd.to_datetime(d.t)
    if not sinav: d = d[d.t < KES[ara]]
    return d.sort_values('t').reset_index(drop=True)
def gunluk(h1):
    """Saatlikten günlük bar + o günün ilk/son saatlik bar indeksi (i0,i1)."""
    g = h1.assign(g=h1.t.dt.normalize(), i=np.arange(len(h1))).groupby('g')
    d = g.agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),v=('v','sum'),i0=('i','first'),i1=('i','last')).reset_index().rename(columns={'g':'t'})
    d['atr'] = atr(d); return d
def atr(d, n=14):
    pc = d.c.shift(); tr = np.maximum(d.h-d.l, np.maximum((d.h-pc).abs(), (d.l-pc).abs())); return tr.ewm(alpha=1/n, adjust=False).mean()
@njit(cache=True)
def limit_islem(o,h,l,c,i0,i1,yon,sev,hedef,stop,azami):
    """sev'e limit emir (yon +1 al / -1 sat-açığa). i0..i1 barlarında dolar (açılış ötesindeyse açılıştan).
    hedef/stop: FİYAT. Dolduğu barda yalnız stop sayılır; aynı barda ikisi varsa stop. azami bar sonra kapanıştan çık.
    Döner: dolum bar (-1 dolmadı), çıkış bar, giriş fiyatı, çıkış fiyatı."""
    n=len(c); f=-1; g=0.0
    for i in range(i0,min(i1,n-1)+1):
        if (yon>0 and l[i]<=sev) or (yon<0 and h[i]>=sev):
            f=i; g=min(o[i],sev) if yon>0 else max(o[i],sev); break
    if f<0: return -1,-1,0.0,0.0
    if (yon>0 and g<=stop) or (yon<0 and g>=stop): return -1,-1,0.0,0.0   # boşlukla stop ötesinde açıldı: emir girilmez
    if (yon>0 and l[f]<=stop) or (yon<0 and h[f]>=stop): return f,f,g,stop
    for i in range(f+1,min(f+azami,n-1)+1):
        if yon>0:
            if o[i]<=stop: return f,i,g,o[i]
            if o[i]>=hedef: return f,i,g,o[i]
            if l[i]<=stop: return f,i,g,stop
            if h[i]>=hedef: return f,i,g,hedef
        else:
            if o[i]>=stop: return f,i,g,o[i]
            if o[i]<=hedef: return f,i,g,o[i]
            if h[i]>=stop: return f,i,g,stop
            if l[i]<=hedef: return f,i,g,hedef
    e=min(f+azami,n-1); return f,e,g,c[e]
def olay(h1, g, r, sevler, tp=1.5, sl=0.75, gun=5, azami_gun=5, kontrol=4, rng=None):
    """r günü kapanışında bilinen seviyelere (sevler) sonraki `gun` gün limit emir. Altta al, üstte sat.
    Her gerçek seviyeye aynı gün, aynı yönde, uzaklığı ±[0,35..1] ATR kaydırılmış `kontrol` adet sahte seviye.
    Satır: (gerçek mi, yön, uzaklık ATR, r, dolum bar, çıkış bar, pnl ATR, pnl %)"""
    o,h,l,c=[h1[k].values for k in 'ohlc']; A=g.atr.values[r]; p=g.c.values[r]; out=[]
    if r+1>=len(g): return out
    i0=int(g.i0.values[r+1]); i1=int(g.i1.values[min(r+gun,len(g)-1)]); bpg=max(1,int(round((g.i1.values[r]-g.i0.values[max(0,r-9)]+1)/min(10,r+1))))
    rng=rng or np.random.default_rng(r)
    for s in sevler:
        d=(s-p)/A
        if not np.isfinite(d) or abs(d)<.1 or abs(d)>4: continue
        y=-1 if d>0 else 1; D=[d]
        for _ in range(kontrol):
            for _ in range(20):
                x=d+rng.uniform(.35,1)*rng.choice([-1,1])
                if x*d>0 and abs(x)>=.1: D.append(x); break
        for j,x in enumerate(D):
            L=p+x*A; f,e,gi,ci=limit_islem(o,h,l,c,i0,i1,y,L,L+y*tp*A,L-y*sl*A,azami_gun*bpg)
            if f>=0: out.append((j==0,y,x,r,f,e,y*(ci-gi)/A,100*y*(ci-gi)/gi))
    return out
SUT=['gercek','yon','uzak','r','f','e','atr','yuzde']
def ozet(X, deger='atr', hafta='t', B=1000):
    """gerçek − sahte farkı, takvim haftası blok bootstrap. X: SUT + hafta sütunu (Timestamp) [+ grup]."""
    X=X.assign(w=pd.to_datetime(X[hafta]).dt.to_period('W').astype(str)); a=X[X.gercek]; b=X[~X.gercek]
    if not len(a) or not len(b): return {}
    W=sorted(X.w.unique()); G=lambda x:x.groupby('w')[deger].agg(['sum','count']).reindex(W).fillna(0).values
    ga,gb=G(a),G(b); i=np.random.default_rng(0).integers(0,len(W),(B,len(W)))
    bf=ga[i,0].sum(1)/np.maximum(1,ga[i,1].sum(1))-gb[i,0].sum(1)/np.maximum(1,gb[i,1].sum(1)); f=a[deger].mean()-b[deger].mean()
    return dict(n=len(a),hafta=len(W),gercek=a[deger].mean(),sahte=b[deger].mean(),fark=f,t=f/bf.std(),alt=np.quantile(bf,.025),ust=np.quantile(bf,.975),isabet=100*(a[deger]>0).mean(),isabet_s=100*(b[deger]>0).mean())
def yapay(h1, tohum=0):
    """Avantajsız fiyat: günlerin (gece boşluğu + gün içi şekil) sırası karıştırılır. Bir kural burada artı veriyorsa ölçüm hatalıdır."""
    g=gunluk(h1); n=len(g); pr=np.random.default_rng(tohum).permutation(np.arange(1,n)); pc=np.append(np.nan,g.c.values[:-1]); q=[]; c=g.c.values[0]
    A=h1[['o','h','l','c']].values; V=h1.v.values
    P=[h1.iloc[:g.i1.values[0]+1][['o','h','l','c','v']].values]
    for k in pr:
        a,b=g.i0.values[k],g.i1.values[k]+1; x=np.column_stack([A[a:b]/pc[k]*c,V[a:b]]); P.append(x); c=x[-1,3]
    gs=np.concatenate([[0],pr]); t=[]
    for j,k in enumerate(gs):
        a,b=g.i0.values[k],g.i1.values[k]+1; t.append(g.t.values[j]+(h1.t.values[a:b]-g.t.values[k]))
    y=pd.DataFrame(np.vstack(P),columns=list('ohlcv')); y.insert(0,'t',np.concatenate(t)); return y
