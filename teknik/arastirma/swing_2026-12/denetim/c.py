import sys; sys.path.insert(0,'/home/user/ar'); from ortak import *
B=pd.read_csv('/home/user/portfolio-midas/teknik/veri/bolgeler.csv'); BI='BIENY SASA SMRTG MIATK THYAO'.split()
rows=[];W=[];gap=[]
for hs,b in B.groupby('hisse'):
    p='BIST' if hs in BI else 'ABD'; h=yukle(f'{p}_{hs}','h1',True); g=gunluk(h); o,hh,l,c=[h[k].values for k in 'ohlc']
    for (an,ref),z in b.groupby(['analiz','ref']):
        i=np.where(g.t<=pd.Timestamp(ref))[0]
        if not len(i): continue
        r=i[-1]; A=g.atr[r]; P=g.c[r]
        W+= [(p,100*(u-a)/P,(u-a)/A) for a,u in zip(z.alt,z.ust)]
        d=z[z.ust<P].ust.max(); s=z[z.alt>P].alt.min()
        if d==d and s==s: gap.append((p,(s-d)/A,100*(s-d)/P))
        if r+6>=len(g): continue
        i0=g.i0[r+1]; i1=g.i1[min(r+5,len(g)-1)]; rng=np.random.default_rng(int(r))
        for a,u in zip(z.alt,z.ust):
            if u>=P: continue
            m0=(a+u)/2; w=u-a
            for k in range(7):
                m=m0 if k==0 else m0+rng.uniform(.35,1)*rng.choice([-1,1])*A
                if m>=P-.1*A: continue
                for ad,L in(('ust',m+w/2),('orta',m),('alt',m-w/2)):
                    if L>=P: continue
                    f,e,gi,ci=limit_islem(o,hh,l,c,i0,i1,1,L,L+1.5*A,m-w/2-.75*A,60)
                    if f>=0: rows.append((k==0,p,ad,ref,(ci-gi)/A,100*(ci/gi-1)))
w=pd.DataFrame(W,columns=['p','yuzde','atr']); print(w.groupby('p').median(), len(w)); q=pd.DataFrame(gap,columns=['p','atr','y']); print('destek-direnc <1ATR', (q.atr<1).mean(), q.groupby('p').median())
X=pd.DataFrame(rows,columns=['gercek','p','kenar','t','atr','yuzde'])
for k,x in X.groupby('kenar'):
    z=ozet(x); print(k,{a:round(float(v),2) for a,v in z.items()})
