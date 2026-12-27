"""Seviye üretici: her r günü kapanışında bilinen çizgiler. Döner: [(tür, aile, fiyat)]"""
import sys; sys.path.insert(0,'/home/user/ar')
from ortak import *
FR=[.236,.382,.5,.618,.786]; FU=[1.,1.272,1.618,2.,2.618]
def ema(x,n): return pd.Series(x).ewm(span=n,adjust=False).mean().values
def zigzag(g,k):
    """Teyitli pivotlar (teyit günü, pivot günü, fiyat, +1 tepe/-1 dip) ve her r için yürüyen uç fiyatı."""
    H,L,A=g.h.values,g.l.values,g.atr.values; P=[]; yon=0; eh=el=0; uc=np.full(len(g),np.nan); ui=np.zeros(len(g),int)
    for i in range(1,len(g)):
        if yon>=0 and H[i]>H[eh]: eh=i
        if yon<=0 and L[i]<L[el]: el=i
        if yon>=0 and eh<i and H[eh]-L[i]>=k*A[i]: P.append((i,eh,H[eh],1)); yon=-1; el=eh+1+int(np.argmin(L[eh+1:i+1]))
        elif yon<=0 and el<i and H[i]-L[el]>=k*A[i]: P.append((i,el,L[el],-1)); yon=1; eh=el+1+int(np.argmax(H[el+1:i+1]))
        ui[i]=eh if yon>0 else el; uc[i]=H[eh] if yon>0 else L[el]
    return P,uc,ui
class Sev:
    def __init__(s,h1,g):
        s.g=g; s.h1=h1; n=len(g); c=g.c.values; H,L=g.h,g.l
        s.E={k:ema(c,k) for k in (21,34,50,89,144,200,233)}
        mid=lambda k:((H.rolling(k).max()+L.rolling(k).min())/2).values
        s.ten,s.kij,s.b52=mid(9),mid(26),mid(52); s.sa=(s.ten+s.kij)/2
        s.Z={k:zigzag(g,k) for k in (3,6)}
        w=g.t.dt.to_period('W'); s.wk=w.values; W=g.groupby(w).agg(h=('h','max'),l=('l','min'),c=('c','last')); s.W=W
        s.wi=np.searchsorted(W.index.values.astype('int64') if 0 else np.arange(len(W)),pd.factorize(w)[0])
        s.son=np.append(s.wi[1:]!=s.wi[:-1],False)
        # hafta r'de bitti mi: cuma ya da sonraki işlem günü yeni haftada (takvim bilgisi, fiyat değil)
        s.WE={k:ema(W.c.values,k) for k in (21,50)}
        tp=(g.h+g.l+g.c)/3; s.cpv=np.cumsum((tp*g.v).values); s.cv=np.cumsum(g.v.values)
        f=5; s.F=[]
        for i in range(f,n-f):
            if g.h.values[i]==g.h.values[i-f:i+f+1].max(): s.F.append((i+f,i,g.h.values[i]))
            if g.l.values[i]==g.l.values[i-f:i+f+1].min(): s.F.append((i+f,i,g.l.values[i]))
        s.btp=((h1.h+h1.l+h1.c)/3).values; s.bv=h1.v.values
    def al(s,r):
        g=s.g; O=[]; A=g.atr.values[r]; p=g.c.values[r]; H,L,C,Op=g.h.values,g.l.values,g.c.values,g.o.values
        ek=lambda t,a,x:O.append((t,a,float(x))) if np.isfinite(x) and x>0 else None
        for k,(P,uc,ui) in s.Z.items():
            Q=[q for q in P if q[0]<=r]
            bac=[]
            if Q: bac.append((Q[-1][2],uc[r]))
            if len(Q)>1: bac.append((Q[-2][2],Q[-1][2]))
            for a,b in bac:
                if abs(b-a)>=k*A*.8:
                    for f in FR: ek(f'fibD_{f}_z{k}','fib',b-f*(b-a))
            if len(Q)>2:
                a,b,d=Q[-3][2],Q[-2][2],Q[-1][2]
                for f in FU: ek(f'fibU_{f}_z{k}','fibU',d+f*(b-a))
            for q in Q[-6:]: ek(f'eskiTD_z{k}','eskiTD',q[2])
            if k==6:
                for q in Q[-2:]:
                    i=q[1]; v=s.cv[r]-(s.cv[i-1] if i else 0)
                    if v>0: ek('AVWAP_z6','vwap',(s.cpv[r]-(s.cpv[i-1] if i else 0))/v)
        for q in [q for q in s.F if q[0]<=r and q[1]>r-120][-8:]: ek('eskiTD_fraktal5','eskiTD',q[2])
        for k,e in s.E.items():
            if r>=min(k,200): ek(f'EMA{k}','ema',e[r])
        w=s.wi[r]; bit=w if s.son[r] else w-1      # tamamlanmış son hafta
        for k,e in s.WE.items():
            if bit>=k: ek(f'hEMA{k}','hema',e[bit])
        if r>=78:
            ek('Tenkan','ichi',s.ten[r]); ek('Kijun','ichi',s.kij[r]); j=r+1-25  # TradingView: 26 yer değiştirme = 25 bar
            ek('bulut_ust','ichi',max(s.sa[j],s.b52[j])); ek('bulut_alt','ichi',min(s.sa[j],s.b52[j]))
        for k in (20,55,252):
            if r>=k: ek(f'TD{k}g','td',H[r-k+1:r+1].max()); ek(f'TD{k}g','td',L[r-k+1:r+1].min())
        if bit>=1:
            h,l,c=s.W.iloc[bit]; P=(h+l+c)/3; R=h-l
            ek('ohafta_TD','ohafta',h); ek('ohafta_TD','ohafta',l); ek('ohafta_kapanis','ohafta',c)
            ek('pivot_P','pivot',P)
            for x in (2*P-l,2*P-h): ek('pivot_1','pivot',x)
            for x in (P+R,P-R): ek('pivot_2','pivot',x)
            for x in (c+R*1.1/4,c-R*1.1/4): ek('cama_3','cama',x)
            for x in (c+R*1.1/2,c-R*1.1/2): ek('cama_4','cama',x)
        a,b=int(g.i0.values[r-59]),int(g.i1.values[r])+1; x,v=s.btp[a:b],s.bv[a:b]; bw=.25*A; lo=x.min(); m=int((x.max()-lo)/bw)+1
        if 8<m<2000 and v.sum()>0:
            q=np.bincount(((x-lo)/bw).astype(int),v,m); q=np.convolve(q,[.25,.5,.25],'same'); i=int(q.argmax()); ek('hacim_POC','hacim',lo+(i+.5)*bw)
            for j in range(1,m-1):
                if j!=i and q[j]>q[j-1] and q[j]>=q[j+1] and q[j]>1.3*q.mean(): ek('hacim_dugum','hacim',lo+(j+.5)*bw)
        for i in range(r-59,r+1):
            if Op[i]>0 and L[i]>H[i-1]+.3*g.atr.values[i-1] and L[i:r+1].min()>H[i-1]: ek('bosluk','bosluk',H[i-1]); ek('bosluk','bosluk',L[i])
            if H[i]<L[i-1]-.3*g.atr.values[i-1] and H[i:r+1].max()<L[i-1]: ek('bosluk','bosluk',L[i-1]); ek('bosluk','bosluk',H[i])
        u=2*A; e=10**np.floor(np.log10(u)); st=next(k*e for k in (1,2,2.5,5,10) if k*e>=u); f=np.floor(p/st)
        ek('yuvarlak','yuvarlak',f*st); ek('yuvarlak','yuvarlak',(f+1)*st)
        return O
