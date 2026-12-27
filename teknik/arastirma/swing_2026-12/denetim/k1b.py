from k1 import *
if __name__=='__main__':
    H=lambda g:[(f'{K}/d1/{s}.csv',g) for s in liste(g)]; Y=[(f'{K}/yeni/{f}','YENI') for f in sorted(os.listdir(f'{K}/yeni'))]; T=Y+H('OYNAK'); b=dict(atrmin=.045,ciro=2e6)
    with Pool(4) as p:
        for ad,kw in(('ana',{}),('trend YOK',dict(trend=False)),('IBS şartı yok',dict(ibs=9.)),('limit 0,5 ATR',dict(k=.5)),('limit 1,5 ATR',dict(k=1.5)),('geçme 0,05',dict(gec=.05)),('stop 1,5 ATR',dict(stop=1.5)),('stop 3 ATR',dict(stop=3.)),('azami 5 gün',dict(mx=5))):
            X=kos(p,Y,**{**b,**kw}); X=X[X.t>='2016']; v=X.pct-.3
            if ad=='trend YOK': XT=X
            print(f'YENI 2016+ {ad:15s} n{len(X):5d} net {v.mean():+.2f} t(net) {v.mean()/bt(X,v):+.1f} isabet {100*(v>0).mean():.0f} | dolum günü kapanışından alsaydı net {(X.pct-X.d0).mean()-.3:+.2f} | en kötü {v.min():.0f} kötü5% {v.quantile(.05):.1f}')
        Z=kos(p,Y,**b,trend=False,rasgele=.15) if False else None
        X=kos(p,T,**b); X=X[X.t>='2016']
    # aynı gün kıyası: aynı tarihte trend+ATR şartlı ama sinyalsiz hisseler, dolum günü kapanışı -> çıkış açılışı
    C={};OP={};OK={}
    for y,g in T:
        d=oku(y); s=os.path.basename(y)[:-4]; q=d.c.pct_change().abs()
        if (q>.75).any(): d=d.iloc[int(np.where(q>.75)[0][-1])+1:].reset_index(drop=True)
        A=atr(d)/d.c; S=d.c.rolling(200).mean(); E=d.c.ewm(span=50,adjust=False).mean(); d=d.assign(ok=(d.c>S)&(E>S)&(A>=.045)&(A<.25)&(((d.c*d.v).rolling(20).median())>=2e6)).set_index('t')
        C[s]=d.c;OP[s]=d.o;OK[s]=d.ok
    C,OP,OK=pd.DataFrame(C),pd.DataFrame(OP),pd.DataFrame(OK).fillna(False).astype(bool); ix=C.index; r=[]
    for t,te,s in zip(X.t,X.te,X.s):
        i=ix.get_loc(t); m=OK.iloc[i].values.copy(); m[C.columns.get_loc(s)]=False; c0=C.iloc[i].values; rr=100*(OP.loc[te].values/c0-1); rr=rr[m]; r.append(np.nanmean(rr) if np.isfinite(rr).sum()>=5 else np.nan)
    X['grup']=r; x=X.dropna(); f=x.pct-x.grup
    print('AYNI GÜN kıyası (önceki kapanıştan piyasada kalan benzer hisseler): n',len(x),'kural brüt',round(x.pct.mean(),2),'grup',round(x.grup.mean(),2),'fark',round(f.mean(),2),'t',round(f.mean()/bt(x,f),1))
    # portföy: N yuva, eşit; aynı gün fazlası rastgele (20 tekrar)
    for N in (5,10):
        O_=[]
        for k in range(20):
            rng=np.random.default_rng(k); x=X.assign(q=rng.random(len(X))).sort_values(['t','q']); acik=[];P=pd.Series(0.,index=ix[ix>='2016']); n=0
            for t,te,pc in zip(x.t,x.te,x.pct):
                acik=[z for z in acik if z>t]
                if len(acik)<N: acik.append(te); P[te]+=(pc-.3)/100/N; n+=1
            e=(1+P).cumprod(); a=[]
            for bas in('2016','2022'):
                pp=P[bas:]; ee=(1+pp).cumprod(); a+=[100*(ee.iloc[-1]**(252/len(pp))-1),100*(ee/ee.cummax()-1).min()]
            O_.append(a+[n/len(P)*252])
        print('PORTFÖY N',N,'2016+ yıllık, düşüş | 2022+ yıllık, düşüş | işlem/yıl:',np.round(np.mean(O_,0),1),'2022+ aralık',np.round(np.quantile([z[2] for z in O_],[0,1]),1))
    P=C.pct_change(fill_method=None).where(OK.shift(1,fill_value=False)).mean(axis=1)['2022':].fillna(0); e=(1+P).cumprod(); print('aynı şartlı hisseleri hep tutmak 2022+: yıllık',round(100*(e.iloc[-1]**(252/len(P))-1),1),'düşüş',round(100*(e/e.cummax()-1).min(),1))
