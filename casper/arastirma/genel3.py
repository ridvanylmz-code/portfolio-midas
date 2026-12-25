import sys;sys.path[:0]=['/home/user/portfolio-midas/casper']
import v3;from types import SimpleNamespace as NS;import numpy as np,pandas as pd,pickle,dip_test as dt,stop_net as sn
from multiprocessing import Pool
M=dt.COST/2;HS=sn.HASSAS['1h'];GUN=np.timedelta64(1,'D');IDX={}
# varyant: (1 porsiyonun stopu, kalanın stopu); (periyot, hassas mı)
V={'1h':{'kendi normal':(None,'1h'),'şimdiki: hassas 1h + 1h':(('1h',1),'1h'),'GENEL: 1h + kalan 4h':(('1h',0),'4h'),'hepsi 4h':(None,'4h')},
   '4h':{'kendi normal':(None,'4h'),'kendi hassas 4h + 4h':(('4h',1),'4h'),'GENEL: 1h + kalan 4h':(('1h',0),'4h')},
   '1D':{'kendi normal':(None,'1D'),'kendi hassas 1D + 1D':(('1D',1),'1D'),'1 alt: 4h + kalan 1D':(('4h',0),'1D'),'1h + kalan 1D':(('1h',0),'1D'),'GENEL: 1h + kalan 4h':(('1h',0),'4h')},
   '1W':{'kendi normal':(None,'1W'),'kendi hassas 1W + 1W':(('1W',1),'1W'),'1 alt: 1D + kalan 1W':(('1D',0),'1W')}}
def f(D):
    R=[]
    for X in V:
        if X not in D: continue
        sa='1D' if X=='1W' else '1h'
        if sa not in D or(X=='1D' and '4h' not in D)or(X=='1h' and '4h' not in D):continue
        s,k=D[X],D[sa];g=k.gun
        def son(y):  # y barının kapandığı saat barı
            q=D[y]
            if y==sa:return np.arange(q.n)
            b=q.gun.astype('M8[D]')+GUN*(7 if y=='1W' else 1) if y in('1W','1D') else np.r_[q.gun[1:],q.gun[-1]+GUN]
            return np.searchsorted(g,b)-1
        Z={y:son(y) for y in {X,sa}|{v[1] for v in V[X].values()}|{v[0][0] for v in V[X].values() if v[0]}};UA={y:sn.ust_atr(D[y]) for y in Z}
        for d,_,p,_f,e,S,*_ in dt.bul(s.h,s.l,s.c,s.atr,50,2,2.0,0.0,.382):
            if e<0 or e>=s.n-1:continue
            i=Z[X][e]
            if i<60 or i>=k.n-2 or s.gun[e]<np.datetime64('2011-01-01'):continue
            if abs(k.c[i]/s.c[e]-1)>.1:continue
            r=k.c[i]/s.c[e];E=k.c[i];T=(s.l[d]+(s.h[p]-s.l[d])/.382)*r;hit=np.flatnonzero(k.h[i+1:]>=T);t1=i+1+hit[0] if len(hit) and T>E else 10**9;Tp=max(k.o[t1],T) if t1<10**9 else 0
            def cik(y,has):
                q=D[y];ey=np.searchsorted(Z[y],i,'right')-1;ry=k.c[Z[y][ey]]/q.c[ey]
                if ey<0 or ey>=q.n-1 or abs(ry-1)>.1:return None
                j=sn.cik(q.o,q.h,q.l,q.c,q.hs,q.atr,UA[y],ey,S*r/ry*(1-1e-9),T/ry,(not has) and y in('1D','1W') and y==X,np.empty(q.n-ey),*(HS if has else ()))[1]
                jj=min(Z[y][j],k.n-1);assert j==q.n-1 or X=='1W' or X=='1D' or abs(q.c[j]*ry/k.c[jj]-1)<.02,(y,j);return jj,q.c[j]*ry
            row=[]
            for a,b in V[X].values():
                B=cik(b,0);A=cik(*a) if a else B
                if B is None or A is None:row=None;break
                if A[0]>B[0]:A=B
                w1=t1<=B[0];x=.25*A[1]+(.25*Tp+.5*B[1] if w1 else .75*B[1])
                t,ix=IDX[s.pazar,sa];z=ix[np.searchsorted(t,g[[i,A[0],B[0],t1 if w1 else B[0]]],'right')-1];pz=(.25*z[1]+.5*z[2]+.25*z[3])/z[0]-1;row+=[(x*(1-M)-E*(1+M))/(E-S*r),(B[0]-i),(x*(1-M)-E*(1+M))/E,pz]
            if row:R.append([X,s.gun[e]]+row+[np.nan]*(18-len(row)))
    return R
if __name__=='__main__':
    L=pickle.load(open('/tmp/claude-0/s/763525766974/scratchpad/seriler.pkl','rb'));Q={}
    if len(sys.argv)<2:  # yaz saati düzeltmesi: sabit EST -> New York, 4h yeniden
        L2=[s for s in L if not(s.pazar=='ABD' and s.tf in('1h','4h'))]
        for s in L:
            if s.pazar=='ABD' and s.tf=='1h':
                t=(pd.Series(s.gun).astype('datetime64[ns]')+pd.Timedelta(hours=5)).dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None);b=pd.DataFrame(dict(t=t,o=s.o,h=s.h,l=s.l,c=s.c,v=s.v))
                for tf in('1h','4h'):
                    x=v3.topla(b,tf);u=v3.anahtar(x.t,v3.UST[tf]).to_numpy();q=NS(sym=s.sym,pazar='ABD',tf=tf,n=len(x),gun=x.t.to_numpy('datetime64[m]'),**{k:x[k].to_numpy(float) for k in 'ohlcv'},hs=np.r_[u[1:]!=u[:-1],False]);q.atr=dt.wilder(q.h,q.l,q.c,14)
                    L2.append(q)
        L=L2
    for s in L:Q.setdefault((s.pazar,s.sym),{})[s.tf]=s
    for pz in {s.pazar for s in L}:
        for tf in('1h','1D'):
            a=pd.concat([pd.Series(np.log(s.c[1:]/s.c[:-1]),s.gun[1:]) for s in L if s.pazar==pz and s.tf==tf]).clip(-.25,.25);m=np.expm1(a).groupby(level=0).agg(['mean','size']);m=m[m['size']>=20]['mean'];IDX[pz,tf]=(m.index.to_numpy(),np.cumprod(1+m.to_numpy()))
    with Pool(4) as P:F=pd.DataFrame([x for y in P.imap_unordered(f,list(Q.values()),8) for x in y])
    F[1]=pd.to_datetime(F[1])
    for X in V:
        x=F[F[0]==X];o=x[1].median();kk=x[1].dt.to_period('Q' if X=='1W' else 'M').astype(str);z=x[2].clip(upper=20);print('==',X,len(x),str(x[1].min())[:10])
        n3=int(1e9)
        for n,ad in enumerate(V[X]):
            y=x[2+4*n].clip(upper=20);p=x[4+4*n];q=p-x[5+4*n];g=dt.fark(p,x[5+4*n],kk)
            print(f'  {ad:26} R {y.mean():.3f} | kırpma5 {y.clip(upper=5).mean():.3f} | % {100*p.mean():.2f} piyasa % {100*x[5+4*n].mean():.2f} fark % {100*q.mean():.2f} t {g[1]:.1f} | 1R alt {(y<-1.5).mean():.3f} en kötü %1 {y.quantile(.01):.1f}')
