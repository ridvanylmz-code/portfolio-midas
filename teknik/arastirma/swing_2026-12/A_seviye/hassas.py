"""python3 hassas.py h1 : dönüş yoğunluğu (gerçek/sahte), kaydırma profili, kesişim, dokunuş, trend, uzaklık."""
from cozum import *; import os; pd.set_option('display.width',220)
a=sys.argv[1]; V=[q for q in ('gercek','yapay') if os.path.exists(f'{a}_{q}_P.pkl')]
tz=lambda d:d.tur.str.replace(r'^(fib._[\d.]+)_z\d',r'\1',regex=True)
def oran(D,B=500):
    W,i=np.unique(D.t.dt.to_period('W').astype('int64'),return_inverse=True); c=np.random.default_rng(0).multinomial(len(W),np.ones(len(W))/len(W),B).astype(float); o=[len(D)]
    for b in ('10','25','50'):
        g=np.bincount(i,D['g'+b]);s=np.bincount(i,D['s'+b]); r=g.sum()/s.sum(); o+=[r,np.log(r)/np.log((c@g)/(c@s)).std()]
    return o
KS=['n','o10','t10','o25','t25','o50','t50']; TUM={}
for q in V:
    D=pd.read_pickle(f'{a}_{q}_D.pkl'); D=D[D.d.abs()>=1.1].assign(tz=lambda x:tz(x)); TUM[q]=pd.DataFrame({k:oran(x) for k,x in D.groupby('tz') if len(x)>400},index=KS).T
    print('YOĞUNLUK',q,'(|uzaklık|>=1,1)','hepsi',np.round(oran(D),3)); print(pd.DataFrame({k:oran(x) for k,x in D.groupby(['grup','yon'])},index=KS).T.round(3).to_string())
    print(' kesişim',{int(k):np.round(oran(x),2).tolist() for k,x in D.groupby(D.kes.clip(upper=3))})
T=pd.concat(TUM,axis=1).round(2) if len(V)>1 else TUM[V[0]].round(2); print(T.to_string())
for q in V:
    P=pd.read_pickle(f'{a}_{q}_P.pkl'); K=[c for c in P if c not in('tur','yon','kes','grup')]
    print('PROFİL',q); print(pd.DataFrame({f'{y}_{ad}':x[K].mean() for y in (1,-1) for ad,x in (('hep',P[P.yon==y]),('kes>=2',P[(P.yon==y)&(P.kes>=2)]))}).round(4).T.to_string()); print(' dolum',P[P.yon==1][K].notna().mean().round(2).to_dict())
for q in V:
    X=pd.read_pickle(f'{a}_{q}_X.pkl'); X=X.assign(kes=X.kes.clip(upper=3),dk=pd.cut(X.dok,[-1,0,3,20],labels=['ilk','1-3','4+']).astype(str),uz=pd.cut(X.d0.abs(),[0,.5,1,2,4]).astype(str)); X['yontr']=X.trend.astype(int)
    print('KOŞUL',q)
    for k in ('kes','dk','yontr','uz'):
        print(tablo(X,[k,'yon']).round(3).to_string(index=False))
    print(tablo(X[X.kes>=2],['grup','yon']).round(3).to_string(index=False)); Y=X[(X.kes>=2)&(X.dk=='ilk')]; print('kes>=2 & ilk'); print(tablo(Y,['yon']).round(3).to_string(index=False))
