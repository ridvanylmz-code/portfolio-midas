from veri import *; from multiprocessing import Pool
@njit
def sim2(o,h,l,c,A,sig,k,stop,maxg=10):
    out=[];n=len(c);i=0
    while i<n-2:
        if sig[i]:
            f=i+1;L=c[i]-k*A[i]
            if L>0 and l[f]<=L:
                g=min(o[f],L);S=g-stop*A[i];x=-1;px=0.
                if stop<50 and l[f]<=S: x=f;px=S       # dolum gunu stop: kotumser
                else:
                    for j in range(f+1,min(f+maxg,n-2)+1):
                        if stop<50 and l[j]<=S: x=j;px=min(o[j],S);break
                        if c[j]>c[j-1] or j==f+maxg: x=j+1;px=o[j+1];break
                if x>0: out.append((i,f,x,100*(px/g-1)-.3)); i=max(x-1,i); 
        i+=1
    return out
def tek(a):
    g,s,p=a;d=ind(oku(p))
    if len(d)<230:return []
    o,h,l,c=[d[k].values for k in 'ohlc'];A=d.atr.values;v=(d.atr/d.c>=.045)&((d.dv>=5e6)&(d.c>=2) if s[0]=='A' else True)&d.s200.notna()
    ust=(d.c>d.s200)&(d.e50>d.s200);ib=d.ibs<.2;R=[]
    dc=d.c.diff();u=dc.clip(lower=0).ewm(alpha=.5,adjust=False).mean();w=(-dc.clip(upper=0)).ewm(alpha=.5,adjust=False).mean();rs=100*u/(u+w)
    V={'taban 1ATR':(ust&ib,1,99),'k0.5':(ust&ib,.5,99),'k1.5':(ust&ib,1.5,99),'k2':(ust&ib,2,99),'IBSsiz 1':(ust,1,99),'IBSsiz 1.5':(ust,1.5,99),'IBSsiz 2':(ust,2,99),'trendsiz IBS 1':(ib,1,99),'SMA200 ALTI IBS 1':(~ust&ib,1,99),'ALTI 1.5':(~ust,1.5,99),'filtresiz 1.5':(ust|~ust,1.5,99),
       'stop0.15':(ust&ib,1,.15),'stop0.5':(ust&ib,1,.5),'stop1':(ust&ib,1,1.),'stop2':(ust&ib,1,2.),'stop3':(ust&ib,1,3.),'RSI2<10 ust':(ust&(rs<10),1,99),'RSI2<10 alti':(~ust&(rs<10),1,99)}
    for ad,(m,k,st) in V.items():
        for i,f,x,n in sim2(o,h,l,c,A,(m&v).values,k,st): R.append((ad,g,s,d.t[f],n,x-f))
    return R
if __name__=='__main__':
    with Pool(3) as p:R=pd.DataFrame(sum(p.map(tek,list(evren()),chunksize=8),[]),columns='ad g s t net gun'.split())
    R.to_pickle('ek.pkl');R=R[R.t>='2016']; R['gr']=np.where(R.g=='ON','ON',np.where(R.g=='BIST','BIST',np.where(R.g.isin(['yeni','son']),'rastgele','mevcutABD'))); R['d']=np.where(R.t<'2022','16-21','22+')
    def oz(x):
        G=x.groupby('t').net.mean();H=G.groupby(G.index.to_period('W')).mean();return pd.Series(dict(n=len(x),isl=x.net.mean(),gunort=G.mean(),t=H.mean()/H.std()*len(H)**.5,k5=x.net.quantile(.05),hit=100*(x.net>0).mean()))
    pd.set_option('display.width',250);z=R.groupby(['ad','gr','d']).apply(oz).round(2);print(z.unstack('d').to_string())
