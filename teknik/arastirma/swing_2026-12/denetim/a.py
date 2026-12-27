from rejim import *
FR=(.236,.382,.5,.618,.786); FX=(1.,1.272,1.618)
def zig(h,l,A):
    """3 ATR zigzag; her bar için o ana dek teyitli pivotlar (yon,fiyat)."""
    out=[];P=[];dr=1;ex=h[0]
    for i in range(len(h)):
        if dr>0:
            ex=max(ex,h[i])
            if l[i]<ex-3*A[i]: P=P[-4:]+[(1,ex)];dr=-1;ex=l[i]
        else:
            ex=min(ex,l[i])
            if h[i]>ex+3*A[i]: P=P[-4:]+[(-1,ex)];dr=1;ex=h[i]
        out.append((list(P),dr,ex))
    return out
def cizgiler(d,I,Z,r):
    P,dr,ex=Z[r]; F=[];X=[]
    if len(P)>=2:
        a,b=P[-2][1],P[-1][1]; F+=[b+q*(a-b) for q in FR]; e=ex; F+=[e+q*(b-e) for q in FR]
        X+=[ex_+q*(b-a) for ex_ in (ex,) for q in FX]
    return dict(Fib=F,FibUzatma=X,EMA=[I['e'][n][r] for n in(21,34,50,89,144,200)],Ichimoku=[I['KJ'][r],I['TK'][r],I['SA'][r],I['SB'][r]])
def tek(a):
    yol,gr=a; d=oku(yol); q=d.c.pct_change().abs()
    if (q>.75).any(): d=d.iloc[int(np.where(q>.75)[0][-1])+1:].reset_index(drop=True)
    if len(d)<400: return [],[]
    I=ind(d); c,h,l=d.c,d.h,d.l; I['e']={n:c.ewm(span=n,adjust=False).mean().values for n in(21,34,50,89,144,200)}; md=lambda n:((h.rolling(n).max()+l.rolling(n).min())/2); I['TK']=md(9).values; I['SA']=((md(9)+md(26))/2).shift(26).values; I['SB']=md(52).shift(26).values
    A=I['A']; Z=zig(h.values,l.values,A); o,hh,ll,cc=[d[k].values for k in 'ohlc']; s=os.path.basename(yol)[:-4]; rng=np.random.default_rng(len(d)); T=[]
    for r in range(260,len(d)-12,4):       # ertesi 5 gün limit; 1,5 ATR hedef / 1 ATR stop / 10 gün (günlük, stop önce)
        for tur,L in cizgiler(d,I,Z,r).items():
            for x in L:
                u=(x-cc[r])/A[r]
                if not(-3<u<-.15): continue
                for ger in(1,0,0):
                    v=u if ger else u+rng.uniform(.35,1)*rng.choice([-1,1])
                    if v>-.15: continue
                    S=cc[r]+v*A[r]; f,e,g,k=limit_islem(o,hh,ll,cc,r+1,r+5,1,S,S+1.5*A[r],S-A[r],10)
                    if f>=0: T.append((gr,tur,d.t.values[f],ger,(k-g)/A[r]))
    K1=[]
    for r,f,e,g,x,ap,d0 in islemler(d,atrmin=.045,ciro=2e6):
        CL=cizgiler(d,I,Z,r); lim=cc[r]-A[r]; K1.append((gr,s,d.t.values[f],100*(x/g-1)-.3,*[min([abs(v-lim)/A[r] for v in CL[k] if v==v],default=9)<=.15 for k in CL]))
    return T,K1
if __name__=='__main__':
    L=[(f'{K}/d1/{s}.csv',g) for g in('OYNAK','ON') for s in liste(g)]+[(f'{K}/d1/{s}.csv','BIST100') for s in liste('BIST100')]+[(f'{K}/yeni/{f}','YENI') for f in sorted(os.listdir(f'{K}/yeni'))[:220]]
    with Pool(4) as p: R=p.map(tek,L,chunksize=4)
    X=pd.DataFrame(sum([a for a,_ in R],[]),columns='g tur t ger atr'.split()); X=X[X.t>='2016']; X['gercek']=X.ger==1
    print('Çizgiye limit alış, gerçek - kaydırılmış çizgi (ATR)')
    for (g,k),x in X.groupby(['g','tur']): z=ozet(x,B=300); print(f"{g:8s}{k:10s} n{z['n']:6d} gerçek {z['gercek']:+.3f} sahte {z['sahte']:+.3f} fark {z['fark']:+.3f} t {z['t']:+.1f}")
    Y=pd.DataFrame(sum([b for _,b in R],[]),columns='g s t net Fib FibUzatma EMA Ichimoku'.split()); Y=Y[(Y.t>='2016')]
    Y['herhangi']=Y[['Fib','FibUzatma','EMA','Ichimoku']].any(axis=1); Y['kac']=Y[['Fib','FibUzatma','EMA','Ichimoku']].sum(axis=1)
    print('\nLİMİT KURALI: limit fiyatı çizgiye ±0,15 ATR denk gelince / gelmeyince net %')
    for k in('Fib','FibUzatma','EMA','Ichimoku','herhangi'):
        a,b=Y[Y[k]],Y[~Y[k]]; f=a.net.mean()-b.net.mean(); print(f'{k:10s} denk n{len(a):5d} {a.net.mean():+.2f} | değil n{len(b):5d} {b.net.mean():+.2f} | fark {f:+.2f} t {f/np.hypot(bt(a,a.net),bt(b,b.net)):+.1f}')
    print('kaç aile denk:',{int(k):(len(v),round(v.net.mean(),2)) for k,v in Y.groupby('kac')})
