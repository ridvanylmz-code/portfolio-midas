from bitis import *
def tv(yol):
    d=yuk(yol[0]); return os.path.basename(yol[0])[:-4],pd.Series((d.c*d.v).rolling(20).median().shift(1).values/1e6,index=d.t)
if __name__=='__main__':
    X=pd.read_pickle('bitis.pkl'); X=X[X.t>='2016']; X['net']=100*X.pct-.3
    L=[(f'{K}/d1/{s}.csv',) for g in('OYNAK','SP') for s in liste(g)]+[(f'{K}/{k}/{f}',) for k in('yeni','son') for f in os.listdir(f'{K}/{k}')]
    with Pool(4) as p: V=dict(p.map(tv,L,chunksize=8))
    A=X[~X.g.isin(['ON','BIST100'])].copy(); A['ciro']=[V[s].get(t,np.nan) for s,t in zip(A.s,A.t)]; A['kal']=A.groupby(['k','t']).s.transform('size')
    for don,a in((('2016-21'),A[A.t<'2022']),('2022+',A[A.t>='2022'])):
        for k in('S1','S4'):
            q=a[a.k==k]; g=q.groupby('t').net.mean(); print(don,k,'işlem ort',round(q.net.mean(),2),'GÜN ort',round(g.mean(),2),'t',round(g.mean()/g.std()*len(g)**.5,1),'| o gün dolan sayısına göre',{str(i):(len(z),round(z.net.mean(),2)) for i,z in q.groupby(pd.cut(q.kal,[0,3,10,30,999]))},'| ciro mn$',{str(i):(len(z),round(z.net.mean(),2)) for i,z in q.groupby(pd.cut(q.ciro,[0,5,20,100,1e9]))})
    for bas,bit in(('2016','2022'),('2022','2027')):
        for ad,m in(('S1 hepsi',A.k=='S1'),('S1 ciro>=20',(A.k=='S1')&(A.ciro>=20)),('S4 ciro>=20',(A.k=='S4')&(A.ciro>=20)),('S1+S4 ciro>=20',A.ciro>=20)):
            for N in (10,20):
                x=A[m&(A.t<bit)]; q=np.array([port(x,N,k,False,bas) for k in range(20)]); print(bas,f"{ad:16s} N{N} yıllık {q[:,0].mean():5.1f} [{q[:,0].min():.0f},{q[:,0].max():.0f}] düşüş {q[:,1].mean():.0f} Sharpe {q[:,2].mean():.2f} işlem/yıl {q[:,3].mean():.0f}")
