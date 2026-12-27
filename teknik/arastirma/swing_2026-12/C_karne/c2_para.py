"""Plan kuralıyla bölge parası. al: destekte limit al → en yakın direncin altında sat; stop bölge altı − 0,15 ATR.
sat: dirençte sat → en yakın desteğin üstünde geri al; sigorta (stop) bölge üstü + 0,15 ATR. Emir sonraki analize dek (en çok 5 gün), pozisyon en çok 10 işlem günü.
stop: 'fitil' (dokununca) ya da 'kapanis' (günlük kapanış → sonraki açılış; planın kendi kuralı)."""
from ort import *
def islem(k,r,r2,y,L,hedef,stop,mod,azami=10):
    """(dolum bar, pnl) ; pnl fiyat biriminde, dolmadıysa None. Dolduğu barda hedef sayılmaz."""
    h,g=H[k],G[k]; o,hi,lo,c=[h[x].values for x in 'ohlc']; i0,i1=g.i0.values,g.i1.values; N=len(g)-1
    if r2<=r: return None
    a,b=i0[r+1],i1[r2]; m=np.flatnonzero((lo[a:b+1]<=L) if y>0 else (hi[a:b+1]>=L))
    if not len(m): return None
    f=a+m[0]; e=min(o[f],L) if y>0 else max(o[f],L)
    if mod=='fitil' and y*(e-stop)<=0: return None
    d=int(np.searchsorted(i1,f)); son=min(d+azami,N)
    if mod=='fitil' and y*((lo if y>0 else hi)[f]-stop)<=0: return f,y*(stop-e),e
    while d<=son:
        for i in range(max(f+1,i0[d]),i1[d]+1):
            if mod=='fitil':
                if y*(o[i]-stop)<=0: return f,y*(o[i]-e),e
                if y*(o[i]-hedef)>=0: return f,y*(o[i]-e),e
                if y*((lo if y>0 else hi)[i]-stop)<=0: return f,y*(stop-e),e
            elif y*(o[i]-hedef)>=0: return f,y*(o[i]-e),e
            if y*((hi if y>0 else lo)[i]-hedef)>=0: return f,y*(hedef-e),e
        if mod=='kapanis' and y*(c[i1[d]]-stop)<0:
            x=o[i0[d+1]] if d<N else c[i1[d]]; return f,y*(x-e),e
        d+=1
    return f,y*(c[i1[son]]-e),e
KEN={'ilk':0,'orta':.5,'uzak':1}      # ilk = fiyata yakın kenar (destek üstü / direnç altı)
def calis(B,kontrol=8,modlar=('kapanis','fitil')):
    rng=np.random.default_rng(1); out=[]
    for (k,r),z in B.groupby(['hisse','r']):
        A=z.A.iloc[0]; p=z.p.iloc[0]; r2=z.r2.iloc[0]; di=z[z.rol=='direnç'].alt; su=z[z.rol=='destek'].ust
        for q in z[z.rol!='pivot'].itertuples():
            y=1 if q.rol=='destek' else -1; ilk=q.ust if y>0 else q.alt; w=q.w
            hd=(di.min() if len(di) else ilk+2*A) if y>0 else (su.max() if len(su) else ilk-2*A); T=abs(hd-ilk)    # hedef uzaklığı ilk kenardan
            S=[0.]; d0=abs(ilk-p)
            for _ in range(kontrol):
                for _ in range(20):
                    s=rng.uniform(.35,1)*A*rng.choice([-1,1])
                    if d0+s>.05*A: S.append(s); break
            for j,s in enumerate(S):
                I=p-y*(d0+s)
                for ad,u in KEN.items():
                    L=I-y*u*w; st=I-y*(w+.15*A); he=I+y*T
                    for m in modlar:
                        x=islem(k,r,r2,y,L,he,st,m)
                        out.append((j==0,k,r,q.ref,q.guc,y,ad,m,d0/A,T/A,x is not None,x[1]/A if x else 0.,100*x[1]/x[2]-2*MAL[k] if x else 0.,x[0] if x else -1))
    return pd.DataFrame(out,columns='gercek hisse r t guc y kenar mod uzak hedefA dol atr yuzde f'.split())
def tablo(X,by):
    R=[]
    for g,x in X.groupby(by):
        a,b=x[x.gercek],x[~x.gercek]; W=lambda v:v[v.dol]
        if len(W(a))<5: continue
        m=boot(W(a).yuzde,W(a).t); f=O.ozet(W(x)); fy=O.ozet(W(x),'yuzde')
        R.append(dict(zip(by,g if isinstance(g,tuple) else (g,)))|dict(sinyal=len(a),dol=len(W(a)),dol_yz=100*a.dol.mean(),isabet=100*(W(a).yuzde>0).mean(),net_yz=m['ort'],t=m['t'],sahte_yz=W(b).yuzde.mean(),fark_yz=fy['fark'],fark_atr=f['fark'],t_fark=f['t'],alt=f['alt'],ust=f['ust'],sinyal_basi=a.yuzde.mean()))
    return pd.DataFrame(R).round(2).to_string(index=False)
if __name__=='__main__':
    B=bolge(); X=calis(B); X.to_pickle('c2.pkl'); X['pazar']=X.hisse.map(PZ); X['y']=X.y.map({1:'AL',-1:'SAT'})
    print(tablo(X,['y','mod','kenar'])); print(tablo(X,['y','mod','kenar','pazar'])); K1=X[X['mod']=='kapanis']
    print(tablo(K1,['y','kenar','guc']))
    rj=rejim(); B['rej']=[rj.get((z.analiz,z.hisse)) for z in B.itertuples()]; m=B.drop_duplicates(['hisse','r']).set_index(['hisse','r']).rej; K1=K1.assign(rej=[m.get((a,b)) for a,b in zip(K1.hisse,K1.r)])
    print(m.value_counts(dropna=False).to_dict()); print(tablo(K1.fillna({'rej':'?'}),['y','kenar','rej']))
    al=X[(X.y=='AL')&X.gercek&X.dol]; print('tekil dolum barı',al[al['mod']=='kapanis'].groupby('kenar').apply(lambda x:len(x.drop_duplicates(['hisse','f'])))); print('hedef ATR med',X[X.gercek].groupby('y').hedefA.median())
    # elde tutma kıyası: r+1 açılışında al, 10 gün
    R=[]
    for z in B.drop_duplicates(['hisse','r']).itertuples():
        g=G[z.hisse]; e=min(z.r+10,len(g)-1)
        if z.r+1<len(g): R.append((z.pazar,z.ref,100*(g.c[e]/g.o[z.r+1]-1)-.3,100*(g.c.iloc[-1]/g.o[z.r+1]-1)))
    R=pd.DataFrame(R,columns=['p','t','x','y']); print('rastgele gün al 10 gün tut:',R.groupby('p').x.agg(['size','mean','median']).round(2)); 
    print('1 Kas→24 Ara al-tut %',{k:round(100*(G[k].c.iloc[-1]/G[k].o[ri(k,'2026-10-30')+1]-1),1) for k in AD})
