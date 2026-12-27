"""Bölüm 1: giriş türleri. python3 b1_giris.py [sinav]"""
from ortakD import *
AD=['a limit','b 1s kapanis','c sahte 1s','c sahte 4s','d RSI30','e -0.15ATR','R rastgele']
def f(a):
    s,G,q,sv=a; h=yuk(s,q,sv)
    if h is None: return
    g,d=hazir(h); rng=np.random.default_rng(3); X=[]; m=2*mal(s,G); O=[d[k] for k in 'ohlc']; n=len(d['c'])
    for r in gunler(g,sv,2 if sv or G=='ON' else 3):
        A=g.atr.values[r]; p=g.c.values[r]; i0=g.i0.values[r+1]; i1=g.i1.values[r+5]
        for si,sn in enumerate(SEV):
            x=(p-g[sn].values[r])/A
            if not(.1<=x<=2.5): continue
            D=[x]
            while len(D)<4:
                y=x+rng.uniform(.35,1)*rng.choice([-1,1])
                if y>=.1: D.append(y)
            for j,y in enumerate(D):
                L=p-y*A; F=girisler(*O,d['rsi'],d['son4'],d['bas4'],i0,i1,L,A); F=[(int(k),v,ti in(0,5),ti) for ti,(k,v) in enumerate(F)]
                if j==0: k=int(rng.integers(i0,i1+1)); F.append((k,O[0][k],False,6))
                for k,v,ici,ti in F:
                    if k<0 or k>=n-1: continue
                    e,b,ne=cik(*O,d['gun'],d['e20'],d['e4'],k,v,A,ici,1.5,1.0,1.,0.,0,5,False); e3,_,_=cik(*O,d['gun'],d['e20'],d['e4'],k,v,A,ici,99.,99.,1.,0.,0,3,False)
                    X.append((j==0,ti,si,y,k,100*(e/v-1)-m,(e-v)/A-m*v/100/A,100*(e3/v-1)-m,(e3-v)/A,100*r+si))
    X=pd.DataFrame(X,columns=['ger','tur','sev','uz','k','net','atr','net3','atr3','sid']); X['w']=hafta(h.t.values[X.k.values]); X['s']=s; return X
def tablo(X,G):
    print(f'\n{G}: tür | n | net% (tp1,5/sl1/5g) | KF | isabet | sahte net% | fark% t | fark ATR t | 3g stopsuz net% | fark3 ATR t | dolum/seviye')
    N=X[X.ger&(X.tur==0)]
    for t in range(7):
        a=X[X.ger&(X.tur==t)]; b=X[~X.ger&(X.tur==t)]
        if len(a)<30: continue
        z=f'{AD[t]:13s}|{len(a):6d}|{a.net.mean():+.2f}|{pf(a.net):.2f}|{100*(a.net>0).mean():.0f}'
        if len(b):
            u=[blok(a.w,a[k],w2=b.w,x2=b[k]) for k in ('net','atr','atr3')]; z+=f'|{b.net.mean():+.2f}|{u[0][0]:+.2f} {u[0][1]:+.1f}|{u[1][0]:+.3f} {u[1][1]:+.1f}|{a.net3.mean():+.2f}|{u[2][0]:+.3f} {u[2][1]:+.1f}|{len(a)/len(N):.2f}'
        if t:                                                        # limite göre: dolan işlem başına ortalama farkı
            u=blok(a.w,a.atr,w2=N.w,x2=N.atr); z+=f' || limite göre {u[0]:+.3f}ATR t{u[1]:+.1f}'
        print(z)
def havuz(D):
    X=pd.concat(D.values()); print('\nHAVUZ (4 grup, eşit satır)'); tablo(X,'HEPSİ')
    print('seviye bazında a limit ve b teyit: gerçek−sahte ATR (t)')
    for si,sn in enumerate(SEV):
        z=sn
        for t in (0,1,3):
            a=X[X.ger&(X.tur==t)&(X.sev==si)]; b=X[~X.ger&(X.tur==t)&(X.sev==si)]; u=blok(a.w,a.atr,w2=b.w,x2=b.atr); z+=f' | {AD[t]} n{len(a)} {u[0]:+.3f} t{u[1]:+.1f}'
        print(z)
if __name__=='__main__':
    sv='sinav' in sys.argv
    for q in ((0,) if sv else (0,1)):
        print('######','YAPAY' if q else 'GERCEK','SINAV' if sv else 'GELISTIRME'); D={G:topla(f,G,q,sv) for G in ('ON','OYNAK','BIST100','SP')}
        if not q: [tablo(D[G],G) for G in D]
        havuz(D)
        if not q and not sv: pd.concat([x.assign(G=k) for k,x in D.items()]).to_parquet('b1.pq') if False else None
