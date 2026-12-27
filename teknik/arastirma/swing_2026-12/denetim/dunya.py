"""Dünya araştırmasının kuralları, kaynaktaki ayarla (ayar aranmadı). Alım: sinyal kapanışı -> ertesi açılış; çıkış aynı şekilde.
Fark = işlem getirisi - aynı günlerde aynı grubun eşit ağırlıklı ortalama getirisi (brüt/brüt)."""
import sys; sys.path.insert(0,'/home/user/ar'); from ortak import *; from multiprocessing import Pool
M={'BIST100':.003,'ON':.003,'OYNAK':.003,'SP':.001}
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); a=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/a)
def tut(giris,cikis,o,mx=250):
    """giris/cikis: kapanışta bool. Döner (sinyal i, alış i+1, satış j+1)."""
    R=[];n=len(o);i=0
    while i<n-2:
        if giris[i]:
            j=i+1
            while j<n-2 and not cikis[j] and j-i<mx: j+=1
            R.append((i,i+1,j+1)); i=j
        i+=1
    return R
def tek(a):
    s,g=a; d=yukle(s,'d1',True); 
    if len(d)<300: return []
    d=d[(d.c.pct_change().abs()<.6)|d.c.pct_change().isna()].reset_index(drop=True)
    c,o,h,l=d.c,d.o,d.h,d.l; A=atr(d,42).values; S2=c.rolling(200).mean(); r2=rsi(c,2); ib=(c-l)/(h-l).replace(0,np.nan)
    ov=o.values; cv=c.values; Z=c.cummax().values; out=[]
    k={'RSI2<10 + SMA200':tut(((c>S2)&(r2<10)).values,(c>c.rolling(5).mean()).values,ov,30),'RSI2<10 filtresiz':tut(((r2<10)&S2.notna()).values,(c>c.rolling(5).mean()).values,ov,30),
       'IBS<0,1 ertesi gün sat':[(i,i+1,i+2) for i in np.where((ib<.1).values)[0] if 200<i<len(c)-3]}
    zg=[];i=250
    while i<len(cv)-2:
        if cv[i]>=Z[i]:
            st=cv[i]-10*A[i]; j=i+1
            while j<len(cv)-2:
                if cv[j]<st: break
                st=max(st,Z[j]-10*A[j]); j+=1
            zg.append((i,i+1,j+1)); i=j
        i+=1
    k['Zirve + 10 ATR42 stop']=zg
    for ad,T in k.items():
        for i,a_,b_ in T: out.append((g,s,ad,d.t[i],d.t[a_],d.t[b_],100*(ov[b_]/ov[a_]-1),b_-a_))
    return out
def aylik(g):
    P={s:yukle(s,'d1',True).set_index('t').c for s in liste(g)}; C=pd.DataFrame(P); C=C.where(C.pct_change(fill_method=None).abs().fillna(0)<.6)
    r=C.pct_change(fill_method=None); a=C.ffill(limit=5).resample('ME').last(); f=a.pct_change(fill_method=None).shift(-1); m1=a.pct_change(fill_method=None); mx=r.resample('ME').max(); out=[]
    for ad,X in(('1 ay momentum en üst %10',m1),('MAX en üst %10',mx)):
        q=X.rank(axis=1,pct=True); ok=X.notna().sum(axis=1)>=20
        y=(f.where(q>=.9).mean(axis=1)-f.mean(axis=1))[ok].dropna()*100
        for dn,z in(('<2022',y[y.index<'2022']),('2022+',y[y.index>='2022'])): out.append((g,ad,dn,len(z),z.mean(),z.mean()/z.std()*len(z)**.5))
    return out
if __name__=='__main__':
    L=[(s,g) for g in M for s in (liste(g) if g!='SP' else liste(g)[::3])]
    with Pool(3) as p: Y=sum(p.map(tek,L,chunksize=4),[]); Q=sum(p.map(aylik,['OYNAK','BIST100','SP']),[])
    X=pd.DataFrame(Y,columns='g s ad t ta tb pct sure'.split())
    # grup endeksi (açılıştan açılışa)
    E={}
    for g in M:
        O=pd.DataFrame({s:yukle(s,'d1',True).set_index('t').o for s,gg in L if gg==g}); r=O.pct_change(fill_method=None); r=r.where(r.abs()<.6); E[g]=np.log1p(r.mean(axis=1).fillna(0)).cumsum()
    X['e']=[100*(np.exp(E[g].get(b,np.nan)-E[g].get(a,np.nan))-1) for g,a,b in zip(X.g,X.ta,X.tb)]; X['fark']=X.pct-X.e; X['net']=X.pct-100*X.g.map(M); X=X.dropna()
    X['don']=np.where(X.t<'2022','<2022','2022+'); X['w']=X.t.dt.to_period('W').astype(str); rng=np.random.default_rng(0); o=[]
    for (ad,g,dn),x in X.groupby(['ad','g','don']):
        G=x.groupby('w').fark.agg(['sum','count']).values; i=rng.integers(0,len(G),(500,len(G))); b=G[i,0].sum(1)/G[i,1].sum(1)
        o.append((ad,g,dn,len(x),x.sure.mean(),x.net.mean(),x.net.median(),100*(x.net>0).mean(),x.fark.mean(),x.fark.mean()/b.std()))
    print(pd.DataFrame(o,columns='kural grup dönem n gün net% medyan isabet fark% t'.split()).round(2).to_string(index=False))
    print(pd.DataFrame(Q,columns='grup kural dönem ay fark% t'.split()).round(2).to_string(index=False))
