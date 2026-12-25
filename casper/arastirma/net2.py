import sys,glob,os; sys.path.insert(0,'/home/user/portfolio-midas/casper')
import numpy as np,pandas as pd,v3,dip_test as dt
from multiprocessing import Pool
S0='/tmp/claude-0/s/763525766974/scratchpad'
@dt.njit
def cik(o,h,l,c,hs,e,S,T3,haftalik,x,dmin,atr):
    n=len(c);m=dt.COST/2;E=c[e];kal=1.0;k=-m;HL=S;Pk=h[e];fz=False;pl=np.inf;hed=False;HH=-1.0;LL=np.inf
    for j in range(e+1,n):
        if not hed and T3>E and h[j]>=T3:
            f=max(o[j],T3);k+=.25*(f/E*(1-m)-1);kal=.75;hed=True
            if haftalik: Pk=max(Pk,h[j]);fz=False;pl=np.inf;HH=-1.0;LL=np.inf
        hf=haftalik and hed;HH=max(HH,h[j]);LL=min(LL,l[j])
        if not hf or hs[j]:
            H,L=(HH,LL) if hf else (h[j],l[j])
            if c[j]<HL:
                k+=kal*(c[j]/E*(1-m)-1);return k*E/(E-S)
            if not fz:
                if H>Pk: Pk=H;pl=np.inf
                else: pl=min(pl,L);fz=pl<=Pk-dt.PULL*(Pk-HL)
            else:
                pl=min(pl,L)
                if c[j]>Pk or (x<1 and Pk-pl>=dmin*atr[j] and c[j]>pl+x*(Pk-pl)):
                    if pl>HL: HL=pl
                    Pk=H;fz=False;pl=np.inf
            HH=-1.0;LL=np.inf
    k+=kal*(c[n-1]/E*(1-m)-1);return k*E/(E-S)
V=[(1,0),(.5,0),(.618,0),(.786,0),(.618,2),(.786,2)]
def hesap(a):
    s,G,hft=a;R=[]
    for e,S,D,P1,T3 in G[['e','S','D','P1','T3']].itertuples(index=False):
        e=int(e);d=e
        b=max(0,e-400); p=b+np.flatnonzero(s.h[b:e]==P1)[-1] if (s.h[b:e]==P1).any() else -1
        R.append([cik(s.o,s.h,s.l,s.c,s.hs,e,S,T3,hft,x,q,s.atr) for x,q in V]+[e-p if p>=0 else np.nan])
    return pd.DataFrame(R,index=G.index,columns=[f'v{x}_{q}' for x,q in V]+['sure'])
def tst(f,z):
    ok=f.notna();f=f[ok];z=z[ok];g=z.dt.to_period('Q' if (z.max()-z.min()).days>1500 else 'M');m=f.mean();u=(f-m).groupby(g).sum();G=len(u);return m,m/np.sqrt((u**2).sum()*G/(G-1))*len(f)
if __name__=='__main__':
    F=pd.read_pickle(S0+'/v3_sinyal.pkl');fs=sorted(glob.glob(S0+'/genis/*.csv'))
    with Pool(4) as p:
        S=[s for x in p.map(v3.yukle,[(f,f"{S0}/saat/{os.path.basename(f)}",None) for f in fs],chunksize=8) for s in x]
        J=[]
        for (tf,pz),X in F.groupby(['tf','pazar']):
            P=[s for s in S if s.tf==tf and s.pazar==pz]
            for i,G in X.groupby('i'):
                assert P[i].sym==G.sym.iloc[0]; J.append((P[i],G,tf in('1D','1W')))
        r=pd.concat(p.map(hesap,J,chunksize=16)); 
    F=F.join(r);F['R']=np.where(F.tf.isin(['1D','1W']),F.R_ust,F.R_kendi);print('doğrulama max fark',(F.R-F['v1_0']).abs().max());F.to_pickle(S0+'/net2.pkl')
    F['z']=pd.to_datetime(F.zaman);F['oran']=-F.sig;F['datr']=F.oran*F.ralli
    for tf in['1W','1D','4h','1h']:
        x=F[F.tf==tf];mid=x.z.median();print('==',tf,len(x))
        for c in r.columns[1:-1]:
            f=(x[c].clip(upper=20)-x['v1_0'].clip(upper=20));m,t=tst(f,x.z);print(' stop',c,'R',round(x[c].clip(upper=20).mean(),3),'şimdiki',round(x.v1_0.clip(upper=20).mean(),3),'fark',round(m,3),'t',round(t,1),'ilk/son',round(f[x.z<=mid].mean(),3),round(f[x.z>mid].mean(),3))
        for ad,K in(('oran',[.236,.382,.5,.618,.786,1.01]),('datr',[0,1,1.5,2,3,99]),('sure',[0,3,8,15,30,999])):
            for a,b in zip(K,K[1:]):
                y=x[(x[ad]>=a)&(x[ad]<b)]
                if len(y)<30: continue
                q=y.R.clip(upper=20);m,t=tst(q,y.z);print(f'  {ad} {a}-{b} %{100*len(y)/len(x):.0f} R {m:.2f} t {t:.1f} kaz {(q>0).mean():.2f} ilk {q[y.z<=mid].mean():.2f} son {q[y.z>mid].mean():.2f}')
