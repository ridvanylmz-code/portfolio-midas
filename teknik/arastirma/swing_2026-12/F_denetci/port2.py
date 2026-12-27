from veri import *
rng0=0; E={}
for g,s,p in evren():
    if s[0]!='A': continue
    d=ind(oku(p)); 
    if len(d)<230: continue
    d['sig']=(d.c>d.s200)&(d.e50>d.s200)&(d.atr/d.c>=.045)&(d.ibs<.2)
    d=d[d.t>='2010-06-01'].reset_index(drop=True); E[s]=(g,d)
iw=oku(K+'d1/ABD_IWM.csv').set_index('t').c; T=[t for t in iw.index if t>=pd.Timestamp('2022-01-01')]
def port(U,N,mod,seed,maliyet=.003,dv=0):
    rng=np.random.default_rng(seed); st={}; by={}
    for s in U:
        d=E[s][1]; ix=np.where(d.sig&(d.dv>=dv)&(d.c>=2 if dv else True))[0]
        for i in ix:
            if i+1<len(d): by.setdefault(d.t[i+1],[]).append((s,i))
    A={s:({t:k for k,t in enumerate(E[s][1].t)},*[E[s][1][k].values for k in ('o','l','c','atr')]) for s in U}
    nak=1.;poz={};eg=[];ex=[]
    for t in T:
        # acilista satis
        for s in list(poz):
            ad,f,cik,son=poz[s]; M=A[s]; k=M[0].get(t)
            if k is None: continue
            if cik: nak+=ad*M[1][k]*(1-maliyet/2); del poz[s]
        eq=nak+sum(v[0]*v[3] for v in poz.values()); L=[z for z in by.get(t,[]) if z[0] not in poz]; rng.shuffle(L); L=[(a,int(b)) for a,b in L]
        bos=N-len(poz)
        if mod=='emir': L=L[:max(0,bos)]
        for s,i in L:
            if len(poz)>=N: break
            M=A[s]; lim=M[3][i]-M[4][i]
            if M[2][i+1]<=lim:
                g=min(M[1][i+1],lim); b=min(eq/N,nak)
                if b<=0: break
                nak-=b; poz[s]=[b*(1-maliyet/2)/g,i+1,False,g]
        for s,v in poz.items():
            M=A[s];k=M[0].get(t)
            if k is None: continue
            v[3]=M[3][k]
            if k>v[1] and (M[3][k]>M[3][k-1] or k-v[1]>=10): v[2]=True
        e=nak+sum(v[0]*v[3] for v in poz.values()); eg.append(e); ex.append(1-nak/e)
    return pd.Series(eg,T),np.mean(ex)
def olc(q):
    r=q.pct_change().dropna(); y=len(r)/252; return 100*(q.iloc[-1]**(1/y)-1),100*(q/q.cummax()-1).min(),r.mean()/r.std()*252**.5
W=iw.reindex(T); print('IWM',olc(W/W.iloc[0]))
def beta(q):
    r=q.pct_change().dropna(); m=W.pct_change().reindex(r.index); b=r.cov(m)/m.var(); return b,100*252*(r.mean()-b*m.mean())
from multiprocessing import Pool
def is_(a):
    ad,U,N,mod,ml,dv=a; z=[port(U,N,mod,k,ml,dv) for k in range(6)]; q=np.array([olc(e)+(100*x,)+beta(e) for e,x in z]); m=np.median(q,axis=0)
    y=np.median([100*(np.append(1,v)[1:]/np.append(1,v)[:-1]-1) for v in [e.groupby(e.index.year).last().values for e,_ in z]],axis=0).round(0).astype(int).tolist()
    return f'{ad:14} N{N} {mod:5} mal{ml} dv{dv:.0e} YBB {m[0]:.1f} [{q[:,0].min():.0f},{q[:,0].max():.0f}] MDD {m[1]:.0f} Sh {m[2]:.2f} pay {m[3]:.0f}% beta {m[4]:.2f} alfa {m[5]:.1f} {y}'
if __name__=='__main__':
    print('IWM 2022+',olc(W/W.iloc[0]))
    H=[s for s in E if E[s][0]!='ON']; Z=[s for s in H if E[s][0] in('yeni','son')]
    J=[(ad,U,N,mod,ml,2e7) for ad,U in(('hepsi',H),('rastgele',Z)) for N in(10,20) for mod in('hepsi','emir') for ml in(.003,.006)]+[('ON5',[s for s in E if E[s][0]=='ON'],5,'emir',.003,0)]
    with Pool(4) as p:
        for x in p.imap(is_,J): print(x,flush=True)
