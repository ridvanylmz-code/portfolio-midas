import sys;sys.path[:0]=['/home/user/portfolio-midas/casper']
import requests,numpy as np,pandas as pd,dip_test as dt,stop_net as sn,v3
from types import SimpleNamespace as NS
def al(t,iv,rg):
    r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval={iv}&range={rg}",headers={"User-Agent":"Mozilla/5.0"},timeout=30).json()['chart']['result'][0];q=r['indicators']['quote'][0]
    x=pd.DataFrame({k:q[k2] for k,k2 in zip('ohlcv',('open','high','low','close','volume'))});x['t']=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).astype('datetime64[ns]')
    return x.dropna().iloc[:-1].reset_index(drop=True)
for t,tf in(('RKLB','4h'),('RKLB','1D'),('AAPL','1W')):
    b=al(t,'60m' if tf=='4h' else '1d','730d' if tf=='4h' else '20y')
    if tf=='1D':b['t']=b.t.dt.normalize()
    b=v3.topla(b,tf);u=v3.anahtar(b.t,v3.UST[tf]).to_numpy();s=NS(n=len(b),**{k:b[k].to_numpy(float) for k in 'ohlc'},hs=np.r_[u[1:]!=u[:-1],False]);s.atr=dt.wilder(s.h,s.l,s.c,14);ua=sn.ust_atr(s);bos=-1;R=[]
    for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,20,2,2.0,0.0,.382):
        if e<0 or e<=bos or e>=s.n-1:continue
        A=(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e,S,s.l[d]+(s.h[p]-s.l[d])/.382,tf!='4h');_,j2,j=sn.kademe(*A);bos=j;R.append((t,tf,str(b.t[e])[:16],round(s.c[e],2),'hassas',str(b.t[j2])[:16] if j2<j else '-','son',str(b.t[j])[:16],'açık' if j==s.n-1 else ''))
    [print(*x) for x in R[-3:]]
