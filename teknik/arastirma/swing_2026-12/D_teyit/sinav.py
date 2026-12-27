"""Dondurulmuş kuralların tek seferlik sınavı (dondurma.md). Yalnız dondurulan satırları yazar."""
from ortakD import *
import b1_giris as b1, b3_cikis as b3, b4_trend as b4
import warnings; warnings.filterwarnings('ignore')
GG=('ON','OYNAK','BIST100','SP')
if __name__=='__main__':
    D={G:topla(b1.f,G,0,True) for G in GG}; D['HEPSİ']=pd.concat(D.values())
    for ad,t,sv in (('K1 sahte kırılım 4s',3,None),('K2 fib38,2 + 1s teyit',1,1),('(ref) limit, 7 seviye',0,None)):
        for G,X in D.items():
            Y=X[(X.tur==t)&((X.sev==sv) if sv is not None else True)]; a=Y[Y.ger]; b=Y[~Y.ger]; u=blok(a.w,a.atr,w2=b.w,x2=b.atr); v=blok(a.w,a.net,w2=b.w,x2=b.net)
            print(f'{ad:22s}{G:8s} n{len(a):5d} hafta {a.w.nunique()} | net {a.net.mean():+.2f}% KF {pf(a.net):.2f} | sahte {b.net.mean():+.2f}% | fark {v[0]:+.2f}% t{v[1]:+.1f} | {u[0]:+.3f} ATR t{u[1]:+.1f}')
    tut={b3.CA.index('T1.5 S1 5g (taban)'):'taban',b3.CA.index('chandelier 3 S1.5 10g'):'K3'}
    D={G:topla(b3.f,G,0,True) for G in GG}; D['HEPSİ']=pd.concat(D.values())
    for G,X in D.items():
        a,b=[X[X.cik==i].reset_index(drop=True) for i in (list(tut)[1],list(tut)[0])]; u=blok(a.w,a.net-b.net); v=blok(a.w,a.ark-b.ark); w=blok(a.w,a.ark)
        print(f'K3 {G:8s} n{len(a):6d} | K3 {a.net.mean():+.2f}% KF {pf(a.net):.2f} | taban {b.net.mean():+.2f}% KF {pf(b.net):.2f} | ham fark {u[0]:+.2f} t{u[1]:+.1f} | akıntısız fark {v[0]:+.2f} t{v[1]:+.1f} | K3 akıntısız {w[0]:+.2f} t{w[1]:+.1f}')
    H=[]
    for G in GG:
        X=topla(b4.f,G,0,True); X=X[X.ad.isin(['v2.6 EMA20','Donchian 20/10'])].copy(); X['G']=G; X['grup']=np.nan
        if G!='ON':
            P=topla(b4.fo,G,0,True).pivot_table(index='t',columns='s',values='o').ffill(limit=8); V=P.values; R=V[P.index.get_indexer(X.tx.values)]/V[P.index.get_indexer(X.t.values)]-1
            X['grup']=100*np.nanmean(np.where(np.abs(R)<5,R,np.nan),1)-(.1 if G=='SP' else .3)
        H.append(X); b4.tablo(X,G)
    b4.tablo(pd.concat(H),'HEPSİ')
