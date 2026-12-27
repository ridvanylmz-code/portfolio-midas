"""Ham ölçüm: python3 olc.py <h1|d1> <gercek|yapay> [sinav]. Çıktı pkl: X (olay satırları), D (dönüş uzaklığı), P (kaydırma profili)."""
from seviye import *; from multiprocessing import Pool
KAY=np.array([-1,-.75,-.5,-.35,-.25,-.15,-.1,-.05,0,.05,.1,.15,.25,.35,.5,.75,1.])   # + = fiyata yakın taraf
B=[.1,.25,.5]
@njit(cache=True)
def donus(h,l,k):
    n=len(h); a=np.zeros(n,np.int8)
    for i in range(k,n-k):
        if l[i]<=l[i-k:i+k+1].min(): a[i]|=1
        if h[i]>=h[i-k:i+k+1].max(): a[i]|=2
    return a
def isle(a):
    s,gr,ara,q,sin,adim,bas=a
    h1=yukle(s,ara,sin)
    if ara=='h1' and len(h1)<900: return None
    if ara=='d1' and len(h1)<500: return None
    if q: h1=yapay(h1,1)
    g=gunluk(h1)
    try: S=Sev(h1,g)
    except Exception as e: print(s,repr(e)); return None
    o,h,l,c=[h1[k].values for k in 'ohlc']; T=h1.t.values; dn=donus(h,l,6 if ara=='h1' else 2)
    ofs=sum(map(ord,s))%adim; rng=np.random.default_rng(sum(map(ord,s))); X=[];D=[];P=[]
    r0=80
    if sin: r0=max(r0,int(np.searchsorted(g.t.values,np.datetime64(KES[ara])))-1)
    for r in range(r0+ofs,len(g)-6,adim):
        A=g.atr.values[r]; p=g.c.values[r]
        if not A>0 or A/p<.003: continue
        O=S.al(r); F=np.array([x[2] for x in O]); ai=[x[1] for x in O]
        tr=int(p>S.E[50][r])+int(p>S.E[200][r]) if r>=150 else -1
        i0,i1=int(g.i0.values[r+1]),int(g.i1.values[min(r+5,len(g)-1)]); W=np.arange(i0,i1+1)
        LO,HI=l[W][(dn[W]&1)>0],h[W][(dn[W]&2)>0]; gor=set()
        for (t,ail,L) in O:
            d=(L-p)/A
            if abs(d)<.1 or abs(d)>4 or (t,round(d,2)) in gor: continue
            gor.add((t,round(d,2)))
            y=-1 if d>0 else 1
            kes=len({b for b,f in zip(ai,F) if abs(f-L)<=.15*A and b!=ail and not {b,ail}<={'ohafta','pivot','cama'} and not {b,ail}<={'eskiTD','td','ohafta'} and not {b,ail}<={'ema','hema'}})
            dk=int(((g.l.values[r-19:r+1]<=L+.05*A)&(g.h.values[r-19:r+1]>=L-.05*A)).sum())
            for x in olay(h1,g,r,[L],rng=rng): X.append((s,t,ail,kes,dk,tr,d)+x+(T[int(x[4])],))
            Q=LO if y>0 else HI; u=np.abs(Q-L)/A; w=[(u<=b).sum() for b in B]
            sh=[]
            for _ in range(8):
                x=d+rng.uniform(.5,1.5)*rng.choice([-1,1])
                if x*d>0 and abs(x)>=.1: v=np.abs(Q-(p+x*A))/A; sh.append([(v<=b).sum() for b in B])
            if sh: D.append((s,t,y,d,kes,g.t.values[r],*w,*np.mean(sh,0)))
            if abs(d)>1.1:
                z=[]
                for k in KAY:
                    LL=L+y*k*A; f,e,gi,ci=limit_islem(o,h,l,c,i0,i1,y,LL,LL+y*1.5*A,LL-y*.75*A,int(5*(7.5 if ara=='h1' else 1)))
                    z.append(y*(ci-gi)/A if f>=0 else np.nan)
                P.append((t,y,kes,*z))
    f=lambda R,S_:pd.DataFrame(R,columns=S_).assign(grup=gr)
    return f(X,['s','tur','aile','kes','dok','trend','d0']+SUT+['t']),f(D,['s','tur','yon','d','kes','t','g10','g25','g50','s10','s25','s50']),f(P,['tur','yon','kes']+[f'{k:g}' for k in KAY])
if __name__=='__main__':
    ara,q=sys.argv[1],sys.argv[2]=='yapay'; sin='sinav' in sys.argv; rs=np.random.default_rng(7); J=[]
    for gr in ('ON','OYNAK','BIST100','SP'):
        L=liste(gr)
        if gr=='SP': L=sorted(rs.choice(L,100 if ara=='h1' else 60,replace=False))
        elif ara=='d1' and gr!='ON': L=sorted(rs.choice(L,45,replace=False))
        J+=[(s,gr,ara,q,sin,(2 if gr=='ON' else 5) if ara=='h1' else (10 if gr=='ON' else 20),0) for s in L]
    with Pool(2) as p: R=[x for x in p.imap_unordered(isle,J,chunksize=2) if x is not None]
    ad=f"{ara}_{sys.argv[2]}{'_sinav' if sin else ''}"
    for i,k in enumerate('XDP'): pd.concat([x[i] for x in R]).to_pickle(f'{ad}_{k}.pkl'); print(ad,k,sum(len(x[i]) for x in R))
