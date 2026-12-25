"""python3 casper/arastirma/denet.py <veri klasörü> [hisse sayısı=25]  (25 hisse birkaç bin giriş eder)
Gösterge kodunun bar bar kopyası (casper.pine kurulum + plan); her girişte kurallar ham barlardan bağımsız denetlenir."""
import sys,os,glob,pickle; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from multiprocessing import Pool
import numpy as np, pandas as pd, numba as nb
import tarama as ta, dip_test as dt
B=1e18
@nb.njit(cache=True)
def iz(h,l,c,a,hl,pk,p,dus,kat):
    if c<hl: return True,hl,pk,p
    if h<=pk: p=min(p,l)
    d=pk-p
    if p>hl and p<1e17 and d>=dus*(pk-hl) and d>=kat*a and c>=p+.5*d: return False,p,h,B
    if h>pk: return False,hl,h,B
    return False,hl,pk,p
@nb.njit(cache=True)
def kos(h,l,c,atr,N):          # üst periyot stopu kapalı periyotlar (1s, 4s) için tam plan; kurulum girişleri hepsi için
    n=len(c); D=np.nan;Da=H=pl=0.;Db=-1;fz=bit=False;MH=-1.;ML=B;ken=False
    ac=False;hed=hs=False;gE=gC=gT=HL=Pk=tl=HL2=Pk2=tl2=0.;gb=-1;E=[(0,0,0.,0.,0.,0.,0)];E.clear();S=[(0.,0.,0.,0,0)];S.clear()
    for i in range(n):
        if ac and i>gb:
            if not hed and gT>gC and h[i]>=gT: hed=True
            x,HL,Pk,tl=iz(h[i],l[i],c[i],atr[i],HL,Pk,tl,.382,2.)
            if x: ac=False
            if ac and not hs:
                x,HL2,Pk2,tl2=iz(h[i],l[i],c[i],atr[i],HL2,Pk2,tl2,1/3,1.25)
                if x: hs=True
        if i>=max(N,50)-1:
            yeni=l[i]<=l[i-N+1:i].min() and h[i-N+1:i].max()-l[i]>=2*atr[i]
            if D==D and l[i]<=D: D=np.nan
            if yeni: D=l[i];Da=atr[i];Db=i;H=-1.;pl=np.nan;fz=bit=ken=False;MH=-1.;ML=B
            elif D==D:
                if h[i]>MH: MH=h[i];ML=B
                else: ML=min(ML,l[i])
            if not yeni and D==D and bit and c[i]<pl: H=MH;pl=ML;fz=ML<1e17 and ML<=H-.382*(H-D);bit=False;ken=False
            elif not yeni and D==D and not bit:
                if not fz:
                    if h[i]>H: H=h[i];pl=B
                    else:
                        pl=min(pl,l[i])
                        if H-D>=2*Da and pl<=H-.382*(H-D): fz=True
                else:
                    pl=min(pl,l[i])
                    if c[i]>H:
                        bit=True; E.append((Db,i,D,H,pl,D+(H-D)/.382,0 if ac else 1))
                        if not ac: ac=True;hed=hs=False;gE=H;gC=c[i];gT=D+(H-D)/.382;gb=i;ken=True;HL=HL2=pl;Pk=Pk2=h[i];tl=tl2=B
        S.append((gE if ac else np.nan,HL if ac else np.nan,gT if ac else np.nan,1 if (D==D and fz and not bit) else 0,1 if ac else 0))
    return E,S,(D,H,pl,fz,bit)
def is_(L):
    say={};hata=[]
    for s in L:
        for N in(50,20):
            E,S,son=kos(s.h,s.l,s.c,s.atr,N)
            for Db,i,D,H,pl,T,g in E:
                k=(s.tf,N);v=say.setdefault(k,[0,0,0]);v[0]+=1
                hh=s.h[Db+1:i]; pb=Db+1+np.flatnonzero(hh==H); w=[]
                if not(D==s.l[Db]==s.l[Db-N+1:Db+1].min()): w.append('dip N barın dibi değil')
                if not s.l[Db+1:i+1].min()>D: w.append('dip girişten önce kırılmış')
                if not len(pb): w.append('giriş gerçek bir tepe değil')
                else:
                    if not s.c[i]>H: w.append('tepe üstünde kapanış yok')
                    if not any(np.isclose(pl,s.l[q+1:i+1].min(),rtol=1e-12) for q in pb): w.append('stop geri çekilmenin dibi değil')
                    if not any(H>=s.h[Db+1:q+1].max() for q in pb): w.append('tepe dipten beri en yüksek değil')
                if not pl<=H-.382*(H-D)+1e-9: w.append('geri çekilme az')
                if not H-D>=2*s.atr[Db]-1e-9: w.append('yükseliş az')
                if not D<pl<H<T: w.append('sıra bozuk')
                if w: v[1]+=1; hata.append((s.sym,s.tf,N,str(s.gun[i]),w))
                if s.h[Db+1:i].max()>H: v[2]+=1      # fitil daha yukarı gitmiş, giriş ilk tepede kalmış
            if N==50:                                # tarama ile son durum aynı mı
                O=dt.bul(s.h,s.l,s.c,s.atr,50,2,2.,0.,.382)
                if O:
                    d,q,p,fz,e,St,ei,si,dur=O[-1]; a=None
                    if dur==0 and fz>=0: a=('bek',s.h[p],s.l[p+1:].min())
                    elif dur==1:
                        p,e,St,hz=ta.tekrar(s.h,s.l,s.c,s.atr,50,d,p,e,St)[1]
                        if hz: a=('bek' if e<0 else 'gir',s.h[p],s.l[p+1:].min() if e<0 else St)
                    D,H,pl,fz2,bit=son; b=None if D!=D or not fz2 else('gir' if bit else 'bek',H,pl)
                    v=say.setdefault(('tarama=gösterge',s.tf),[0,0,0]); v[0]+=1
                    if (a is None)!=(b is None) or a and (a[0]!=b[0] or not np.allclose(a[1:],b[1:])): v[1]+=1; hata.append(('FARK',s.sym,s.tf,a,b))
    return say,hata
if __name__=='__main__':
    import datetime as D_
    k=sys.argv[1]; adet=int(sys.argv[2]) if len(sys.argv)>2 else 25          # klasör (tarama.py'nin indirdiği), hisse sayısı
    an=pd.Timestamp.now(tz='UTC');z={p:an.tz_convert(t).tz_localize(None) for p,t in ta.TZ.items()}; U=ta.liste(); U=U[::max(1,len(U)//adet)]
    with Pool(4) as P:
        S=[x for y in P.map(ta.seriler,[(p,y,k+'/gunluk',k+'/saatlik',z[p]) for p,y in U],chunksize=8) for x in y]
        R=P.map(is_,[S[i::16] for i in range(16)])
    T={};H=[]
    for a,b in R:
        H+=b
        for q,v in a.items(): T[q]=[x+y for x,y in zip(T.get(q,[0,0,0]),v)]
    for q in sorted(T,key=str): print(q,'denetlenen',T[q][0],'hatalı',T[q][1],'fitil aşmış',T[q][2])
    F=[x for x in H if x[0]=="FARK"]; print("toplam fark",len(F),"| eski giriş, dip sonradan bitmiş:",sum(x[3] is not None and x[3][0]=="gir" and x[4] is None for x in F)); print([x for x in F if not(x[3] is not None and x[3][0]=="gir" and x[4] is None)][:10])
