import sys; sys.path.insert(0,'/home/user/ar'); from ortak import *; from multiprocessing import Pool
def tek(a):
    s,g=a; h=yukle(s,'h1',True); 
    if len(h)<800: return [],[]
    G=gunluk(h); o,hh,l,c=[h[k].values for k in 'ohlc']; n=len(c); bp=int(round(n/len(G))); rng=np.random.default_rng(len(h)); gi=np.repeat(np.arange(len(G)),(G.i1-G.i0+1)); A=G.atr.values; S=[]
    for i in rng.integers(40*bp,n-6*bp,150):
        d=A[gi[i]-1]; e=o[i]; lo=l[i:i+5*bp].min(); s5=c[i+5*bp]
        for k in (.15,.5,1,1.5,2): S.append((g,k,lo<=e-k*d,s5>e))
    # v2.6 yeniden yazım: EMA20, Wilder ATR14/ADX14 saatlik
    C=h.c; E=C.ewm(span=20,adjust=False).mean().values; at=atr(h).values; up=h.h.diff(); dn=-h.l.diff(); w=lambda x:pd.Series(x).ewm(alpha=1/14,adjust=False).mean().values
    pd_=100*w(np.where((up>dn)&(up>0),up,0))/at; md=100*w(np.where((dn>up)&(dn>0),dn,0))/at; adx=w(np.nan_to_num(100*abs(pd_-md)/(pd_+md+1e-9)))
    T=[];i=150
    while i<n-2:
        if c[i]>E[i]+2.5*at[i] and adx[i]>20 and pd_[i]>md[i]:
            j=i+1
            while j<n-2 and c[j]>=E[j]: j+=1
            L=j-i; T.append((g,h.t[i],100*(o[j+1]/o[i+1]-1),np.mean([100*(o[q+L]/o[q]-1) for q in rng.integers(max(150,i-60*bp),min(n-L-1,i+60*bp),20)]) if min(n-L-1,i+60*bp)>max(150,i-60*bp) else np.nan)); i=j
        i+=1
    return S,T
if __name__=='__main__':
    L=[(s,g) for g in('ON','OYNAK','BIST100','SP') for s in (liste(g) if g!='SP' else liste(g)[::4])]
    with Pool(3) as p: R=p.map(tek,L,chunksize=4)
    S=pd.DataFrame(sum([r[0] for r in R],[]),columns=['g','k','deg','ust5']); print('stop degme %',(S.groupby('k').deg.mean()*100).round(0).to_dict(),'| degenlerin 5.gun giris ustu %',(S[S.deg].groupby('k').ust5.mean()*100).round(0).to_dict())
    T=pd.DataFrame(sum([r[1] for r in R],[]),columns=['g','t','pct','ras']).dropna(); T['f']=T.pct-T.ras; T['d']=np.where(T.t<KES['h1'],'gel','sinav'); T['net']=T.pct-T.g.map({'SP':.1}).fillna(.3)
    for k,x in T.groupby(['g','d']):
        y=x.groupby(x.t.dt.to_period('W')).f.agg(['sum','count']); i=np.random.default_rng(0).integers(0,len(y),(500,len(y))); y=y.values; b=y[i,0].sum(1)/y[i,1].sum(1); print('v2.6',k,len(x),'net',round(x.net.mean(),2),'rastgeleye fark',round(x.f.mean(),2),'t',round(x.f.mean()/b.std(),1))
