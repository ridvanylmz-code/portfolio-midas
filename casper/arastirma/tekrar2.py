import sys;sys.path[:0]=['/home/user/portfolio-midas/casper']
import numpy as np,pandas as pd,pickle,dip_test as dt,stop_net as sn,v3,tarama as ta
from types import SimpleNamespace as NS
from multiprocessing import Pool
def f(s):
    ua=sn.ust_atr(s);R=[]
    for N in(50,20):
        lo=pd.Series(s.l).rolling(N-1).min().shift().to_numpy();hi=pd.Series(s.h).rolling(N-1).max().shift().to_numpy()
        yeni=(s.l<=lo)&(hi-s.l>=2*s.atr)
        for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,N,2,2.0,0.0,.382):
            if e<0:continue
            D=s.l[d]
            for k,(p2,e2,S2) in enumerate(ta.tekrar(s.h,s.l,s.c,s.atr,N,d,p,e,S)[0]):
                if e2<s.n-1 and s.gun[e2]>=np.datetime64('2011-01-01') and s.c[e2]>S2:
                    r=sn.kademe(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e2,S2,D+(s.h[p2]-D)/.382,s.tf in('1D','1W'))[0]
                    R.append((s.tf,N,s.gun[e2],min(k,1),r))
    return R
if __name__=='__main__':
    L=pickle.load(open('seriler.pkl','rb'));Q=[s for s in L if not(s.pazar=='ABD' and s.tf in('1h','4h'))]
    for s in L:
        if s.pazar=='ABD' and s.tf=='1h':
            t=(pd.Series(s.gun).astype('datetime64[ns]')+pd.Timedelta(hours=5)).dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None);b=pd.DataFrame(dict(t=t,o=s.o,h=s.h,l=s.l,c=s.c,v=s.v))
            for tf in('1h','4h'):
                x=v3.topla(b,tf);u=v3.anahtar(x.t,v3.UST[tf]).to_numpy();Q.append(NS(sym=s.sym,pazar='ABD',tf=tf,n=len(x),gun=x.t.to_numpy('datetime64[m]'),**{k:x[k].to_numpy(float) for k in 'ohlc'},atr=dt.wilder(*(x[k].to_numpy(float) for k in 'hlc'),14),hs=np.r_[u[1:]!=u[:-1],False]))
    with Pool(4) as P:F=pd.DataFrame([x for y in P.imap_unordered(f,Q,16) for x in y],columns='tf N gun k R'.split())
    F['gun']=pd.to_datetime(F.gun);F['R']=F.R.clip(upper=20)
    for tf in v3.TFS:
        o=F[F.tf==tf].gun.median()
        for N in(50,20):
            for k in(0,1):
                x=F[(F.tf==tf)&(F.N==N)&(F.k==k)];print(tf,N,['ilk','tekrar'][k],len(x),'R %.3f  1.yari %.3f 2.yari %.3f kaz %.3f'%(x.R.mean(),x.R[x.gun<=o].mean(),x.R[x.gun>o].mean(),(x.R>0).mean()))
