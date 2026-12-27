from ort import *
rng=np.random.default_rng(0)
C=pd.read_pickle('cizgi.pkl'); C=C[(C.p>0)]; C['pp']=C.p.round(3); C=C.drop_duplicates(['hisse','r','tur','pp'])
def donus(k):
    """saatlik zikzak, eşik 1 günlük ATR: (bar, fiyat, 'dip'/'tepe')"""
    h=H[k]; g=G[k]; hi,lo=h.h.values,h.l.values; n0=ri(k,'2026-10-01'); at=np.repeat(g.atr.values,g.i1.values-g.i0.values+1); i=g.i0.values[n0]; out=[]; d=0; mx=mn=i
    for j in range(i,len(h)):
        if hi[j]>hi[mx]: mx=j
        if lo[j]<lo[mn]: mn=j
        if d>=0 and hi[mx]-lo[j]>=at[j] and mx<j: out.append((mx,hi[mx],'tepe')); d=-1; mn=j
        elif d<=0 and hi[j]-lo[mn]>=at[j] and mn<j: out.append((mn,lo[mn],'dip')); d=1; mx=j
    return out
DN={k:donus(k) for k in AD}
def isle(C,DN=DN,H=H,G=G,kontrol=6,gun=5):
    out=[]
    for (k,r),z in C.groupby(['hisse','r']):
        g=G[k]; h=H[k]
        if r+1>=len(g): continue
        A=g.atr.values[r]; p=g.c.values[r]; r2=min(r+gun,len(g)-1); a,b=g.i0.values[r+1],g.i1.values[r2]
        T={q:np.array([x[1] for x in DN[k] if a<=x[0]<=b and x[2]==q]) for q in ('dip','tepe')}; ll,hh=h.l.values[a:b+1].min(),h.h.values[a:b+1].max()
        for q in z.itertuples():
            d=(q.p-p)/A
            if abs(d)<.1 or abs(d)>4: continue
            D=[d]
            for _ in range(kontrol):
                for _ in range(20):
                    x=d+rng.uniform(.35,1)*rng.choice([-1,1])
                    if x*d>0 and abs(x)>=.1: D.append(x); break
            y=-1 if d>0 else 1; t=T['tepe' if d>0 else 'dip']
            i0,i1=a,b; bpg=max(1,round((b-a+1)/(r2-r)))
            for j,x in enumerate(D):
                L=p+x*A; u=np.abs(t-L).min()/A if len(t) else np.nan
                f,e,gi,ci=O.limit_islem(h.o.values,h.h.values,h.l.values,h.c.values,i0,i1,y,L,L+y*1.5*A,L-y*.75*A,5*bpg)
                out.append((j==0,k,r,q.t,q.aile,q.tur,q.bolgede,y,x,ll<=L<=hh,u<=.2,y*(ci-gi)/A if f>=0 else np.nan))
    return pd.DataFrame(out,columns='gercek hisse r t aile tur bolgede y uzak dok don atr'.split())
def fark(X,by,B=1000):
    """dönüş isabeti (dokunulanlarda, ±0,2 ATR) ve işlem ATR farkı"""
    R=[]
    for g,x in X.groupby(by):
        d=x[x.dok].assign(don=lambda q:100*q.don.astype(float)); f=O.ozet(d,'don') ; m=O.ozet(x.dropna(subset=['atr']))
        if not f or not m: continue
        R.append({by if isinstance(by,str) else 'grup':g,'cizgi':int(x.gercek.sum()),'dok_n':f['n'],'donus_yz':f['gercek'],'sahte_yz':f['sahte'],'fark':f['fark'],'alt':f['alt'],'ust':f['ust'],'islem_n':m['n'],'atr':m['gercek'],'atr_fark':m['fark'],'t_atr':m['t']})
    return pd.DataFrame(R)
if __name__=='__main__':
    X=isle(C); X.to_pickle('c3b.pkl'); pd.set_option('display.width',220)
    AI={1:'Fib düzeltme',2:'Fib uzatma',3:'Kanal/yelpaze',6:'EMA',7:'Yapı',8:'Hacim/ÇVWAP'}; X['ail']=X.aile.map(AI); X['hep']='tüm'
    for b in ('hep','ail','bolgede'): print(fark(X,b).round(2).to_string(index=False))
    T=fark(X,'tur').sort_values('fark',ascending=False); print(T.round(2).to_string(index=False)); T.to_csv('bilesen.csv',index=False)
    # hedefli: tür etiketleri analiz içinde karıştırılınca "en iyi tür" ne kadar iyi görünür?
    X['cid']=X.gercek.cumsum(); c=X.groupby('cid').first(); d=X[X.dok]; s=d[~d.gercek].groupby('cid').don.mean(); g=X[X.gercek&X.dok].set_index('cid').don.astype(float)
    E=pd.DataFrame(dict(e=100*(g-s))).dropna().join(c[['tur','hisse','r','t','aile']]); n=E.groupby('tur').e.size(); say=n[n>=20].index
    ist=lambda e:e.groupby('tur').e.agg(['mean','size','std']).loc[say].pipe(lambda q:q['mean']/(q['std']/np.sqrt(q['size'])))
    ger=ist(E); P=[]
    for _ in range(500):
        q=E.copy(); u=rng.random(len(q)); q['tur']=q.tur.values; o1=np.lexsort((np.arange(len(q)),q.r.values,q.hisse.values)); o2=np.lexsort((u,q.r.values,q.hisse.values)); tt=q.tur.values.copy(); tt[o1]=q.tur.values[o2]; q['tur']=tt; P.append(ist(q).max())
    print('tür sayısı (n>=20)',len(say),'en iyi',ger.idxmax(),round(ger.max(),2),'karıştırmada en iyinin medyan/95p',np.round(np.quantile(P,[.5,.95]),2),'p',np.mean(np.array(P)>=ger.max()))
    # kalıcılık
    from scipy.stats import spearmanr
    for ad,kes in (('27 Kas',pd.Timestamp('2026-11-27')),('4 Ara',pd.Timestamp('2026-12-04'))):
        a,b=E[E.t<kes],E[E.t>=kes]; q=pd.DataFrame(dict(a=a.groupby('tur').e.mean(),b=b.groupby('tur').e.mean(),na=a.groupby('tur').size(),nb=b.groupby('tur').size())).dropna(); q=q[(q.na>=10)&(q.nb>=10)]
        en=q.sort_values('a',ascending=False); print(ad,'tür',len(q),'sıra korelasyonu',spearmanr(q.a,q.b),'\n ilk yarı en iyi 5 → ikinci yarı',en.head(5).round(1).to_dict('index'),'\n en iyi5 ikinci ort',en.head(5).b.mean().round(1),'en kötü5',en.tail(5).b.mean().round(1),'hepsi',q.b.mean().round(1))
    m=X.dropna(subset=['atr']); 
    a=m[m.gercek]; a1,b1=[z.groupby('tur').atr.agg(['mean','size']) for z in (a[a.t<'2026-11-27'],a[a.t>='2026-11-27'])]; q=a1.join(b1,rsuffix='2').dropna(); q=q[(q['size']>=10)&(q.size2>=10)]; print('işlem ATR kalıcılık',len(q),spearmanr(q['mean'],q['mean2']))
    # yakınlık / ek çizgi: birbirine 0,2 ATR'de çizgi sayısı ile isabet
