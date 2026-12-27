"""Sıfır denetimi + limit dolumunun ilk gün/sonraki gün ayrışması."""
from motor import *; from tara import hisse; from multiprocessing import Pool
KU=[(g,f,c) for g in ['her+.5','her+1','her+1.5','ibs<.2','ibs<.2+.5','rsi2<10','rsi2<10+.5','e21','kirilim20'] for f in ['yok','trend'] for c in ['ilkyukselen','EMA10ustu']]
def bir(a): return calis(a[0],a[1],KU,yap=a[2])
def gun1(a):
    s,g=a; d=oku(s)
    if d is None: return None
    G=gost(d); pc=d.c.shift(); A=G.A.shift(); o=[]
    for k in (.5,1,1.5,2):
        L=pc-k*A; m=(d.l<=L)&(d.o>L)&(A/pc<.25)&(np.arange(len(d))>210); m2=m&(d.l<=L-.02*A)
        o.append((g,k,m.sum(),(100*(d.c/L-1))[m].sum(),m2.sum(),(100*(d.c/L-1))[m2].sum(),(100*(d.o.shift(-1)/d.c-1))[m].sum()))
    return pd.DataFrame(o,columns='g k n s n2 s2 gece'.split())
if __name__=='__main__':
    pd.set_option('display.width',250,'display.max_rows',500)
    with Pool(2) as p:
        A=[(s,g) for g in ['SP','BIST100','OYNAK'] for s in hisse(g)]
        X=pd.concat(p.map(gun1,A)).groupby(['g','k']).sum(); X['dolum->kapanis%']=X.s/X.n; X['0.02ATR gecince']=X.s2/X.n2; X['gece%']=X.gece/X.n; print(X.round(3))
        for g in ['SP','BIST100','OYNAK']:
            R={}
            for ad,y in (('gercek',None),('karisik',7),('yuruyus',-3)):
                Z=pd.concat([x for x in p.map(bir,[(s,g,y) for s in hisse(g)[:80]],chunksize=4) if x is not None]); T=tablo(Z,KU).set_index(['giris','filtre','cikis'])
                R[ad]=T[['n','net','rast','fark','t_fark']]
            print(g); print(pd.concat(R,axis=1).round(2).to_string())
