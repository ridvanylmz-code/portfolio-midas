from veri import *; import sys
iwm=ind(oku(K+'d1/ABD_IWM.csv')).set_index('t'); xu=oku(K+'d1/BIST_XU100.csv').set_index('t')
R=[];S=[]
for g,s,p in evren():
    d=ind(oku(p))
    if len(d)<230: continue
    a=[d[k].values for k in 'ohlc']; c=a[3]; vol=(d.atr/d.c).values
    tr=((d.c>d.s200)&(d.e50>d.s200)).values; v=vol>=.045; ib=(d.ibs<.2).values
    lim=(d.c-d.atr).values
    m=(iwm if s[0]=='A' else xu)['o'].reindex(d.t).ffill().values
    for ad,sig,li,dol,mk in [('kural',tr&v&ib,lim,False,False),('dolumgunu_cikis',tr&v&ib,lim,True,False),('siki_dolum',tr&v&ib,lim,False,False),
        ('ibs_yok',tr&v&~ib,lim,False,False),('trend_yok',~tr&v&ib,lim,False,False),('piyasa_alis',tr&v&ib,lim,False,True),('dusuk_oyn',tr&~v&ib,lim,False,False)]:
        lo=a[1+1]*(1.003 if ad=='siki_dolum' else 1)
        for i,f,x,ge,ci in sim(a[0],a[1],lo,c,li,sig,dol,10,mk):
            R.append((ad,g,s,d.t[i],d.t[f],x-f,100*(ci/ge-1),100*(m[x]/m[f]-1),vol[i],c[i],d.dv[i],a[0][f]<=li[i],d.t[x]))
R=pd.DataFrame(R,columns='ad g s ts tf gun br mk vol c dv bosluk tx'.split()); R['net']=R.br-.3; R.to_pickle('islem.pkl')
def oz(X):
    G=X.groupby('tf').net.mean(); H=G.groupby(G.index.to_period('W')).mean()
    return pd.Series(dict(n=len(X),islem=X.net.mean(),med=X.net.median(),isabet=100*(X.net>0).mean(),gun=X.gun.mean(),gunort=G.mean(),t_hafta=H.mean()/H.std()*len(H)**.5 if len(H)>2 else 0,piyasa=X.mk.mean(),kotu5=X.net.quantile(.05),enk=X.net.min()))
pd.set_option('display.width',220); pd.set_option('display.max_columns',30)
print(R.groupby(['ad','g']).apply(oz).round(2).to_string())
Q=R[R.ad=='kural']; A=Q[Q.g!='BIST'][Q.s.str[0]=='A']
print(A.groupby(A.tf.dt.year).apply(oz).round(2))
print(A[A.g.isin(['yeni','son'])].groupby(A.tf.dt.year).apply(oz).round(2))
print('fiyat',A.groupby(pd.cut(A.c,[0,2,5,10,20,50,1e6])).apply(oz).round(2)); print('hacim',A.groupby(pd.cut(A.dv,[0,1e6,5e6,2e7,1e8,1e13])).apply(oz).round(2)); print(A.groupby('bosluk').apply(oz).round(2))
print(Q[Q.g=='ON'].groupby('s').apply(oz).round(2)); print(Q.nlargest(8,'net')[['s','tf','net','c']]); print(Q.nsmallest(8,'net')[['s','tf','net','c']])
