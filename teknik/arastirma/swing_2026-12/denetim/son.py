import a as Q, rejim as RJ; from k1 import *
if __name__=='__main__':
    esk=set(os.listdir(f'{K}/yeni')); F=[f for f in sorted(os.listdir(f'{K}/son')) if f not in esk]; Y=[(f'{K}/son/{f}','SON') for f in F]; print('hisse',len(Y)); b=dict(atrmin=.045,ciro=2e6)
    with Pool(4) as p:
        X=kos(p,Y,**b); Z=kos(p,Y,rasgele=.15,**b); X=X[X.t>='2016'];Z=Z[Z.t>='2016']; print('S1'); tablo(X,Z,.3,'dip limiti')
        x=X; zy=Z.groupby([Z.s,Z.t.dt.year]).pct.mean(); f=x.pct-np.array([zy.get((s,y),Z.pct.mean()) for s,y in zip(x.s,x.t.dt.year)]); print('  TOPLAM n',len(x),'net',round(x.pct.mean()-.3,2),'t(net)',round((x.pct.mean()-.3)/bt(x,x.pct),1),'fark',round(f.mean(),2),'t',round(f.mean()/bt(x,f),1)); X.to_pickle('son_k1.pkl')
        R=p.map(Q.tek,Y,chunksize=4)
        G=pd.DataFrame(sum(p.map(RJ.tek,Y,chunksize=4),[]),columns='g s t y d pct ger gun'.split())
    G=G[G.t>='2016']; G['net']=G.pct-.3; G['yl']=G.t.dt.year; ras=G[G.ger==0].groupby(['y','d','yl']).net.mean().rename('ras'); H=G[G.ger==1].join(ras,on=['y','d','yl']); H['f']=H.net-H.ras
    a,c=H[(H.y==0)&(H.d==0)],H[(H.y==0)&(H.d==1)]; f=a.f.mean()-c.f.mean(); print('S1b yükseliş',len(a),round(a.net.mean(),2),'duraklama',len(c),round(c.net.mean(),2),'fark',round(f,2),'t',round(f/np.hypot(bt(a,a.f),bt(c,c.f)),1))
    Yk=pd.DataFrame(sum([q for _,q in R],[]),columns='g s t net Fib FibUzatma EMA Ichimoku'.split()); Yk=Yk[Yk.t>='2016']
    for k in('FibUzatma','Fib','EMA','Ichimoku'):
        a,c=Yk[Yk[k]],Yk[~Yk[k]]; f=a.net.mean()-c.net.mean(); print('S2' if k=='FibUzatma' else '  (bilgi)',k,'denk',len(a),round(a.net.mean(),2),'değil',len(c),round(c.net.mean(),2),'fark',round(f,2),'t',round(f/np.hypot(bt(a,a.net),bt(c,c.net)),1))
    T=pd.DataFrame(sum([q for q,_ in R],[]),columns='g tur t ger atr'.split()); T=T[T.t>='2016']; T['gercek']=T.ger==1
    for k in('FibUzatma','Fib','EMA','Ichimoku'): z=ozet(T[T.tur==k],B=300); print('S3' if k=='FibUzatma' else '  (bilgi)',k,'n',z['n'],'fark ATR',round(z['fark'],3),'t',round(z['t'],1))
    v=H[(H.y==1)&(H.d==3)]; print('S4 n',len(v),'net',round(v.net.mean(),2),'fark',round(v.f.mean(),2),'t',round(v.f.mean()/bt(v,v.f),1))
