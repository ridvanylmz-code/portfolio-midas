"""Bölüm 4: v2.6 trend (EMA20+2,5 ATR, ADX>20) ve Donchian 20/10, 1s; aynı kod (v25_trend.ozellik/calis). Kıyas: aynı hisse+dönemde aynı süreli TÜM başlangıçların ortalaması (şans) ve aynı saatte grubun öbür hisseleri."""
from ortakD import *
sys.path.insert(0,'/home/user/portfolio-midas/teknik/kod'); import v25_trend as T
def kurallar(d,f):
    c=d.c; A=f['A']; g=(c>f[20]+2.5*A)&(f['adx']>20)&(f['pdi']>f['mdi']); ch=lambda m:c<d.h.rolling(22).max()-m*A
    return {'v2.6 Chand3':(g,ch(3)),'v2.6 Chand3.5':(g,ch(3.5)),'v2.6 EMA20':(g,c<f[20]),'Donchian 20/10':(c>f['hh20'],c<f['ll10'])}
def f(a):
    s,G,q,sv=a; h=yuk(s,q,sv)
    if h is None: return
    d=h[['t','o','h','l','c']]; o=d.o.values; n=len(o); b=int(np.searchsorted(d.t.values,np.datetime64(SINAV))) if sv else 100; m=2*mal(s,G); X=[]; onb={}
    for ad,(g,c) in kurallar(d,T.ozellik(d)).items():
        for e,x in T.calis(d,g,c):
            if e<b or x>=n-1: continue                             # açık kalan işlem sayılmaz (iki tarafta da)
            L=x-e
            if L not in onb: onb[L]=100*(o[b+L:]/o[b:n-L]-1).mean() if n-L>b else np.nan
            X.append((s,ad,d.t.values[e],d.t.values[x],L,100*(o[x]/o[e]-1)-m,onb[L]-m))
    return pd.DataFrame(X,columns=['s','ad','t','tx','sure','net','sans'])
def fo(a): s,G,q,sv=a; h=yuk(s,q,sv); return None if h is None else h[['t','o']].assign(s=s)
def tablo(X,G):
    X=X.assign(w=hafta(X.t.values)); X['w']=X.w//2                 # 2 haftalık blok: işlemler haftayı aşıyor
    for ad in X.ad.unique():
        a=X[X.ad==ad].dropna(subset=['sans']); u=blok(a.w,a.net-a.sans); y=a.dropna(subset=['grup']); v=blok(y.w,y.net-y.grup); hs=(a.net-a.sans).groupby(a.s).mean(); gn=a.groupby('G') if False else None
        print(f'{G:8s}{ad:15s} n{len(a):6d} | {a.net.mean():+.2f} KF {pf(a.net):.2f} isabet {100*(a.net>0).mean():.0f} medyan {a.net.median():+.2f} süre {a.sure.mean():.0f}s | şans {a.sans.mean():+.2f} fark {u[0]:+.2f} t{u[1]:+.1f} | aynı an grup {y.grup.mean():+.2f} fark {v[0]:+.2f} t{v[1]:+.1f} | hisselerin %{100*(hs>0).mean():.0f} artı | en iyi %1 hariç {np.sort(a.net)[:int(len(a)*.99)].mean():+.2f}')
if __name__=='__main__':
    sv='sinav' in sys.argv
    for q in ((0,) if sv else (0,1)):
        print('######','YAPAY' if q else 'GERCEK','SINAV' if sv else 'GELISTIRME','net%/işlem'); H=[]
        for G in ('ON','OYNAK','BIST100','SP'):
            X=topla(f,G,q,sv); O=topla(fo,G,q,sv); X['G']=G; P=O.pivot_table(index='t',columns='s',values='o').ffill(limit=8); X['grup']=np.nan
            i=P.index.get_indexer(X.t.values); j=P.index.get_indexer(X.tx.values); V=P.values
            if G!='ON': R=V[j]/V[i]-1; X['grup']=100*np.nanmean(np.where(np.abs(R)<5,R,np.nan),1)-(.1 if G=='SP' else .3)
            H.append(X); 
            if not q: tablo(X,G)
        tablo(pd.concat(H),'HEPSİ')
