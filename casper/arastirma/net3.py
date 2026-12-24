import sys,glob,os,inspect,itertools,pickle; sys.path.insert(0,'/home/user/portfolio-midas/casper')
import numpy as np,pandas as pd,v3,dip_test as dt
from multiprocessing import Pool
from numba import njit
S0='/tmp/claude-0/s/763525766974/scratchpad'
src=inspect.getsource(dt.bul.py_func); src=src[src.index('def bul'):].replace('tip, k, X):','tip, k, X, PULL):').replace('def bul','def bul2'); ns=dict(np=np,WARM=dt.WARM); exec(src,ns); bul2=njit(ns['bul2'])
@njit
def eski(o,h,l,c,hs,e,S,T3,ust,ua,atr,k0,r,b,f):
    n=len(c);m=dt.COST/2;E=c[e];kal=1.0;k=-m;HL=S;Pk=h[e];fz=False;pl=np.inf;hed=False;HH=-1.0;LL=np.inf
    for j in range(e+1,n):
        if not hed and T3>E and h[j]>=T3:
            g=max(o[j],T3);k+=.25*(g/E*(1-m)-1);kal=.75;hed=True
            if ust: Pk=max(Pk,h[j]);fz=False;pl=np.inf;HH=-1.0;LL=np.inf
        hf=ust and hed;HH=max(HH,h[j]);LL=min(LL,l[j])
        if not hf or hs[j]:
            H,L=(HH,LL) if hf else (h[j],l[j])
            if c[j]<HL: k+=kal*(c[j]/E*(1-m)-1);return k*E/(E-S)
            if not fz:
                if H>Pk: Pk=H;pl=np.inf
                else: pl=min(pl,L);fz=pl<=Pk-.236*(Pk-HL)
            else:
                pl=min(pl,L)
                if c[j]>Pk:
                    if pl>HL: HL=pl
                    Pk=H;fz=False;pl=np.inf
            HH=-1.0;LL=np.inf
    k+=kal*(c[n-1]/E*(1-m)-1);return k*E/(E-S)
@njit
def net(o,h,l,c,hs,e,S,T3,ust,ua,atr,k0,r,b,f):
    """Net dip: son dipten tepeye yükselişin en az r'si ve en az k0 ATR düşüş; kapanışla dipten b ATR ve düşüşün f'i kadar dönüş."""
    n=len(c);m=dt.COST/2;E=c[e];kal=1.0;k=-m;HL=S;Pk=h[e];pl=np.inf;hed=False;HH=-1.0;LL=np.inf
    for j in range(e+1,n):
        if not hed and T3>E and h[j]>=T3:
            g=max(o[j],T3);k+=.25*(g/E*(1-m)-1);kal=.75;hed=True
            if ust: Pk=max(Pk,h[j]);pl=np.inf;HH=-1.0;LL=np.inf
        hf=ust and hed;HH=max(HH,h[j]);LL=min(LL,l[j])
        if not hf or hs[j]:
            H,L=(HH,LL) if hf else (h[j],l[j]); A=ua[j] if hf else atr[j]
            if c[j]<HL: k+=kal*(c[j]/E*(1-m)-1);return k*E/(E-S)
            if H<=Pk: pl=min(pl,L)
            d=Pk-pl
            if pl>HL and pl<1e300 and A>0 and d>=k0*A and d>=r*(Pk-HL) and c[j]>=pl+b*A and c[j]>=pl+f*d: HL=pl;Pk=H;pl=np.inf
            elif H>Pk: Pk=H;pl=np.inf
            HH=-1.0;LL=np.inf
    k+=kal*(c[n-1]/E*(1-m)-1);return k*E/(E-S)
G=[('simdiki',eski,1,(0,0,0,0)),('simdiki_kendi',eski,0,(0,0,0,0))]
for u in(1,0):
    for k0,r,(b,f) in itertools.product((0,1.5,2,3),(0,.382,.5),((1,0),(2,0),(0,.5))):
        if k0==0 and r==0: continue
        G.append((f'{"ust" if u else "kendi"} k{k0} r{r} b{b} f{f}',net,u,(k0,r,b,f)))
def uatr(s):
    k=np.flatnonzero(s.hs); a=np.full(s.n,np.nan)
    if len(k)>15:
        b=np.r_[0,k[:-1]+1]; H=np.array([s.h[x:y+1].max() for x,y in zip(b,k)]);L=np.array([s.l[x:y+1].min() for x,y in zip(b,k)]); a[k]=dt.wilder(H,L,s.c[k],14)
    return a
BAS=np.datetime64('2011-01-01')
def is_(s):
    ua=uatr(s);R=[]
    for q in(.236,.382,.5):
        for d,_,p,fz,e,S,*_x in bul2(s.h,s.l,s.c,s.atr,50,2,2.0,0.0,q):
            if e<0 or e>=s.n-1 or s.gun[e]<BAS: continue
            D,P1,E=s.l[d],s.h[p],s.c[e];T=D+(P1-D)/.382;hft=s.tf in('1D','1W')
            gg=G if q==.236 else SEC
            R.append((s.sym,s.pazar,s.tf,q,s.gun[e],(E-S)/E)+tuple(fn(s.o,s.h,s.l,s.c,s.hs,e,S,T,bool(u and hft),ua,s.atr,*a) if (hft or u or ad=='simdiki') else np.nan for ad,fn,u,a in G))
    return R
SEC=G
def yuk():
    f=S0+'/seriler.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    fs=sorted(glob.glob(S0+'/genis/*.csv'))
    with Pool(4) as p: S=[s for x in p.map(v3.yukle,[(f_,f"{S0}/saat/{os.path.basename(f_)}",None) for f_ in fs],chunksize=8) for s in x]
    pickle.dump(S,open(f,'wb'));return S
if __name__=='__main__':
    S=yuk()
    with Pool(4) as p: R=[r for x in p.map(is_,S,chunksize=16) for r in x]
    F=pd.DataFrame(R,columns=['sym','pazar','tf','pull','z','risk']+[g[0] for g in G]);F.to_pickle(S0+'/net3.pkl')
    o=pd.read_pickle(S0+'/v3_sinyal.pkl');o['R']=np.where(o.tf.isin(['1D','1W']),o.R_ust,o.R_kendi)
    for tf in v3.TFS: a=F[(F.tf==tf)&(F.pull==.236)];b=o[o.tf==tf];print('denetim',tf,len(a),len(b),a.simdiki.mean(),b.R.mean())
