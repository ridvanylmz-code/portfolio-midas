"""Saatlik doğrulama (h1 < 2026-03): önceki kapanış − k×ATR limiti; dolum sonrası saatlik barın kapanışı / gün sonu. Günlük barla aynı mı?"""
import sys; sys.path.insert(0,"/home/user/ar")
from ortak import *
from multiprocessing import Pool
def bir(a):
    s,g=a; h=yukle(s,'h1'); 
    if len(h)<300: return None
    d=gunluk(h); D=yukle(s,'d1',True).set_index('t'); o=[]
    c,l=h.c.values,h.l.values; op=h.o.values
    for r in range(20,len(d)-1):
        A=d.atr[r]; p=d.c[r]; a0,a1=d.i0[r+1],d.i1[r+1]
        for k in (.5,1,1.5):
            L=p-k*A
            if op[a0]<=L: continue
            z=np.where(l[a0:a1+1]<=L-.02*A)[0]
            if not len(z): continue
            i=a0+z[0]; o.append((g,k,d.t[r+1],100*(c[i]/L-1),100*(c[a1]/L-1),100*((op[a1+1]/L-1) if a1+1<len(c) else np.nan), D.l.get(d.t[r+1],np.nan)<=L-.02*A, z[0]))
    return pd.DataFrame(o,columns='g k t ilk_saat gun_sonu ertesi_acilis gunlukte_de saat'.split())
if __name__=='__main__':
    q=np.random.default_rng(1); A=[(s,g) for g in ['SP','BIST100','OYNAK','ON'] for s in (sorted(q.choice(liste(g),100,replace=False)) if g=='SP' else liste(g))]
    with Pool(2) as p: X=pd.concat([x for x in p.map(bir,A) if x is not None])
    pd.set_option('display.width',200); T=X.groupby(['g','k'])[['ilk_saat','gun_sonu','ertesi_acilis','gunlukte_de']].mean(); T['n']=X.groupby(['g','k']).size()
    w=X.assign(w=X.t.dt.to_period('W')).groupby(['g','k','w']).gun_sonu.agg(['sum','count']).reset_index()
    T['t_gunsonu']=[ (lambda v:(lambda b:v[:,0].sum()/v[:,1].sum()/b.std())((lambda i:v[i,0].sum(1)/v[i,1].sum(1))(q.integers(0,len(v),(500,len(v))))))(w[(w.g==g)&(w.k==k)][['sum','count']].values) for g,k in T.index]; print(T.round(3).to_string())
