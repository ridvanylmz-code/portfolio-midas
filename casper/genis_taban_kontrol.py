#!/usr/bin/env python3
"""PLAN3'teki ±250 bar tabanının yanlı olup olmadığını yapay (avantajsız) fiyatta sınar, gerçek veride bütün tabanları yan yana verir.
  python3 casper/genis_taban_kontrol.py <genis_veri klasörü>   -> casper/genis_tabanlar.csv"""
import os, sys
import numpy as np,pandas as pd,glob,zlib
from multiprocessing import Pool
import dip_test as dt,sistem_test as st,genis_test as gt
from types import SimpleNamespace as NS
def tabanlar(s):
    out=[];W,dg,ks,er=st.CIKIS["T0"];bos=np.empty(0);k=int(s.n*.6)
    for d,q,p,fz,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,50,2,2.,0.):
        if e<0: continue
        D,P1,E,a=s.l[d],s.h[p],s.c[e],s.atr[e];T=D+(P1-D)*dt.KAT;geo=((E-S)/a,(E-D)/a,(T-E)/a)
        x=st.cik(s.o,s.h,s.l,s.c,e,S,D,T,W,dg,ks,er,bos)
        g=np.random.default_rng(zlib.crc32(f"{s.sym}{e}".encode()))
        w={'±250':np.r_[max(49,e-250):e,e+1:min(s.n-1,e+251)],'önce250':np.arange(max(49,e-250),e),'sonra250':np.arange(e+1,min(s.n-1,e+251)),'sonra20':np.arange(e+1,min(s.n-1,e+21)),
           'yarı':np.arange(49,k) if e<k else np.arange(k,s.n-1),'tüm':np.arange(49,s.n-1)}
        r=dict(R=x[0],y=100*x[1],bas=e/s.n)
        if hasattr(s,'pazar'): r.update(pazar=s.pazar,yil=int(str(s.b.t[e])[:4]),kume=str(pd.Timestamp(s.b.t[e]).tz_localize(None).to_period('Q')))
        else: r.update(kume=f"{s.sym}")
        for n,v in w.items():
            if len(v)>=10:
                z=gt.ras(s.o,s.h,s.l,s.c,s.atr,g.choice(v,min(150,len(v)),replace=False),*geo,W,dg); r[n]=z[0]; r[n+'_y']=100*z[2]
        out.append(r)
    return out
def yap(i):
    g=np.random.default_rng(1000+i);n=4000;v=np.exp(np.cumsum(g.normal(0,.05,n))*.3) if i%2 else np.ones(n)   # yarisi degisen oynaklik
    v=np.clip(v,.4,2.5);z=g.normal(0,1,(n,8))*(.006*v)[:,None];x=np.exp(np.cumsum((z-(.006*v)[:,None]**2/2).ravel())).reshape(n,8)*100
    o=np.r_[100,x[:-1,-1]];s=NS(sym=f"s{i}",n=n,o=o,h=np.maximum(o,x.max(1)),l=np.minimum(o,x.min(1)),c=x[:,-1]);s.atr=dt.wilder(s.h,s.l,s.c,14);return tabanlar(s)
def ger(f): return [r for s in gt.parcalar(f)[0] for r in tabanlar(s)]
def rapor(F, ad):
    return [dict(veri=ad, taban=n, n=len(F), casper_R=F.R.mean(), taban_R=F[n].mean(), **dict(zip(("fark", "t"), dt.fark(F.R, F[n], F.kume))),
                 t_tavanli=np.nan, t_yuzde=dt.fark(F.y, F[n + "_y"], F.kume)[1]) for n in ("±250", "önce250", "sonra250", "sonra20", "yarı", "tüm")]

if __name__ == "__main__":
    with Pool(4) as p:
        A = pd.DataFrame([r for x in p.map(yap, range(400), chunksize=4) for r in x])
        G = pd.DataFrame([r for x in p.map(ger, sorted(glob.glob(sys.argv[1] + "/*.csv")), chunksize=8) for r in x])
    L = rapor(A, "yapay (avantajsız)") + rapor(G, "gerçek, hepsi")
    for ad, m in (("gerçek, BIST", G.pazar == "BIST"), ("gerçek, ABD", G.pazar == "ABD"), ("gerçek, 2019 öncesi", G.yil < 2019), ("gerçek, 2019 sonrası", G.yil >= 2019)): L += rapor(G[m], ad)
    O = pd.DataFrame(L).drop(columns="t_tavanli").round(3); O.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "genis_tabanlar.csv"), index=False); print(O.to_string())
