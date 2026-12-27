import sys; from ortak import *; from multiprocessing import Pool
def f(a):
    s,q=a; h=yukle(s)
    if len(h)<600: return None
    if q: h=yapay(h,1)
    g=gunluk(h); R=[]
    for r in range(60,len(g)-6,3):
        R+=olay(h,g,r,[g.h.values[r-19:r+1].max(),g.l.values[r-19:r+1].min(),g.c.ewm(span=21,adjust=False).mean().values[r]])
    X=pd.DataFrame(R,columns=SUT); X['t']=h.t.values[X.f.values.astype(int)] if len(X) else []; return X
if __name__=='__main__':
    for q in (0,1):
        for G_ in ('ON','OYNAK','BIST100','SP'):
            with Pool(4) as p: X=pd.concat([x for x in p.map(f,[(s,q) for s in liste(G_)]) if x is not None])
            z=ozet(X); print('YAPAY' if q else 'GERCEK',G_,{k:round(float(v),3) for k,v in z.items()})
