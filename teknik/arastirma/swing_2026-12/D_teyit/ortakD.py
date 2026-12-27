"""D görevi ortak motoru: seviyeler, giriş türleri, çıkış simülasyonu, blok bootstrap."""
import sys; sys.path.insert(0,'/home/user/ar')
from ortak import *
from multiprocessing import Pool
SINAV='2026-03-01'
def hisseler(g):
    L=liste(g); return L if g!='SP' else sorted(np.random.default_rng(7).choice(L,100,replace=False))
def mal(s,g): return .05 if g=='SP' else .15
def ema(x,n): return pd.Series(x).ewm(span=n,adjust=False).mean().values
def rsi(c,n=14):
    d=pd.Series(c).diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); a=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return (100-100/(1+u/a.replace(0,1e-12))).values
@njit(cache=True)
def zig(h,l,a,k=2.0):
    """Nedensel günlük zikzak. Her r için: yön, son 3 teyitli dönüş (p1 en yeni), süren uç."""
    n=len(h); Y=np.zeros((n,5)); y=1; u=h[0]; p1=l[0]; p2=np.nan; p3=np.nan
    for i in range(n):
        if y>0:
            if h[i]>=u: u=h[i]
            elif l[i]<=u-k*a[i]: p3=p2; p2=p1; p1=u; u=l[i]; y=-1
        else:
            if l[i]<=u: u=l[i]
            elif h[i]>=u+k*a[i]: p3=p2; p2=p1; p1=u; u=h[i]; y=1
        Y[i,0]=y; Y[i,1]=p1; Y[i,2]=p2; Y[i,3]=p3; Y[i,4]=u
    return Y
def hazir(h1):
    g=gunluk(h1); c=g.c; g['e34']=ema(c,34); g['e50']=ema(c,50); g['kj']=(g.h.rolling(26).max()+g.l.rolling(26).min())/2; g['dip20']=g.l.rolling(20).min()
    Z=zig(g.h.values,g.l.values,g.atr.values); y=Z[:,0]
    lo=np.where(y>0,Z[:,1],Z[:,2]); hi=np.where(y>0,Z[:,4],Z[:,1]); buyuk=(hi-lo)>=2*g.atr.values
    for k in (.382,.5,.618): g[f'f{int(k*1000)}']=np.where(buyuk,hi-k*(hi-lo),np.nan)
    A,B,C=Z[:,3],Z[:,2],Z[:,1]; ok=(y>0)&(C>A)                       # A dip, B tepe, C yükselen dip (teyitli)
    for k in (1,1.272,1.618): g[f'u{int(k*1000)}']=np.where(ok,C+k*(B-A),np.nan)
    for k,b in ((1000,.382),(1618,.236)): g[f'k{k}']=np.where(ok,A+(B-A)/b,np.nan)
    d=dict(o=h1.o.values,h=h1.h.values,l=h1.l.values,c=h1.c.values); gi=np.repeat(np.arange(len(g)),g.i1.values-g.i0.values+1)
    d['gun']=gi; d['rsi']=rsi(d['c']); d['e20']=ema(d['c'],20); k=np.arange(len(gi))-g.i0.values[gi]
    b4=gi*10+k//4; son=np.append(b4[1:]!=b4[:-1],True); d['son4']=son; bas=np.maximum.accumulate(np.where(np.append(True,b4[1:]!=b4[:-1]),np.arange(len(b4)),0)); d['bas4']=bas
    q=pd.Series(d['c'][son]).ewm(span=20,adjust=False).mean().values; e4=np.full(len(gi),np.nan); e4[son]=q; d['e4']=e4   # yalnız 4s kapanış barında
    return g,d
SEV=['dip20','f382','f500','f618','e34','e50','kj']
@njit(cache=True)
def girisler(o,h,l,c,rs,son4,bas4,i0,i1,L,A,bek=14):
    """Aynı çizgiye giriş türleri. Döner: (bar, fiyat) x [a limit, b 1s kapanış üstü, c1 sahte kırılım 1s, c4 sahte kırılım 4s, d RSI30, e -0,15ATR limit]. bar içi giriş: a,e."""
    n=len(c); F=np.full((6,2),-1.0); t=-1; i1=min(i1,n-2)
    for i in range(i0,i1+1):
        if l[i]<=L: t=i; break
    if t<0: return F
    F[0,0]=t; F[0,1]=min(o[t],L); 
    for i in range(t,i1+1):
        if l[i]<=L-.15*A: F[5,0]=i; F[5,1]=min(o[i],L-.15*A); break
    s=min(t+bek,n-2); alt=False; os=False; b=c1=c4=dd=False
    for j in range(t,s+1):
        if not b and c[j]>L: F[1,0]=j+1; F[1,1]=o[j+1]; b=True
        if not c1 and alt and c[j]>L: F[2,0]=j+1; F[2,1]=o[j+1]; c1=True
        if c[j]<L: alt=True
        if not c4 and son4[j] and c[j]>L and l[max(bas4[j],i0):j+1].min()<=L-.1*A: F[3,0]=j+1; F[3,1]=o[j+1]; c4=True
        if not dd and os and rs[j]>=30: F[4,0]=j+1; F[4,1]=o[j+1]; dd=True
        if rs[j]<30: os=True
    return F
@njit(cache=True)
def cik(o,h,l,c,gun,e20,e4,f,g,A,ici,tp,sl,oran,iz,em,azgun,ilkyok):
    """Alış çıkışı. ici: bar içi limit girişi (giriş barında hedef sayılmaz). tp/sl ATR (sl 99 yok). oran: tp'de satılan pay; kalan iz (ATR, tepe-iz) ile.
    em 1: 1s kapanış<EMA20, 4: 4s; sonraki açılış. azgun: gün sonu sayısı. ilkyok: giriş günü stop yok. Döner brüt çıkış fiyatı ort., bar, neden(0 süre 1 stop 2 hedef 3 iz/ema)."""
    n=len(c); S=g-sl*A; T=g+tp*A; tepe=g; kal=1.0; el=0.0; d0=gun[f]; ned=0
    for i in range(f,n):
        gir=(i==f); st=S if not(ilkyok and gun[i]==d0) else -1.0
        if iz>0 and (oran>=1 or kal<1 or tp>90): 
            if tepe-iz*A>st and not gir and not(ilkyok and gun[i]==d0): st=tepe-iz*A
        if not gir and o[i]<=st: return el+kal*o[i],i,1 if st==S else 3
        if not gir and kal==1 and o[i]>=T:
            if oran>=1: return o[i],i,2
            el=oran*o[i]; kal=1-oran
        if l[i]<=st: return el+kal*st,i,1 if st==S else 3
        if kal==1 and h[i]>=T and not(gir and ici):
            if oran>=1: return T,i,2
            el=oran*T; kal=1-oran; tepe=max(tepe,T)
        if not(gir and ici): tepe=max(tepe,h[i])
        if i+1<n and ((em==1 and c[i]<e20[i]) or (em==4 and c[i]<e4[i])): return el+kal*o[i+1],i+1,3
        if i+1>=n or gun[i+1]>d0+azgun: return el+kal*c[i],i,0
    return el+kal*c[n-1],n-1,0
def blok(w,x,B=1000,w2=None,x2=None):
    """ortalama (ya da iki grup farkı) ve hafta blok bootstrap t."""
    x=np.asarray(x,float); w=np.asarray(w)
    if w2 is None: w2=np.array([],int); x2=np.array([],float)
    x2=np.asarray(x2,float); W,iv=np.unique(np.concatenate([w,w2]),return_inverse=True); K=len(W); a=iv[:len(w)]; b=iv[len(w):]
    sa,na=np.bincount(a,x,K),np.bincount(a,minlength=K); sb,nb=np.bincount(b,x2,K),np.bincount(b,minlength=K); i=np.random.default_rng(0).integers(0,K,(B,K))
    q=sa[i].sum(1)/np.maximum(1,na[i].sum(1)); f=x.mean()
    if len(x2): q=q-sb[i].sum(1)/np.maximum(1,nb[i].sum(1)); f-=x2.mean()
    return f,f/max(q.std(),1e-12)
def hafta(t): return pd.to_datetime(t).to_period('W').year*100+pd.to_datetime(t).to_period('W').week if False else (pd.to_datetime(t).values.astype('datetime64[D]').astype(int)+3)//7
def pf(x): x=np.asarray(x); return x[x>0].sum()/max(1e-9,-x[x<0].sum())
def topla(fn,g,q=0,sinav=False,P=2):
    with Pool(P) as p: X=[x for x in p.map(fn,[(s,g,q,sinav) for s in hisseler(g)],chunksize=4) if x is not None and len(x)]
    return pd.concat(X,ignore_index=True)
def yuk(s,q,sinav):
    h=yukle(s,sinav=sinav)
    if len(h)<500: return None
    return yapay(h,1) if q else h
def gunler(g,sinav,adim=3,son=11):
    r=np.arange(55,len(g)-son,adim); 
    if sinav: r=r[g.t.values[r]>=np.datetime64(SINAV)]
    return r
