"""Bölüm 2: (A) Fib uzatmada satmak, aynı uzaklıktaki sahte hedefte satmaktan iyi mi? (B) Casper girişi, aynı stop/hedef uzaklığıyla sonraki 20 bardaki rastgele girişe karşı."""
from ortakD import *
UZ=['u1000','u1272','u1618','k1000','k1618']
@njit(cache=True)
def bul(h,l,c,atr,N=50,k=2.0,X=2.0,P=.382):
    """casper/dip_test.py bul (tip=2) aynı kurallar; yalnız kapanış girişleri: dip, tepe, giriş barı, stop."""
    out=[(0,0,0,0.0)]; n=len(c); d=-1; p=fz=ec=-1; H=-1.0; pl=0.0
    for j in range(N+14,n):
        yeni=l[j]<=l[j-N+1:j].min() and h[j-N+1:j].max()-l[j]>=X*atr[j]
        if d>=0 and l[j]<=l[d]: d=-1
        if yeni: d=j; p=fz=ec=-1; H=-1.0; pl=0.0; continue
        if d<0 or ec>=0: continue
        D=l[d]
        if fz<0:
            if h[j]>H: H=h[j]; p=j; pl=np.inf
            else:
                pl=min(pl,l[j])
                if H-D>=k*atr[d] and pl<=H-P*(H-D): fz=j
        else:
            pl=min(pl,l[j])
            if c[j]>H: ec=j; out.append((d,p,j,pl))
    return out[1:]
def fa(a):
    s,G,q,sv=a; h=yuk(s,q,sv)
    if h is None: return
    g,d=hazir(h); rng=np.random.default_rng(5); X=[]; O=[d[k] for k in 'ohlc']; gs=g.i1.values
    for r in gunler(g,sv,1 if G=='ON' else 2,16):
        A=g.atr.values[r]; p=g.c.values[r]; i0=g.i0.values[r+1]; i1=gs[r+10]
        for si,sn in enumerate(UZ):
            x=(g[sn].values[r]-p)/A
            if not(.1<=x<=5): continue
            D=[x]
            while len(D)<5:
                y=x+rng.uniform(.35,1)*rng.choice([-1,1])
                if y>=.1: D.append(y)
            for j,y in enumerate(D):
                L=p+y*A; e=[limit_islem(*O,i0,i1,-1,L,L-t*A,L+t2*A,5*len(O[0])//len(g)) for t,t2 in ((1.5,.75),(99.,99.))]
                if e[0][0]<0: continue
                X.append((j==0,si,y,e[0][0],*[(z[2]-z[3])/A for z in e]))
    X=pd.DataFrame(X,columns=['ger','sev','uz','k','atr','atr5']); 
    X['w']=hafta(h.t.values[X.k.values]) if len(X) else 0; return X
def fb(a):
    s,G,q,sv=a; h=yuk(s,q,sv)
    if h is None: return
    X=[]; rng=np.random.default_rng(6); m=2*mal(s,G); gun1=h.t.dt.normalize()
    for tf in (1,4):
        b=h if tf==1 else h.groupby([gun1,h.groupby(gun1).cumcount()//4]).agg(t=('t','first'),o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')).reset_index(drop=True)
        O=[b[k].values for k in 'ohlc']; at=atr(b).values; n=len(b); gu=pd.factorize(b.t.dt.normalize())[0]; nan=np.full(n,np.nan)
        for dd,p,e,S in bul(*O[1:],at):
            if e+1>=n-20 or gu[-1]-gu[e]<14: continue
            if sv and b.t.values[e]<np.datetime64(SINAV): continue
            D=O[2][dd]; P=O[1][p]; gf=O[0][e+1]; A=at[e]
            if gf<=S: continue
            sl=(gf-S)/A; mesafe={'1.00':(D+(P-D)/.382-gf)/A,'1.618':(D+(P-D)/.236-gf)/A,'uz1.0':(S+(P-D)-gf)/A,'uz1.618':(S+1.618*(P-D)-gf)/A,'yok':99.}
            K=[(True,e+1)]+[(False,int(x)) for x in rng.integers(e+2,min(e+22,n-3),5)]
            for hi,(ad,tp) in enumerate(mesafe.items()):
                if tp<=.1: continue
                for ger,k in K:
                    v=O[0][k]; x,bb,ne=cik(*O,gu,nan,nan,k,v,A,False,tp,sl,1.,0.,0,10,False); X.append((ger,tf,hi,k,100*(x/v-1)-m,(x-v)/A/sl,ne==2,h.t.values[0] if False else b.t.values[k]))
    X=pd.DataFrame(X,columns=['ger','tf','hed','k','net','R','vur','t']); X['w']=hafta(X.t.values) if len(X) else 0; return X
if __name__=='__main__':
    sv='sinav' in sys.argv
    for q in ((0,) if sv else (0,1)):
        print('######','YAPAY' if q else 'GERCEK','SINAV' if sv else 'GELISTIRME')
        D={G:topla(fa,G,q,sv) for G in ('ON','OYNAK','BIST100','SP')}; D['HEPSİ']=pd.concat(D.values())
        print('A) Uzatmada sat: gerçek−sahte (ATR; artı=uzatmadan sonra daha çok düşüyor) hedef1,5/stop0,75 (t) | 5 gün sonra (t)')
        for G,X in D.items():
            if q and G!='HEPSİ': continue
            for si,sn in enumerate(UZ):
                a=X[X.ger&(X.sev==si)]; b=X[~X.ger&(X.sev==si)]
                if len(a)<30: continue
                u=blok(a.w,a.atr,w2=b.w,x2=b.atr); v=blok(a.w,a.atr5,w2=b.w,x2=b.atr5); print(f'{G:8s}{sn} n{len(a):5d} | {u[0]:+.3f} t{u[1]:+.1f} | {v[0]:+.3f} t{v[1]:+.1f}')
        D={G:topla(fb,G,q,sv) for G in ('ON','OYNAK','BIST100','SP')}; D['HEPSİ']=pd.concat(D.values())
        print('B) Casper kırılım girişi (en çok 10 gün): n | net% rastgele% fark t | R rastgeleR fark t | KF | hedefe varış% rastgele%')
        for G,X in D.items():
            if q and G!='HEPSİ': continue
            for tf in (1,4):
                for hi,ad in enumerate(['1.00','1.618','uz1.0','uz1.618','yok']):
                    a=X[X.ger&(X.tf==tf)&(X.hed==hi)]; b=X[~X.ger&(X.tf==tf)&(X.hed==hi)]
                    if len(a)<30: continue
                    u=blok(a.w,a.net,w2=b.w,x2=b.net); v=blok(a.w,a.R,w2=b.w,x2=b.R); print(f'{G:8s}{tf}s {ad:7s} n{len(a):5d} | {a.net.mean():+.2f} {b.net.mean():+.2f} {u[0]:+.2f} t{u[1]:+.1f} | {a.R.mean():+.3f} {b.R.mean():+.3f} {v[0]:+.3f} t{v[1]:+.1f} | {pf(a.net):.2f} | {100*a.vur.mean():.0f} {100*b.vur.mean():.0f}')
