"""Sınav: BİR kez (2022+), dondurma.md ayarlarıyla. + saatlik dolum doğrulaması."""
import derin; from derin import *; from ortak import gunluk
K3=S3; EK=[(a,f,c) for a,_,c in (S3[0],S3[2]) for f,c in (('trend','iy_stop3'),('trend','iy_h1'),('t+vk',c),('t+vo',c),('t+vy',c))]; KU=K3+EK; B='2022-01-01'
def bir(a): return calis(a[0],a[1],KU,sinav=True,bas=B,gec=a[2],mal=a[3],yap=a[4])
def saat(a):
    s,g,x=a; h=yukle(s,'h1',True)
    if len(h)<200: return None
    h['g']=h.t.dt.normalize(); G=dict(list(h.groupby('g'))); D=oku(s,True); gt=gost(D); c=D.c.values; A=gt.A.values; o=[]
    for w in x.itertuples():
        q=G.get(w.t); L=c[w.r]-w.kk*A[w.r]
        if q is None: continue
        z=np.where(q.l.values<=L)[0]; m=maliyet(s,g)
        o.append((w.k,len(z)>0,w.net,100*(w.x/(q.c.values[z[0]] if len(z) else np.nan)-1)-2*m,len(q)))
    return pd.DataFrame(o,columns='k dolmus gunluk_net saat_kapanis_net bar'.split()).assign(g=g)
if __name__=='__main__':
    pd.set_option('display.width',250,'display.max_rows',500); HEP={}; SA=[]
    with Pool(3) as p:
        for g in ['SP','BIST100','OYNAK','ON']:
            H=hisse(g)
            def kos(gec=.02,mal=None,y=None): return pd.concat([x for x in p.map(bir,[(s,g,gec,mal,y) for s in H],chunksize=4) if x is not None],ignore_index=True)
            X=kos(); X['fark']=X.net-X.rast; HEP[g]=X; T=tablo(X,KU).drop(columns=['f_eski','f_yeni']).round(2); print('\n###',g,'hisse',X.s.nunique()); print(T.to_string()); Y=X[X.k<3].assign(yil=X.t.dt.year,ob=np.where(X.atrp[X.k<3]>=4.5,'ATR>=4.5','ATR<4.5'))
            print(Y.pivot_table(index='yil',columns='k',values=['net','fark'],aggfunc='mean').round(2).to_string())
            for ad,a in (('gec0',(0.,None,None)),('gec.05',(.05,None,None)),('mal.30',(.02,.30,None)),('yuruyus',(.02,None,-5))): z=kos(*a); t=tablo(z,KU).head(3); print(ad,t[['n','net','fark','t_fark']].round(2).values.tolist())
            C=fiyatlar(H,g,True)
            for k in range(3):
                for N,b in ((5,None),(10,None),(10,.5)): print(KU[k],N,b,{a:round(float(v),2) for a,v in rapor(X[X.k==k],C,g,N,b,5).items()})
            print('al-tut',np.round(olc(altut(C,pd.Timestamp(B))),2))
            y=X[X.k<3].assign(kk=X.k.map({0:1,1:1,2:.5})); SA+=[z for z in p.map(saat,[(s,g,x) for s,x in y.groupby('s')]) if z is not None]
    A=pd.concat([x.assign(g=g) for g,x in HEP.items()]); A=A[A.k<3]; A['ob']=np.where(A.atrp>=4.5,'>=4.5','<4.5'); A['pz']=np.where(A.g.eq('BIST100')|A.s.str.startswith('BIST'),'BIST','ABD')
    print('\nOYNAKLIK'); print(A.groupby(['pz','ob','k']).apply(lambda x:pd.Series(dict(n=len(x),net=x.net.mean(),medyan=x.net.median(),isabet=100*(x.net>0).mean(),fark=x.fark.mean(),t_fark=boot(x,'fark'),t_net=boot(x,'net'),kotu5=x.net.quantile(.05))),include_groups=False).round(2).to_string())
    print('\nON hisse'); print(A[A.g=='ON'].groupby(['k','s']).net.agg(['size','mean','median','min']).round(2).to_string())
    S=pd.concat(SA); S=S[S.bar>=5]; print('\nSAATLIK'); print(S.groupby(['g','k']).agg(n=('dolmus','size'),dolmus=('dolmus','mean'),gunluk_net=('gunluk_net','mean'),saat_kapanis_net=('saat_kapanis_net','mean')).round(2).to_string()); A.to_csv('sinav_islemler.csv',index=False)
