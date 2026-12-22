"""v2.8 seviye taraması (araştırma): hangi seviye türü, aynı hissede komşu günlerin benzer uzaklıktaki bölgelerinden iyi?

python3 teknik/kod/v28_tarama.py        (önce `haftalik.py veri`; ~90 sn, 4 çekirdek; sayı = karıştırma tekrarı)
Seçim < 2025-07-01 ≤ sınama. Puanlama ve şans: karne_adil.py. HİLE satırları geleceği bilir, yalnız testin gücünü sınar:
seviyelerin %10'u gerçek dönüş noktası olsa test görür. "(sıfır deneyi)" tamamen rastgele seviyedir, farkı 0 çıkmalı.
Komşu gün şansı, geçmişten kurulan seviyelerde yanlıdır (kesişim −, 52 hafta +); bu yüzden her türün farkından karıştırılmış
verideki farkı çıkarılır. Sonuç (22.12.2026): notes/V28-KARNE.md
"""
import os, sys, glob, multiprocessing as mp
import numpy as np, pandas as pd
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'kod'))
import puan as PU
from karne_adil import vskor as _vskor
ABD=['RKLB','CRWV','SGML','WYFI','UAMY']; BIST=['BIENY','SASA','SMRTG','MIATK','THYAO']
KES=pd.Timestamp('2025-07-01'); GR=np.arange(-4,4.0001,.05); W=.3
def vskor(o,h,l,c,at,r,lo,hi): return _vskor(h,l,c,at,r,lo,hi)
def zz(h,l,p):
    out=[];dirn=0;hi=lo=0
    for i in range(1,len(h)):
        if h[i]>h[hi]:hi=i
        if l[i]<l[lo]:lo=i
        if dirn>=0 and h[hi]*(1-p)>l[i] and i>hi:
            out.append((1,hi,h[hi]));dirn=-1;lo=i;hi=i
        elif dirn<=0 and l[lo]*(1+p)<h[i] and i>lo:
            out.append((-1,lo,l[lo]));dirn=1;hi=i;lo=i
    q=[]
    for x in out:
        if q and q[-1][0]==x[0]:
            if (x[2]-q[-1][2])*x[0]>0:q[-1]=x
        else:q.append(x)
    return q
def seviyeler(d,r,E):
    h,l,c,v=[d[k].values[:r+1] for k in 'hlcv'];p=c[r];L={}
    s=slice(max(0,r-259),r+1);b=s.start
    zb=zz(h[s],l[s],.12);z5=zz(h[-45:],l[-45:],.05)
    L['Yapı: zigzag %12']=[x[2] for x in zb[-10:]];L['Yapı: zigzag %5 (45g)']=[x[2] for x in z5]
    fb=[];ex=[]
    for q in(zb[-4:],z5[-4:]):
        for a_,b_ in zip(q[:-1],q[1:]):fb+=[b_[2]+t*(a_[2]-b_[2]) for t in(.236,.382,.5,.618,.786)]
        for a_,b_,c_ in zip(q[:-2],q[1:-1],q[2:]):ex+=[c_[2]+t*(b_[2]-a_[2]) for t in(.618,1,1.272,1.618)]
    L['Fib düzeltme']=fb;L['Fib uzatma']=ex;L['Fib %50-61,8']=[x for i,x in enumerate(fb) if i%5 in(2,3)]
    L['EMA21/34']=[E[21][r],E[34][r]];L['EMA89/144/233']=[E[n][r] for n in(89,144,233)];L['SMA50/200']=[E['s50'][r],E['s200'][r]]
    fh=[h[i] for i in range(max(3,r-60),r-2) if h[i]==h[i-3:i+4].max()];fl=[l[i] for i in range(max(3,r-60),r-2) if l[i]==l[i-3:i+4].min()]
    L['Fraktal tepe/dip 60g']=fh+fl
    F=np.sort(fh+fl);A=E['atr'][r];L['Çoklu temas (≥3 fraktal)']=[F[abs(F-x)<.3*A].mean() for x in F if (abs(F-x)<.3*A).sum()>=3][::2]
    L['Dünkü tepe/dip']=[h[r],l[r]]
    L['Son 5g tepe/dip']=[h[-5:].max(),l[-5:].min()];L['Son 20g tepe/dip']=[h[-20:].max(),l[-20:].min()];L['Son 55g tepe/dip']=[h[-55:].max(),l[-55:].min()];L['52 hafta tepe/dip']=[h[-250:].max(),l[-250:].min()]
    g=[]
    for i in range(max(1,r-60),r+1):
        if l[i]>h[i-1] and l[i:].min()>h[i-1]:g+=[h[i-1],l[i]]
        if h[i]<l[i-1] and h[i:].max()<l[i-1]:g+=[h[i],l[i-1]]
    L['Boşluk kenarı']=g
    st=10**np.floor(np.log10(p))/2;L['Yuvarlak sayı']=[k*st for k in range(1,41)]
    m,sd=c[-20:].mean(),c[-20:].std();L['Bollinger 2σ']=[m-2*sd,m+2*sd]
    P=(h[r]+l[r]+c[r])/3;L['Günlük pivot R/S']=[2*P-l[r],2*P-h[r],P+h[r]-l[r],P-h[r]+l[r]]
    P=(h[-5:].max()+l[-5:].min()+c[r])/3;L['5g pivot R/S']=[2*P-l[-5:].min(),2*P-h[-5:].max()]
    if v[-120:].min()>0:
        x=slice(max(0,r-119),r+1);tp=(h+l+c)/3;e=np.linspace(l[x].min(),h[x].max(),41);vv=np.histogram(tp[x],e,weights=v[x])[0];mid=(e[:-1]+e[1:])/2
        pk=[i for i in range(40) if vv[i]==vv[max(0,i-2):i+3].max()];L['Hacim düğümü']=[mid[i] for i in sorted(pk,key=lambda i:-vv[i])[:4]]
        L['ÇVWAP (zigzag)']=[(tp[b+i:]*v[b+i:]).sum()/v[b+i:].sum() for _,i,_ in zb[-4:]]
    al=[(x,f) for f,k in enumerate((('Fib düzeltme',),('Fib uzatma',),('EMA21/34','EMA89/144/233'),('Yapı: zigzag %12','Yapı: zigzag %5 (45g)','Boşluk kenarı'),('Hacim düğümü','ÇVWAP (zigzag)'))) for kk in k for x in L.get(kk,[])]
    al=sorted(a for a in al if abs(a[0]-p)<4.5*A);k3=[];k4=[];i=0
    while i<len(al):
        g=[a for a in al[i:] if a[0]-al[i][0]<=.4*A];n=len({f for _,f in g})
        if n>=3:(k4 if n>=4 else k3).append((g[0][0]+g[-1][0])/2);i+=len(g)
        else:i+=1
    L['Kesişim 3 aile']=k3;L['Kesişim ≥4 aile']=k4
    rng=np.random.default_rng(r);x=[d.h.values[r+1:r+8].max(),d.l.values[r+1:r+8].min()];L['HİLE %100']=x
    for f in(.25,.1):L[f'HİLE %{100*f:.0f}']=[q if rng.random()<f else p+rng.normal(0,1.5)*A for q in x]
    return L
def karistir(d,tohum):
    """Günlerin sırasını karıştırır (bar şekli ve günlük getiri korunur): hiçbir geçmiş seviye çalışamaz → türün kendi sıfır noktası."""
    i=np.random.default_rng(tohum).permutation(np.arange(1,len(d)));pc=d.c.shift().values;x={k:(d[k].values/pc)[i] for k in 'ohlc'}
    c=d.c.values[0]*np.append(1,np.cumprod(x['c']));y=d.copy()
    for k in 'ohl':y[k]=np.append(d[k].values[0],x[k]*c[:-1])
    y['c']=c;y['v']=np.append(d.v.values[0],d.v.values[i]);y['atr']=PU.atr14(y);return y
def is_(f,tohum=None):
    s=os.path.basename(f)[:-4];d=PU.yukle(R+'/is/data',s);
    try:
        import pickle;x=pd.read_pickle(f'{R}/is/data/{s}_1D.pkl') if os.path.exists(f'{R}/is/data/{s}_1D.pkl') else None
        h1=pd.read_pickle(f'{R}/is/data/{s}_1h.pkl') if x is None else None
        vv=(x.assign(g=pd.to_datetime(x.dt.dt.date)).groupby('g').v.sum() if x is not None else h1.assign(g=pd.to_datetime(h1.dt.dt.date)).groupby('g').v.sum());d['v']=d.d.map(vv).fillna(0)
    except Exception:d['v']=0.
    if tohum is not None:d=karistir(d,tohum+len(d))
    o,h,l,c,at=[d[k].values for k in('o','h','l','c','atr')];E={n:d.c.ewm(span=n,adjust=False).mean().values for n in(21,34,89,144,233)};E['s50']=d.c.rolling(50).mean().values;E['s200']=d.c.rolling(200).mean().values;E['atr']=at
    rows=[];rng=np.random.default_rng(len(d))
    for r in range(260 if len(d)>600 else 120,len(d)-11,3):
        p,a=c[r],at[r];gv,gr=vskor(o,h,l,c,at,r,p+(GR-W/2)*a,p+(GR+W/2)*a)
        L=seviyeler(d,r,E);L['(sıfır deneyi: rastgele)']=p+rng.normal(0,1.5,6)*a
        for k,x in L.items():
            x=np.array([y for y in x if np.isfinite(y)]);
            if not len(x):continue
            x=np.unique(np.round((x-p)/a,2));x=x[abs(x)<3.9]
            if not len(x):continue
            v,q=vskor(o,h,l,c,at,r,p+(x-W/2)*a,p+(x+W/2)*a)
            for xx,vv_,qq in zip(x,v,q):
                if qq and np.isfinite(vv_):rows.append((s,d.d.iloc[r],k,xx,qq,vv_,r))
    return s,rows,{r:vskor(o,h,l,c,at,r,c[r]+(GR-W/2)*at[r],c[r]+(GR+W/2)*at[r]) for r in {x[-1] for x in rows}}
def tek(a):
    f,tohum=a;s,rows,G=is_(f,tohum);X=pd.DataFrame(rows,columns='h t k d q v r'.split());rs=np.array(sorted(G));M=np.array([G[r][0] for r in rs])
    neg=GR<-W/2-1e-9;pos=GR>W/2+1e-9;sans=np.full(len(X),np.nan);C={}
    for i,(r,d,q) in enumerate(zip(X.r,X.d,X.q)):
        k=(r,round(d,1),q)
        if k not in C:
            g=(abs(GR-d)<=.126)&(pos if q>0 else neg);w=(abs(rs-r)<=45)&(rs!=r);m=M[np.ix_(w,g)];C[k]=np.nanmean(m) if np.isfinite(m).sum()>=8 else np.nan
        sans[i]=C[k]
    X['sans']=sans;X['fark']=X.v-X.sans;return X.dropna(subset=['fark'])
def bb(x,B=1000):
    g=x.assign(w=x.t.dt.to_period('M').astype(str)).groupby('w').fark.agg(['sum','count']).values;rng=np.random.default_rng(3);i=rng.integers(0,len(g),(B,len(g)));b=g[i,0].sum(1)/g[i,1].sum(1);return b
if __name__=='__main__':
    N=int(sys.argv[1]) if len(sys.argv)>1 else 4          # karıştırma sayısı (her biri ~18 sn)
    F=sorted(glob.glob(R+'/is/data/*.csv'));IS=[(f,t) for t in [None,*range(N)] for f in F]
    with mp.Pool(4) as p:Y=p.map(tek,IS,chunksize=1)
    pd.set_option('display.width',220);on=set(ABD+BIST)
    for ad,sec in(('TÜM SERİLER',lambda x:True),('10 HİSSE',lambda x:x in on)):
        G=lambda t:pd.concat([y for (f,q),y in zip(IS,Y) if q==t and sec(os.path.basename(f)[:-4])])
        X=G(None);T0=pd.DataFrame({t:G(t).groupby('k').fark.mean()*100 for t in range(N)});o=[]
        for k,x in X.groupby('k'):
            r=dict(tur=k,n=len(x),isabet=100*x.v.mean(),ham=100*x.fark.mean(),sifir=T0.loc[k].mean())
            r['net']=r['ham']-r['sifir'];r['hata']=np.hypot(100*bb(x,400).std(),T0.loc[k].std()/N**.5);r['z']=r['net']/r['hata']
            for a_,y in(('net_secim',x[x.t<KES]),('net_sinama',x[x.t>=KES])):r[a_]=100*y.fark.mean()-r['sifir'] if len(y)>=60 else np.nan
            o.append(r)
        print(ad,'(puan; net = ham − karıştırılmış veri)');print(pd.DataFrame(o).sort_values('z',ascending=False).round(1).to_string(index=False))
