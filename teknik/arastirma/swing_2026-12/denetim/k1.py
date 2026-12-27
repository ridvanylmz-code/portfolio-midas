"""K1'in bağımsız yeniden yazımı (B ajanının kodu kullanılmadı)."""
import sys,os; sys.path.insert(0,'/home/user/ar'); import ortak as O; from ortak import *; from multiprocessing import Pool
def oku(yol):
    d=O._temiz(pd.read_csv(yol)); d['t']=pd.to_datetime(d.t); return d.sort_values('t').reset_index(drop=True)
def islemler(d,k=1.0,gec=.02,ibs=.2,trend=True,atrmin=0,mx=10,stop=None,ciro=0,rasgele=0):
    o,h,l,c=[d[x].values for x in 'ohlc']; n=len(c)
    if n<260: return []
    A=atr(d).values; S=d.c.rolling(200).mean().values; E=d.c.ewm(span=50,adjust=False).mean().values; tv=(d.c*d.v).rolling(20).median().values
    ok=(np.arange(n)>=200)&(tv>=ciro)&(A/c<.25)&(A/c>=atrmin)
    if trend: ok&=(c>S)&(E>S)
    ib=(c-l)/np.where(h>l,h-l,np.nan); sig=ok&(ib<ibs); R=[]
    def cik(f,g):
        for j in range(f,min(f+mx,n-2)+1):
            if stop and j>f and l[j]<=g-stop*A[f-1]: return j,min(o[j],g-stop*A[f-1])
            if c[j]>c[j-1] : return j+1,o[j+1]
        j=min(f+mx,n-2); return j+1,o[j+1]
    if rasgele:
        rng=np.random.default_rng(n); yil=d.t.dt.year.values
        for r in np.where(ok)[0]:
            if r<n-3 and rng.random()<rasgele: e,x=cik(r+1,o[r+1]); R.append((r,r+1,e,o[r+1],x,A[r]/c[r],np.nan))
        return R
    i=200
    while i<n-3:
        if sig[i]:
            L=c[i]-k*A[i]; f=i+1
            if l[f]<=L-gec*A[i]:
                g=min(o[f],L); e,x=cik(f,g); R.append((i,f,e,g,x,A[i]/c[i],100*(c[f]/g-1))); i=max(i,e-1)
        i+=1
    return R
def bir(a):
    yol,g,kw=a; d=oku(yol); q=d.c.pct_change().abs()
    if (q>.75).any(): d=d.iloc[int(np.where(q>.75)[0][-1])+1:].reset_index(drop=True)   # bölünme/düzeltme şüphesi: sonrasını al
    s=os.path.basename(yol)[:-4]; t=d.t.values
    return [(g,s,t[r],t[e],100*(x/gi-1),ap,d0,e-f) for r,f,e,gi,x,ap,d0 in islemler(d,**kw)]
SUTUN='g s t te pct atr d0 gun'.split()
def kos(p,L,**kw): return pd.DataFrame(sum(p.map(bir,[(y,g,kw) for y,g in L],chunksize=8),[]),columns=SUTUN)
def bt(x,v):
    G=x.assign(v=v,w=x.t.dt.to_period('W')).groupby('w').v.agg(['sum','count']).values; i=np.random.default_rng(0).integers(0,len(G),(600,len(G))); b=G[i,0].sum(1)/G[i,1].sum(1); return b.std()
def tablo(X,Z,M,ad):
    for don,a,b in(('<2022','2000','2022'),('2022+','2022','2100')):
        x=X[(X.t>=a)&(X.t<b)]; z=Z[(Z.t>=a)&(Z.t<b)]
        if len(x)<20: continue
        zy=z.groupby([z.s,z.t.dt.year]).pct.mean(); zz=z.pct.mean(); ras=np.array([zy.get((s,y),zz) for s,y in zip(x.s,x.t.dt.year)]); f=x.pct-ras
        print(f'{ad:26s}{don:6s} n{len(x):5d} hisse{x.s.nunique():4d} net {x.pct.mean()-M:+.2f} med {x.pct.median()-M:+.2f} isabet {100*(x.pct>M).mean():.0f} | rastgele net {ras.mean()-M:+.2f} fark {f.mean():+.2f} t {f.mean()/bt(x,f):+.1f} | dolum günü içi {x.d0.mean():+.2f} sonrası {(x.pct-x.d0).mean():+.2f} | kötü5% {x.pct.quantile(.05):.1f}')
if __name__=='__main__':
    H=lambda g:[(f'{K}/d1/{s}.csv',g) for s in liste(g)]; Y=[(f'{K}/yeni/{f}','YENI') for f in sorted(os.listdir(f'{K}/yeni'))]
    with Pool(4) as p:
        for ad,L,kw,M in(('OYNAK',H('OYNAK'),dict(ciro=2e6),.3),('BIST100',H('BIST100'),{},.3),('ON',H('ON'),{},.3),('YENI ATR>=4,5',Y,dict(atrmin=.045,ciro=2e6),.3),('YENI ATR<4,5',Y,dict(ciro=2e6),.3)):
            X=kos(p,L,**kw); Z=kos(p,L,rasgele=.15,**{a:b for a,b in kw.items()})
            if '<' in ad: X=X[X.atr<.045]; Z=Z[Z.atr<.045]
            tablo(X,Z,M,ad)
            if ad=='YENI ATR>=4,5':
                x=X.assign(y=X.t.dt.year); print('  yıllar',{int(y):(len(v),round(v.pct.mean()-.3,2)) for y,v in x[x.y>=2016].groupby('y')}); X.to_pickle(f'{K}/denetim/yeni_k1.pkl')
