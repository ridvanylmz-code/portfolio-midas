"""EMA/Ichimoku çizgisi HER GÜN yenilenir (emir 1 gün geçerli); yalnız geliştirme."""
from olc import *; from cozum import tablo
def f(a):
    s,gr=a; h1=yukle(s)
    if len(h1)<900: return None
    g=gunluk(h1); S=Sev(h1,g); T=h1.t.values; rng=np.random.default_rng(sum(map(ord,s))); X=[]
    for r in range(80,len(g)-6):
        for t,al,L in S.al(r):
            if al in('ema','ichi','hema'):
                for x in olay(h1,g,r,[L],gun=1,rng=rng): X.append((t,al)+x+(T[int(x[4])],))
    return pd.DataFrame(X,columns=['tur','aile']+SUT+['t']).assign(grup=gr)
if __name__=='__main__':
    rs=np.random.default_rng(3); J=[]
    for gr in ('ON','OYNAK','BIST100','SP'): L=liste(gr); J+=[(s,gr) for s in (L if gr=='ON' else rs.choice(L,35,replace=False))]
    with Pool(2) as p: X=pd.concat([x for x in p.imap_unordered(f,J) if x is not None])
    print(tablo(X,['tur','yon']).round(3).to_string())
