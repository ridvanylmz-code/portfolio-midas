import pandas as pd,numpy as np
R=pd.read_pickle('/home/user/ar/F_denetci/islem.pkl');R=R[R.t if 0 else (R.ts>='2016')]
def oz(X):
    if len(X)<5: return dict(n=len(X))
    G=X.groupby('tf').net.mean();H=X.groupby(X.tf.dt.to_period('W')).net.agg(['sum','count']);m=X.net.mean();t=m/(np.sqrt(((H['sum']-m*H['count'])**2).sum())/len(X)); g=G.mean();hg=G.groupby(G.index.to_period('W')).agg(['sum','count']);tg=g/(np.sqrt(((hg['sum']-g*hg['count'])**2).sum())/len(G))
    return dict(n=len(X),isl=round(m,2),t=round(t,1),gun=round(g,2),tg=round(tg,1),med=round(X.net.median(),2),alfa=round((X.net-X.mk).mean(),2))
for ad in('kural','ibs_yok','piyasa_alis','trend_yok','siki_dolum'):
    A=R[(R.ad==ad)&(R.s.str[0]=='A')&R.g.isin(['yeni','son','OYNAK','SP'])]
    for gr,S in(('SON',A[A.g=='son']),('hepsi',A)):
        for dv in(2e6,2e7):
            x=S[S.dv>=dv]; print(ad,gr,f'{dv:.0e}','16-21',oz(x[x.tf<'2022']),'| 22+',oz(x[x.tf>='2022']))
A=R[(R.ad=='kural')&(R.s.str[0]=='A')&(R.dv>=2e6)&(R.g!='ON')&(R.tf>='2022')]
for a in('ibs_yok','trend_yok','piyasa_alis'):
    B=R[(R.ad==a)&(R.s.str[0]=='A')&(R.dv>=2e6)&(R.g!='ON')&(R.tf>='2022')]; d=(A.groupby('tf').net.mean()-B.groupby('tf').net.mean()).dropna(); w=d.groupby(d.index.to_period('W')).mean(); print('ayni gun fark',a,len(d),round(d.mean(),2),round(w.mean()/w.std()*len(w)**.5,1))
c=A.groupby('tf').net.agg(['mean','size']); print(c.groupby(pd.cut(c['size'],[0,3,10,30,999]))['mean'].agg(['mean','size'])); print('en iyi 10 gun toplam payi',(A.groupby('tf').net.sum().nlargest(10).sum()/A.net.sum()).round(2)); 
O=R[(R.g=='ON')&(R.tf>='2022')]
for ad in('kural','ibs_yok','trend_yok','dusuk_oyn'): print('ON',ad,oz(O[O.ad==ad]), O[O.ad==ad].groupby(O.tf.dt.year).size().to_dict()); 
print(O[O.ad=='kural'].groupby('s').net.agg(['size','mean','sum']).round(1))
