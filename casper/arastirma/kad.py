# SGML ve SGO 1 saat: Python'da kademeli stopun olayları (göstergeyle karşılaştırma)
import sys;sys.path[:0]=['/home/user/portfolio-midas/casper']
import requests,numpy as np,pandas as pd,dip_test as dt,stop_net as sn
for t in('SGML','SGO.PA','RKLB'):
    r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=60m&range=6mo",headers={"User-Agent":"Mozilla/5.0"},timeout=30).json()['chart']['result'][0];q=r['indicators']['quote'][0]
    b=pd.DataFrame({k:q[k2] for k,k2 in zip('ohlc',('open','high','low','close'))}|{'t':r['timestamp']}).dropna().iloc[:-1];o,h,l,c=(b[k].to_numpy(float) for k in 'ohlc');a=dt.wilder(h,l,c,14);f=np.zeros(len(c),bool);bos=-1
    for d,_,p,_f,e,S,*_ in dt.bul(h,l,c,a,50,2,2.0,0.0,.382):
        if e<0 or e<=bos or e>=len(c)-1: continue
        A=(o,h,l,c,f,a,a,e,S,l[d]+(h[p]-l[d])/.382,False);_,j2,j=sn.kademe(*A);bos=j;z=[np.empty(len(c)-e) for _ in 'ab'];sn.cik(*A,z[0]);sn.cik(*A,z[1],*sn.HASSAS['1h'])
        print(t,b.t.iloc[e],'giriş %.2f'%c[e],'| hassas çıkış',b.t.iloc[j2],'%.2f'%z[1][j2-e] if j2<j else '-','| çıkış',b.t.iloc[j],'%.2f'%z[0][j-e],'(açık)' if j==len(c)-1 else '')
