"""python3 yogun.py <gercek|yapay> : (1) dönüş yoğunluğu; sahte = aynı hissenin BAŞKA gününden aynı türün uzaklığı (uzaklık dağılımı birebir eşli).
(2) stop × hedef ızgarası (gerçek − sahte ve brüt)."""
from olc import *; from cozum import P2,bh
TP=[.5,1,1.5,2,3]; SL=[.25,.5,.75,1,1.5]; BB=[.05,.1,.25,.5]
def f(a):
    s,gr,q=a; h1=yukle(s)
    if len(h1)<900: return None
    if q: h1=yapay(h1,1)
    g=gunluk(h1); S=Sev(h1,g); o,h,l,c=[h1[k].values for k in 'ohlc']; dn=donus(h,l,6); rng=np.random.default_rng(sum(map(ord,s))); adim=2 if gr=='ON' else 4
    G=[];L=[]
    for r in range(80+sum(map(ord,s))%adim,len(g)-6,adim):
        A=g.atr.values[r];p=g.c.values[r]; i0,i1=int(g.i0.values[r+1]),int(g.i1.values[r+5]); W=np.arange(i0,i1+1); O=S.al(r); F=np.array([x[2] for x in O]); ai=[x[1] for x in O]
        k=len(G); G.append((r,A,p,i0,i1,(l[W][(dn[W]&1)>0]-p)/A,(h[W][(dn[W]&2)>0]-p)/A)); gor=set()
        for t,ail,x in O:
            d=(x-p)/A; t=pd.Series([t]).iloc[0]
            if .1<=abs(d)<=4 and (t,round(d,2)) not in gor:
                gor.add((t,round(d,2))); L.append((k,t.rsplit('_z',1)[0] if t.startswith('fib') else t,1 if d<0 else -1,d,len({b for b,z in zip(ai,F) if abs(z-x)<=.15*A and b!=ail})))
    L=pd.DataFrame(L,columns=['k','tur','yon','d','kes']); D=[];I=[]
    say=lambda k,y,d:[(np.abs(G[k][5 if y>0 else 6]-d)<=b).sum() for b in BB]
    for (t,y),x in L.groupby(['tur','yon']):
        d=x.d.values
        for k,di,ks in zip(x.k,x.d,x.kes):
            D.append((t,y,ks,g.t.values[G[k][0]],*say(k,y,di),*np.mean([say(k,y,z+rng.uniform(-.05,.05)) for z in rng.choice(d,6)],0),min((abs(v-di) for v in G[k][5 if y>0 else 6]),default=9)))
    for k,t,y,d,ks in L.sample(min(len(L),900),random_state=1).itertuples(index=False):
        r,A,p,i0,i1=G[k][:5]
        for j in range(4):
            x=d if j==0 else d+rng.uniform(.35,1)*rng.choice([-1,1])
            if x*d<=0 or abs(x)<.1: continue
            q_=p+x*A; v=[]
            for sl in SL:
                for tp in TP:
                    e=limit_islem(o,h,l,c,i0,i1,y,q_,q_+y*tp*A,q_-y*sl*A,38); v.append(y*(e[3]-e[2])/A if e[0]>=0 else np.nan)
            I.append((y,ks>=2,j==0,g.t.values[r],*v))
    return pd.DataFrame(D,columns=['tur','yon','kes','t']+[f'g{b}' for b in BB]+[f's{b}' for b in BB]+['yakin']).assign(grup=gr),pd.DataFrame(I,columns=['yon','kes2','gercek','t']+[f'sl{a}/tp{b}' for a in SL for b in TP]).assign(grup=gr)
def oran(D,B=500):
    W,i=np.unique(D.t.dt.to_period('W').astype('int64'),return_inverse=True); c=np.random.default_rng(0).multinomial(len(W),np.ones(len(W))/len(W),B).astype(float); o=[len(D)]
    for b in BB:
        g=np.bincount(i,D[f'g{b}']);s=np.bincount(i,D[f's{b}']); r=g.sum()/s.sum(); o+=[r,np.log(r)/np.log(np.maximum(c@g,.5)/np.maximum(c@s,.5)).std()]
    return o
if __name__=='__main__':
    pd.set_option('display.width',220); q=sys.argv[1]=='yapay'; rs=np.random.default_rng(3); J=[]
    for gr in ('ON','OYNAK','BIST100','SP'): L=liste(gr); J+=[(s,gr,q) for s in (L if gr=='ON' else rs.choice(L,35,replace=False))]
    with Pool(2) as p: R=[x for x in p.imap_unordered(f,J) if x is not None]
    D,I=[pd.concat([x[i] for x in R]) for i in (0,1)]; KS=['n']+[a+str(b) for b in BB for a in ('o','t')]; T=lambda k,D=D:pd.DataFrame({z:oran(x) for z,x in D.groupby(k) if len(x)>300},index=KS).T.round(2)
    print(sys.argv[1],'hepsi',np.round(oran(D),3)); print(T(['grup','yon']).to_string()); print(T([D.kes.clip(upper=3),'yon']).to_string()); u=T(['tur','yon']); print(u.to_string()); u['p']=u['t0.1'].map(P2); print('BH (0,1 bandı):',u[bh(u.p)].to_string())
    for y in (1,-1):
        for kk in (0,1):
            x=I[(I.yon==y)&(I.kes2>=kk)]; K=[c for c in x if c.startswith('sl')]; m=x.groupby('gercek')[K].mean(); w=x.assign(w=x.t.dt.to_period('W')); 
            def fk(z): m=z.groupby('gercek')[K].mean(); return m.loc[True]-m.loc[False]
            gs=w.groupby(['w','gercek'])[K].agg('sum').unstack(fill_value=0); gn=w.groupby(['w','gercek'])[K].count().unstack(fill_value=0); c=np.random.default_rng(0).multinomial(len(gs),np.ones(len(gs))/len(gs),400)
            sd=[((c@gs[(k,True)])/(c@gn[(k,True)])-(c@gs[(k,False)])/(c@gn[(k,False)])).std() for k in K]; fr=(m.loc[True]-m.loc[False]).values
            print('yon',y,'kes>=2' if kk else 'hepsi',int(x[x.gercek][K[0]].notna().sum()),'\n brüt\n',pd.DataFrame(m.loc[True].values.reshape(5,5),SL,TP).round(3).to_string(),'\n fark (t)\n',pd.DataFrame([f'{a:.3f}({b:.1f})' for a,b in zip(fr,fr/np.array(sd))]).values.reshape(5,5))
