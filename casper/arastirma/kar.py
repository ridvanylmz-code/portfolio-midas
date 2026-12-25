import sys,json,glob;sys.path.insert(0,'/home/user/portfolio-midas/casper')
import numpy as np,pandas as pd,stop_net as sn,dip_test as dt,v3
f=glob.glob('/root/.claude/projects/-home-user-portfolio-midas/*/tool-results/toolu_01Kizh4qkDFPLDcbG2UHsdJJ.txt')[0]
t=open(f).read();v=json.JSONDecoder().raw_decode(t[t.index('{'):])[0]['values']
T=pd.Series(np.array(v['plots']['plot_0'],float),pd.to_datetime(v['t'],unit='s').normalize())
S0='/tmp/claude-0/s/763525766974/scratchpad'
import os
f=[x for x in (S0+'/tar/gunluk/ABD_RKLB.csv',S0+'/genis/ABD_RKLB.csv') if os.path.exists(x)][0]
s=[x for x in v3.yukle((f,None,None)) if x.tf=='1D'][0];ua=sn.ust_atr(s);P=pd.Series(np.nan,pd.to_datetime(s.gun).normalize());son=-1;plan=[]
for d,p,e,S in sorted(((d,p,e,S) for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,50,2,2.0,0.0) if 0<=e<s.n-1),key=lambda x:x[2]):
    if e<son: continue
    iz=np.empty(s.n-e);R,x,h=sn.cik(s.o,s.h,s.l,s.c,s.hs,s.atr,ua,e,S,s.l[d]+(s.h[p]-s.l[d])/.382,True,iz);son=x+h
    P.iloc[e:x+1]=iz[:x-e+1];plan.append((str(s.gun[e])[:10],round(S,2),str(s.gun[x])[:10],bool(h),sorted(set(np.round(iz[:x-e+1],2)))))
def ozet(q):
    q=q.dropna();return [ (str(a)[:10],round(b,2)) for a,b in q[q.diff().abs().fillna(1)>.005].items()]
i=T.index[0];print('TV',ozet(T));print('PY',ozet(P[P.index>=i]));print(plan[-12:])
