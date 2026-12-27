from veri import *; from multiprocessing import Pool
FX=(1.,1.272,1.618); FR=(.382,.5,.618)
@njit
def yuru(o,h,l,c,s,stop,hed,L,m=10):
    # s: ilk olası dolum bari, 5 gün; ayni barda stop once
    n=len(c)
    for f in range(s,min(s+5,n)):
        if l[f]<=L:
            g=min(o[f],L)
            if g<=L-stop: return f,-9.
            if l[f]<=L-stop: return f,(L-stop-g)
            for j in range(f+1,min(f+m,n-1)+1):
                if o[j]<=L-stop: return f,o[j]-g
                if l[j]<=L-stop: return f,L-stop-g
                if h[j]>=L+hed: return f,max(o[j],L+hed)-g
            return f,c[min(f+m,n-1)]-g
    return -1,0.
def cizgi(d,k):
    """bar bar ileri zigzag; donus: her bar uzatma + duzeltme cizgileri"""
    h,l,A=d.h.values,d.l.values,d.atr.values; piv=[]; yon=1; uc=h[0]; X=[]
    for i in range(len(h)):
        if yon==1:
            uc=max(uc,h[i])
            if l[i]<uc-k*A[i]: piv.append(uc); yon=-1; uc=l[i]
        else:
            uc=min(uc,l[i])
            if h[i]>uc+k*A[i]: piv.append(uc); yon=1; uc=h[i]
        if len(piv)<2: X.append(((),()));continue
        ay=abs(piv[-1]-piv[-2]); X.append((tuple(uc+q*ay*(-1 if yon==-1 else 1) for q in FX)+tuple(uc-q*ay for q in FX if yon==1), tuple(uc+q*(piv[-1]-uc) for q in FR)))
    return X
def tek(a):
    g,s,p=a; d=ind(oku(p)); 
    if len(d)<300: return [],[]
    o,h,l,c=[d[k].values for k in 'ohlc']; A=d.atr.values; T=[];K1=[]; rng=np.random.default_rng(abs(hash(s))%2**32 if False else sum(map(ord,s)))
    X3=cizgi(d,3); 
    sig=((d.c>d.s200)&(d.e50>d.s200)&(d.atr/d.c>=.045)&(d.ibs<.2)&(d.dv>=2e6 if s[0]=='A' else True)).values; lim=c-A
    for i,f,x,ge,ci in sim(o,h,l,c,lim,sig,False,10,False):
        u=[abs(v-lim[i])/A[i] for v in X3[i][0]]; r=[abs(v-lim[i])/A[i] for v in X3[i][1]]
        K1.append((g,s,d.t[f],100*(ci/ge-1)-.3,min(u,default=9),min(r,default=9),A[i]/c[i]))
    for i in range(260,len(d)-16,4):
        if d.t[i]<pd.Timestamp('2016-01-01'): continue
        for tur,L in zip(('uz','duz'),X3[i]):
            for x in L:
                u=(x-c[i])/A[i]
                if not -3<u<-.15: continue
                for ger in(1,0,0,0):
                    if ger: v=u
                    else:   # simetrik kaydirma: once iki yon de gecerliyse
                        v=u+rng.uniform(.35,1)*rng.choice([-1,1])
                        if v>-.15: continue
                    f,q=yuru(o,h,l,c,i+1,A[i],1.5*A[i],c[i]+v*A[i])
                    if f>=0 and q>-8: T.append((g,tur,d.t[f],ger,q/A[i],v))
    return T,K1
def tw(x,y):
    w=x.groupby(y.dt.to_period('W')).agg(['sum','count']); r=(w['sum']-x.mean()*w['count']); return np.sqrt((r**2).sum())/len(x)
if __name__=='__main__':
    with Pool(3) as p: R=p.map(tek,list(evren()),chunksize=8)
    T=pd.DataFrame(sum([a for a,_ in R],[]),columns='g tur t ger atr uzak'.split()); K1=pd.DataFrame(sum([b for _,b in R],[]),columns='g s t net uz duz oyn'.split()); K1.to_pickle('fibk.pkl'); T.to_pickle('fibt.pkl')
    T['kova']=(T.uzak*4).round()
    for (g,tu),x in T.groupby(['g','tur']):
        b=x[x.ger==0]; ref=b.groupby('kova').atr.mean(); a=x[x.ger==1]; f=(a.atr-a.kova.map(ref)).dropna(); print(g,tu,'n',len(a),'gercek',round(a.atr.mean(),3),'sahte',round(b.atr.mean(),3),'uzaklik-esli fark',round(f.mean(),3),'t',round(f.mean()/tw(f,a.t[f.index]),1))
    K1=K1[K1.t>='2016']; K1=K1[K1.g!='BIST']
    for ad,S in(('hepsi',K1),('mevcut',K1[~K1.g.isin(['yeni','son'])]),('yeni',K1[K1.g=='yeni']),('son',K1[K1.g=='son'])):
        for esik in(.1,.15,.25,.4):
            m=S.uz<=esik; a,b=S[m],S[~m]; f=a.net.mean()-b.net.mean(); print(ad,'uz',esik,len(a),round(a.net.mean(),2),round(b.net.mean(),2),'fark',round(f,2),'t',round(f/np.hypot(tw(a.net,a.t),tw(b.net,b.t)),1),'medyan',round(a.net.median(),2),round(b.net.median(),2), 'kirpik15 fark',round(a.net.clip(-15,15).mean()-b.net.clip(-15,15).mean(),2))
    for esik in(.15,): 
        for ad,S in(('son<2022',K1[(K1.g=='son')&(K1.t<'2022')]),('son>=2022',K1[(K1.g=='son')&(K1.t>='2022')])): m=S.uz<=esik; print(ad,m.sum(),S[m].net.mean().round(2),S[~m].net.mean().round(2))
