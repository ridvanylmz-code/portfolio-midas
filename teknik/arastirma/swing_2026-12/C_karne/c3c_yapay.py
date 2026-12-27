"""Bileşen ölçümünün yapay fiyatta yanlılığı: aynı uzaklıklar, karıştırılmış günler. Düzeltilmiş fark = gerçek − yapay."""
import warnings; warnings.filterwarnings('ignore')
import c3b_bilesen as M, ort as Q; from c3b_bilesen import *
off=C.assign(d=[(z.p-G[z.hisse].c.values[z.r])/G[z.hisse].atr.values[z.r] for z in C.itertuples()]); H0,G0=dict(H),dict(G); L=[]
for sd in range(8):
    for k in AD: H[k]=O.yapay(H0[k],sd); G[k]=O.gunluk(H[k])
    DN2={k:donus(k) for k in AD}
    c=off.assign(p=[G[z.hisse].c.values[z.r]+z.d*G[z.hisse].atr.values[z.r] for z in off.itertuples()]); L.append(isle(c,DN2,H,G,kontrol=4).assign(sd=sd))
Y=pd.concat(L); AI={1:'Fib düzeltme',2:'Fib uzatma',3:'Kanal/yelpaze',6:'EMA',7:'Yapı',8:'Hacim/ÇVWAP'}; X=pd.read_pickle('c3b.pkl'); 
for Z in (X,Y): Z['ail']=Z.aile.map(AI); Z['hep']='tüm'; Z['don']=100*Z.don.astype(float)
f=lambda Z,b,s,m:Z[m].groupby([b,'gercek'])[s].mean().unstack().pipe(lambda q:q[True]-q[False])
for b in ('hep','ail','bolgede','tur'):
    q=pd.DataFrame(dict(n=X[X.gercek&X.dok].groupby(b).size(),fark=f(X,b,'don',X.dok),yanli=f(Y,b,'don',Y.dok),atr=f(X,b,'atr',X.atr.notna()),atr_yanli=f(Y,b,'atr',Y.atr.notna())))
    q['duz']=q.fark-q.yanli; q['atr_duz']=q.atr-q.atr_yanli; print(q[q.n>=10].sort_values('duz',ascending=False).round(2).to_string())
