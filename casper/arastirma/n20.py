import sys;sys.path[:0]=['/home/user/portfolio-midas/casper']
import numpy as np,pandas as pd,pickle,dip_test as dt,stop_net as sn,v3
from types import SimpleNamespace as NS
from multiprocessing import Pool
def f(s):
    ua=sn.ust_atr(s);R=[]
    for N in(50,20):
        for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,N,2,2.0,0.0,.382):
            if e<0 or e>=s.n-1 or s.gun[e]<np.datetime64('2011-01-01'):continue
            k,j2,j=sn.kademe(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e,S,s.l[d]+(s.h[p]-s.l[d])/.382,s.tf in('1D','1W'));R.append((s.tf,N,s.gun[e],k,s.c[e]/S-1,j-e))
    return R
if __name__=='__main__':
    L=pickle.load(open('/tmp/claude-0/s/763525766974/scratchpad/seriler.pkl','rb'));Q=[s for s in L if not(s.pazar=='ABD' and s.tf in('1h','4h'))]
    for s in L:
        if s.pazar=='ABD' and s.tf=='1h':
            t=(pd.Series(s.gun).astype('datetime64[ns]')+pd.Timedelta(hours=5)).dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None);b=pd.DataFrame(dict(t=t,o=s.o,h=s.h,l=s.l,c=s.c,v=s.v))
            for tf in('1h','4h'):
                x=v3.topla(b,tf);u=v3.anahtar(x.t,v3.UST[tf]).to_numpy();Q.append(NS(sym=s.sym,pazar='ABD',tf=tf,n=len(x),gun=x.t.to_numpy('datetime64[m]'),**{k:x[k].to_numpy(float) for k in 'ohlc'},atr=dt.wilder(*(x[k].to_numpy(float) for k in 'hlc'),14),hs=np.r_[u[1:]!=u[:-1],False]))
    with Pool(4) as P:F=pd.DataFrame([x for y in P.imap_unordered(f,Q,16) for x in y],columns='tf N gun R risk bar'.split())
    F['gun']=pd.to_datetime(F.gun);F['R']=F.R.clip(upper=20)
    for tf in v3.TFS:
        X=F[F.tf==tf];o=X.gun.median()
        for N in(50,20):x=X[X.N==N];print(tf,N,'n',len(x),'R %.3f ilk %.3f son %.3f kaz %.3f risk%% %.1f bar %.0f'%(x.R.mean(),x.R[x.gun<=o].mean(),x.R[x.gun>o].mean(),(x.R>0).mean(),100*x.risk.median(),x.bar.mean()))
