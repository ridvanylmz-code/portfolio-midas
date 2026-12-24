import sys;sys.path[:0]=['/home/user/portfolio-midas/casper','/tmp/claude-0/s/763525766974/scratchpad']
import numpy as np,pandas as pd,requests,pickle,dip_test as dt,stop_net as sn,v3
from multiprocessing import Pool
@dt.njit
def ky(o,h,l,c,hs,atr,ua,e,S,T3,ust,iz,k1,r1,f1,b1,iki):
    """kural 1: düşüş>=k1 ATR ve >=r1, dönüş>=f1*düşüş ve >=b1 ATR. iki: ek olarak bugünkü kural (2 ATR, %38,2, yarısı)"""
    n=len(c);m=dt.COST/2;E=c[e];kal=1.0;k=-m;HL=S;Pk=h[e];pl=np.inf;hed=False;HH=-1.0;LL=np.inf;iz[0]=S
    for j in range(e+1,n):
        if not hed and T3>E and h[j]>=T3:
            k+=.25*(max(o[j],T3)/E*(1-m)-1);kal=.75;hed=True
            if ust: Pk=max(Pk,h[j]);pl=np.inf;HH=-1.0;LL=np.inf
        hf=ust and hed;HH=max(HH,h[j]);LL=min(LL,l[j])
        if not hf or hs[j]:
            H,L=(HH,LL) if hf else (h[j],l[j]);A=ua[j] if hf else atr[j]
            if np.isnan(A): A=0.0
            if c[j]<HL: iz[j-e]=HL;k+=kal*(c[j]/E*(1-m)-1);return k*E/(E-S),j,hed
            if H<=Pk: pl=min(pl,L)
            d=Pk-pl;ok=False
            if pl>HL and pl<1e300:
                ok=d>=k1*A and d>=r1*(Pk-HL) and c[j]>=pl+f1*d and c[j]>=pl+b1*A
                if iki and d>=2*A and d>=.382*(Pk-HL) and c[j]>=pl+.5*d: ok=True
            if ok: HL=pl;Pk=H;pl=np.inf
            elif H>Pk and not (b1>0 and pl<1e300 and pl>HL and d>=k1*A and d>=r1*(Pk-HL)): Pk=H;pl=np.inf
            HH=-1.0;LL=np.inf
        iz[j-e]=HL
    return (k+kal*(c[n-1]/E*(1-m)-1))*E/(E-S),n-1,hed
K={'bugünkü':(2,.382,.5,0,False),'A düşüş 1.25ATR,1/3,yarı':(1.25,1/3,.5,0,False),'A2 düşüş 1.25ATR,yarı':(1.25,0,.5,0,False),'B düşüş 1.25ATR, dönüş 2ATR':(1.25,0,0,2,False),'B3 düşüş 1.25ATR, dönüş 3ATR':(1.25,0,0,3,False),'C B+bugünkü':(1.25,0,0,2,True),'C3 B3+bugünkü':(1.25,0,0,3,True)}
def f(s):
    ua=sn.ust_atr(s);R=[]
    for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,50,2,2.0,0.0,.382):
        if e<0 or e>=s.n-1 or s.gun[e]<np.datetime64('2011-01-01'):continue
        T=s.l[d]+(s.h[p]-s.l[d])/.382;iz=np.empty(s.n-e)
        q=[ky(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e,S,T,s.tf in('1D','1W'),iz,*v) for v in K.values()]
        R.append([s.tf,s.gun[e]]+[x[0] for x in q]+[x[1]-e for x in q]+[sn.cik(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e,S,T,s.tf in('1D','1W'),iz)[0]])
    return R
if __name__=='__main__':
    r=requests.get("https://query1.finance.yahoo.com/v8/finance/chart/SGO.PA?interval=60m&range=2mo",headers={"User-Agent":"Mozilla/5.0"},timeout=30).json()['chart']['result'][0];q=r['indicators']['quote'][0]
    b=pd.DataFrame({k:q[k2] for k,k2 in zip('ohlc',('open','high','low','close'))}|{'t':pd.to_datetime(r['timestamp'],unit='s')}).dropna().iloc[:-1];o,h,l,c=(b[k].to_numpy(float) for k in 'ohlc');a=dt.wilder(h,l,c,14)
    for d,_,p,_f,e,S,*_ in list(dt.bul(h,l,c,a,50,2,2.0,0.0,.382))[-1:]:
        for ad,v in K.items():
            iz=np.empty(len(c)-e);ky(o,h,l,c,np.zeros(len(c),bool),a,a,e,S,l[d]+(h[p]-l[d])/.382,False,iz,*v);print(ad,[(str(b.t.iloc[e+i])[5:16],round(x,2)) for i,x in enumerate(iz) if i==0 or x!=iz[i-1]])
    with Pool(4) as pl: R=[x for y in pl.map(f,pickle.load(open('/tmp/claude-0/s/763525766974/scratchpad/seriler.pkl','rb')),chunksize=16) for x in y]
    n=len(K);F=pd.DataFrame(R);assert np.allclose(F[2],F[2+2*n]);F[1]=pd.to_datetime(F[1])
    for tf in v3.TFS:
        x=F[F[0]==tf];o=x[1].median();print('==',tf,len(x));k=x[1].dt.to_period('Q' if tf in('1W','1D') else 'M').astype(str)
        for i,ad in enumerate(K):
            y=x[2+i].clip(upper=20);z=x[2].clip(upper=20);g=dt.fark(y,z,k) if i else (0,0);print(f'  {ad:32} R {y.mean():.3f} ilk {y[x[1]<=o].mean():.3f} son {y[x[1]>o].mean():.3f} kaz {(y>0).mean():.3f} t {g[1]:.1f} bar {x[2+n+i].mean():.0f}')
