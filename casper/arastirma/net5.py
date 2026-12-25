import sys;sys.path[:0]=['/home/user/portfolio-midas/casper']
import numpy as np,pandas as pd,pickle,dip_test as dt,stop_net as sn,v3
from multiprocessing import Pool
def f(s):
    ua=sn.ust_atr(s);R=[]
    for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,50,2,2.0,0.0,.382):
        if e<0 or e>=s.n-1 or s.gun[e]<np.datetime64('2011-01-01'):continue
        a=(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e,S,s.l[d]+(s.h[p]-s.l[d])/.382,s.tf in('1D','1W'));iz=np.empty(s.n-e)
        k,j2,j=sn.kademe(*a);R.append([s.tf,s.gun[e],sn.cik(*a,iz)[0],k,sn.cik(*a,iz,*sn.HASSAS['1h'])[0],j2<j,j-e,j2-e])
    return R
if __name__=='__main__':
    with Pool(4) as P: F=pd.DataFrame([x for y in P.map(f,pickle.load(open(sys.path[0]and '/tmp/claude-0/s/763525766974/scratchpad/seriler.pkl','rb')),chunksize=16) for x in y])
    F[1]=pd.to_datetime(F[1])
    for tf in v3.TFS:
        x=F[F[0]==tf];o=x[1].median();k=x[1].dt.to_period('Q' if tf in('1W','1D') else 'M').astype(str);z=x[2].clip(upper=20)
        print(tf,len(x),'hassas once: %.2f bar %d/%d'%(x[5].mean(),x[7].mean(),x[6].mean()))
        for i,ad in((2,'normal'),(3,'kademe'),(4,'hepsi hassas')):
            y=x[i].clip(upper=20);print(f'  {ad:13} R {y.mean():.3f} ilk {y[x[1]<=o].mean():.3f} son {y[x[1]>o].mean():.3f} kaz {(y>0).mean():.3f} t {dt.fark(y,z,k)[1] if i>2 else 0:.1f} std {y.std():.2f}')
