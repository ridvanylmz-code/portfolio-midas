"""python3 cozum.py <h1|d1> <gercek|yapay>  -> tür tablosu. Uzaklık eşli kıyas: sahteler gerçek seviyelerin uzaklık dağılımına ağırlıklanır."""
import sys; sys.path.insert(0,"/home/user/ar")
from ortak import *
import sys; from math import erfc,sqrt
SB=[.1,.35,.6,.9,1.3,1.8,2.5,4.01]
def es(X,HAVUZ=None,B=600,deger='atr'):
    """X: gerçek satırlar; HAVUZ: kıyas sahteleri. Uzaklık kutusu × grup × yön içinde fark, hafta bloklu bootstrap."""
    a=X[X.gercek]; b=(X if HAVUZ is None else HAVUZ); b=b[~b.gercek]
    if len(a)<60 or a.t.dt.to_period('W').nunique()<15: return None
    kod=lambda z:(z.grup.astype(str)+z.yon.astype(int).astype(str)).values+np.digitize(z.uzak.abs(),SB).astype(str)
    ka,kb=kod(a),kod(b); K,ia=np.unique(ka,return_inverse=True); ib=np.searchsorted(K,kb); ib=np.minimum(ib,len(K)-1); ok=K[ib]==kb; b=b[ok]; ib=ib[ok]
    wa,wb=a.t.dt.to_period('W').astype('int64').values,b.t.dt.to_period('W').astype('int64').values; W=np.unique(np.r_[wa,wb]); wa,wb=np.searchsorted(W,wa),np.searchsorted(W,wb); n,m=len(W),len(K)
    def t2(w,i,v): return np.bincount(w*m+i,v,n*m).reshape(n,m)
    A1,A0,B1,B0=t2(wa,ia,a[deger].values),t2(wa,ia,None),t2(wb,ib,b[deger].values),t2(wb,ib,None)
    def st(c): a1,a0,b1,b0=c@A1,c@A0,c@B1,c@B0; g=a0*(b0>0); return ((a1-a0*np.where(b0>0,b1/np.maximum(b0,1),0))*(b0>0)).sum(-1)/g.sum(-1)
    C=np.random.default_rng(0).multinomial(n,np.ones(n)/n,B).astype(float); f=st(np.ones(n)); bs=st(C).std()
    return dict(n=len(a),gercek=a[deger].mean(),fark=f,t=f/bs)
def bh(p,q=.1):
    p=np.asarray(p); o=np.argsort(p); m=len(p); k=np.where(p[o]<=q*np.arange(1,m+1)/m)[0]; r=np.zeros(m,bool)
    if len(k): r[o[:k[-1]+1]]=True
    return r
P2=lambda t:erfc(abs(t)/sqrt(2))
def tablo(X,g=['tur','yon']):
    R=[]
    for k,x in X.groupby(g):
        z=es(x)
        if z: R.append((*k,z['n'],z['gercek'],z['fark'],z['t']))
    T=pd.DataFrame(R,columns=g+['n','gercek','fark','t']); T['p']=T.t.map(P2); T['BH']=bh(T.p); return T
if __name__=='__main__':
    pd.set_option('display.width',200); X=pd.read_pickle(f'{sys.argv[1]}_{sys.argv[2]}_X.pkl'); print(len(X), X[X.gercek].grup.value_counts().to_dict())
    X['tz']=X.tur.str.replace(r'_z\d','',regex=True).where(X.aile.isin(['fib','fibU']),X.tur)
    T=tablo(X,['tz','yon']); u=T.pivot(index='tz',columns='yon',values=['n','fark','t']).round(3); print(u.to_string()); print('BH geçen:',T[T.BH].round(4).to_string()); print('test',len(T),'std t',T.t.std().round(2),'|t|>2:',(T.t.abs()>2).sum(),' t>2',(T.t>2).sum())
    G=tablo(X,['tz','yon','grup']); print('grup testi',len(G),'t>2',(G.t>2).sum(),'t<-2',(G.t<-2).sum()); print(G[G.BH].round(4).to_string()); G.to_csv(f'{sys.argv[1]}_{sys.argv[2]}_grup.csv')
