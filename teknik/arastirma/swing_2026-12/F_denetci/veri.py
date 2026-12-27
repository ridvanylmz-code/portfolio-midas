import os,glob,numpy as np,pandas as pd
from numba import njit
K='/home/user/ar/'
ON=['BIST_BIENY','BIST_SASA','BIST_SMRTG','BIST_MIATK','BIST_THYAO','ABD_RKLB','ABD_CRWV','ABD_SGML','ABD_WYFI','ABD_UAMY']
END=['ABD_'+x for x in 'SPY QQQ IWM SMH LIT REMX UFO WGMI ^VIX'.split()]+['BIST_XU100','ABD_BNY','ABD_IP','BIST_ENTRA']
OY=set('_'.join(x.strip().split(',')) for x in open(K+'oynak.csv'))
def oku(p):
    d=pd.read_csv(p).dropna(subset=list('ohlc')); d=d[(d[list('ohlc')]>0).all(axis=1)].drop_duplicates('t')
    d['h']=d[list('ohlc')].max(axis=1); d['l']=d[list('ohlc')].min(axis=1); d['t']=pd.to_datetime(d.t); return d.sort_values('t').reset_index(drop=True)
def ind(d):
    c=d.c; pc=c.shift(); tr=np.maximum(d.h-d.l,np.maximum((d.h-pc).abs(),(d.l-pc).abs()))
    d['atr']=tr.ewm(alpha=1/14,adjust=False).mean(); d['s200']=c.rolling(200).mean(); d['e50']=c.ewm(span=50,adjust=False).mean()
    d['ibs']=((c-d.l)/(d.h-d.l)).where(d.h>d.l,.5); d['dv']=(c*d.v).rolling(20).median(); return d
def evren():
    for p in sorted(glob.glob(K+'d1/*.csv')):
        s=os.path.basename(p)[:-4]
        if s in END: continue
        yield ('ON' if s in ON else 'OYNAK' if s in OY else 'BIST' if s[0]=='B' else 'SP'),s,p
    for g in('yeni','son'):
        for p in sorted(glob.glob(K+g+'/*.csv')): yield g,os.path.basename(p)[:-4],p
@njit
def sim(o,h,l,c,lim,sig,dolumda,maxg,market):
    out=[]; n=len(c); i=0
    while i<n-2:
        if sig[i]:
            f=i+1; L=lim[i]
            if market or l[f]<=L:
                g=o[f] if market else min(o[f],L); x=-1
                for j in range(f if dolumda else f+1,min(f+maxg,n-1)+1):
                    if c[j]>c[j-1]: x=j+1;break
                if x<0: x=f+maxg+1
                if x<n:
                    out.append((i,f,x,g,o[x])); i=x-1; continue
        i+=1
    return out
