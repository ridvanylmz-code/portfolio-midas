"""Kenar farkı (eşli), tek işlem etkisi, yapay fiyatta sıfır denetimi, puan.py yanlılığı"""
from c2_para import *; import ort as M
X=pd.read_pickle('c2.pkl'); X['s']=(~X.gercek).cumsum()  # sıra
K1=X[X['mod']=='kapanis'].reset_index(drop=True); K1['sid']=np.repeat(np.arange(len(K1)//3),3)
for y in (1,-1):
    for g in (True,False):
        P=K1[(K1.y==y)&(K1.gercek==g)].pivot(index='sid',columns='kenar',values='yuzde').join(K1.drop_duplicates('sid').set_index('sid').t)
        for a in ('orta','uzak'): m=boot(P[a]-P.ilk,P.t); print('AL' if y>0 else 'SAT','gerçek' if g else 'sahte',a,'− ilk, sinyal başı %',{k:round(float(v),2) for k,v in m.items()})
a=K1[K1.gercek&K1.dol]
for y in (1,-1):
    for k in KEN:
        v=a[(a.y==y)&(a.kenar==k)].sort_values('yuzde',ascending=False); print(y,k,'toplam',round(v.yuzde.sum(),1),'en iyi 3 çıkınca ort',round(v.yuzde.iloc[3:].mean(),2),'medyan',round(v.yuzde.median(),2),'en iyiler',list(zip(v.hisse[:3],v.t.dt.strftime('%d.%m')[:3],v.yuzde[:3].round(1))), 'en kötü',round(v.yuzde.min(),1))
print(a.groupby(['y','hisse','kenar']).yuzde.agg(['size','sum']).unstack().round(1).to_string())
# yapay
B=bolge(); R=[]
H0,G0=dict(M.H),dict(M.G)
for sd in range(12):
    for k in AD: M.H[k]=O.yapay(H0[k],sd); M.G[k]=O.gunluk(M.H[k])
    B2=B.copy(); p2=np.array([M.G[z.hisse].c.values[z.r] for z in B.itertuples()]); A2=np.array([M.G[z.hisse].atr.values[z.r] for z in B.itertuples()])
    B2['alt']=p2+(B.alt-B.p)/B.A*A2; B2['ust']=p2+(B.ust-B.p)/B.A*A2; B2['w']=B2.ust-B2.alt; B2['p']=p2; B2['A']=A2
    R.append(calis(B2,4,('kapanis',)).assign(sd=sd))
R=pd.concat(R); R=R[R.dol]
print('YAPAY fark ATR'); print(R.groupby(['y','kenar','sd']).apply(lambda x:x[x.gercek].atr.mean()-x[~x.gercek].atr.mean()).groupby(['y','kenar']).agg(['mean','sem']).round(3)); print(R[R.gercek].groupby(['y','kenar']).atr.mean().round(3))
