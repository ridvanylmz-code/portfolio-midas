import a as Q, rejim as RJ; from k1 import *
def yuk(yol):
    d=oku(yol); q=d.c.pct_change().abs()
    return d.iloc[int(np.where(q>.75)[0][-1])+1:].reset_index(drop=True) if (q>.75).any() else d
def tek(a):
    yol,g=a; d=yuk(yol); s=os.path.basename(yol)[:-4]
    if len(d)<260: return [],[]
    I=RJ.ind(d); bist='BIST' in s; o,c=d.o.values,d.c.values; A=I['A']; t=d.t.values; n=len(c); tv=(d.c*d.v).rolling(20).median().values; ci=0 if bist else 2e6; T=[]
    for r,f,e,gi,x,ap,d0 in islemler(d,atrmin=.045,ciro=ci): T.append((g,s,'S1',t[f],t[e],x/gi-1,ap))
    sg=(np.arange(n)>=200)&(I['dg']==3)&(I['r2']<10)&(A/c>=.035)&(A/c<.25)&(tv>=ci); son=-1
    for r in np.where(sg)[0]:
        if r<son or r>=n-3: continue
        e,x=RJ.cikis(1,I,o,d.h.values,d.l.values,c,r+1,o[r+1],r); son=e; T.append((g,s,'S4',t[r+1],t[e],x/o[r+1]-1,A[r]/c[r]))
    # bugün
    B=[]; r=n-1; S=d.c.rolling(200).mean().values[r]; E=d.c.ewm(span=50,adjust=False).mean().values[r]; ta=t[r]>=np.datetime64('2026-12-24'); lk=A[r]/c[r]
    if ta and lk<.25 and tv[r]>=(ci or 0):
        if c[r]>S and E>S and I['ib'][r]<.2 and lk>=.045:
            L=c[r]-A[r]; I['e']={k:d.c.ewm(span=k,adjust=False).mean().values for k in(21,34,50,89,144,200)}; I['TK']=I['SA']=I['SB']=I['KJ']; Z=Q.zig(d.h.values,d.l.values,A); X=Q.cizgiler(d,I,Z,r)['FibUzatma']; B.append((g,s,'S1',str(t[r])[:10],round(c[r],2),round(L,2),round(100*lk,1),any(abs(x-L)<=.15*A[r] for x in X),round(tv[r]/1e6)))
        if sg[r]: B.append((g,s,'S4',str(t[r])[:10],round(c[r],2),None,round(100*lk,1),False,round(tv[r]/1e6)))
    if g=='ON': B.append((g,s,'durum',str(t[r])[:10],round(c[r],2),f"SMA200 {S:.2f} EMA50 {E:.2f} IBS {I['ib'][r]:.2f} RSI2 {I['r2'][r]:.0f} {RJ.DON[I['dg'][r]]}",round(100*lk,1),False,0))
    return T,B
def port(X,N,k,boy=False,bas='2022'):
    x=X[X.t>=bas].assign(q=np.random.default_rng(k).random((X.t>=bas).sum())).sort_values(['t','q']); ac=[];P={};m=0
    for t,te,pc,ap,s in zip(x.t,x.te,x.pct,x.atr,x.s):
        ac=[z for z in ac if z[0]>t]
        if len(ac)<N and s not in [z[1] for z in ac]:
            w=min(1/N,.005/ap) if boy else 1/N; ac.append((te,s)); P[te]=P.get(te,0)+w*(pc-.003); m+=1
    p=pd.Series(P).sort_index(); e=(1+p).cumprod(); y=(X.te.max()-pd.Timestamp(bas)).days/365.25; gn=p.reindex(pd.bdate_range(bas,X.te.max())).fillna(0); return 100*(e.iloc[-1]**(1/y)-1),100*(e/e.cummax()-1).min(),gn.mean()/gn.std()*252**.5,m/y
if __name__=='__main__':
    L=[(f'{K}/d1/{s}.csv',g) for g in('OYNAK','ON','BIST100','SP') for s in liste(g)]+[(f'{K}/yeni/{f}','YENI') for f in sorted(os.listdir(f'{K}/yeni'))]+[(f'{K}/son/{f}','SON') for f in sorted(os.listdir(f'{K}/son'))]
    with Pool(4) as p: R=p.map(tek,L,chunksize=6)
    X=pd.DataFrame(sum([a for a,_ in R],[]),columns='g s k t te pct atr'.split()); X.to_pickle('bitis.pkl')
    v=X[X.t>='2022']; print((v.assign(net=100*v.pct-.3).groupby(['k','g']).net.agg(['size','mean','median',lambda z:100*(z>0).mean()])).round(2))
    print('S1 yillik ABD', {int(y):(len(q),round(100*q.pct.mean()-.3,2)) for y,q in X[(X.k=='S1')&X.g.isin(['YENI','SON','OYNAK','SP'])&(X.t>='2018')].groupby(X.t.dt.year)})
    for ad,m in(('ABD rastgele evren S1',X.g.isin(['YENI','SON'])&(X.k=='S1')),('ABD rastgele evren S4',X.g.isin(['YENI','SON'])&(X.k=='S4')),('ABD rastgele evren S1+S4',X.g.isin(['YENI','SON'])),('BIST100 S1+S4',X.g=='BIST100'),('Ridvan 10 S1+S4',X.g=='ON')):
        for boy in(False,True):
            q=np.array([port(X[m],10,k,boy) for k in range(30)]); print(f"{ad:26s} {'risk boyu' if boy else 'eşit %10 '} yıllık {q[:,0].mean():5.1f} [{q[:,0].min():.0f},{q[:,0].max():.0f}] düşüş {q[:,1].mean():.0f} Sharpe {q[:,2].mean():.2f} işlem/yıl {q[:,3].mean():.0f}")
    B=pd.DataFrame(sum([b for _,b in R],[]),columns='g s kural son kapanis limit atr fibuz ciro_mn'.split()); pd.set_option('display.width',200); pd.set_option('display.max_colwidth',90); print(B[B.kural=='durum'].to_string()); q=B[B.kural!='durum']; print(len(q),q.groupby(['kural','g']).size()); print(q[q.fibuz|q.g.isin(['BIST100','OYNAK','SP'])].to_string()); q.to_csv('bugun.csv',index=False)
