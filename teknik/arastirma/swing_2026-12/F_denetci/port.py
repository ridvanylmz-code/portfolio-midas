from veri import *
rng0=0; E={}
for g,s,p in evren():
    if s[0]!='A': continue
    d=ind(oku(p)); 
    if len(d)<230: continue
    d['sig']=(d.c>d.s200)&(d.e50>d.s200)&(d.atr/d.c>=.045)&(d.ibs<.2)
    d=d[d.t>='2010-06-01'].reset_index(drop=True); E[s]=(g,d)
iw=oku(K+'d1/ABD_IWM.csv').set_index('t').c; T=[t for t in iw.index if t>=pd.Timestamp('2011-01-01')]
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
G={'mevcut':[s for s in E if E[s][0] in('SP','OYNAK','ON')],'yeni':[s for s in E if E[s][0]=='yeni'],'son':[s for s in E if E[s][0]=='son']}
G['ON5']=[s for s in E if E[s][0]=='ON']
for ev,U in G.items():
    for N in ((5,) if ev=='ON5' else (10,20)):
        for mod in('hepsi','emir'):
            for ml,dv in((.003,0),(.003,5e6),(.006,5e6)):
                z=[port(U,N,mod,k,ml,dv) for k in range(3)]; o=np.median([olc(a)+(e*100,)+beta(a) for a,e in z],axis=0)
                yl=(z[0][0].groupby(z[0][0].index.year).last()); yl=100*(yl/yl.shift().fillna(1)-1)
                print(f'{ev:7}{N:3} {mod:6} mal{ml} dv{dv:.0e} YBB {o[0]:.1f} MDD {o[1]:.0f} Sh {o[2]:.2f} pay {o[3]:.0f}% beta {o[4]:.2f} alfa {o[5]:.1f}', yl.round(0).astype(int).tolist() if ml==.003 and dv==5e6 else '',flush=True)
