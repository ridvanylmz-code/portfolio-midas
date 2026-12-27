"""Bölüm 3: aynı girişlerde çıkış türleri + stop eğrisi. python3 b3_cikis.py [sinav]"""
from ortakD import *
#            tp  sl oran iz em gun ilkyok
C={'T1.5 S1 5g (taban)':(1.5,1,1,0,0,5,0)}
for t in (1,2,3): C[f'T{t} S1 5g']=(t,1,1,0,0,5,0)
for t in (1,1.5,2,3): C[f'T{t} S1.5 10g']=(t,1.5,1,0,0,10,0)
C['yarı T1.5 + iz2 S1 10g']=(1.5,1,.5,2,0,10,0); C['yarı T1.5 + iz2 S1.5 10g']=(1.5,1.5,.5,2,0,10,0); C['yarı T1.5 + iz1.5 S1 5g']=(1.5,1,.5,1.5,0,5,0)
for m in (1.5,2,3): C[f'chandelier {m} S1.5 10g']=(99,min(m,1.5),1,m,0,10,0)
C['EMA20 1s S1 10g']=(99,1,1,0,1,10,0); C['EMA20 4s S1 10g']=(99,1,1,0,4,10,0); C['T3 + EMA20 4s S1.5']=(3,1.5,1,0,4,10,0)
for d in (3,5,10): C[f'süre {d}g stopsuz']=(99,99,1,0,0,d,0); C[f'süre {d}g S1.5']=(99,1.5,1,0,0,d,0)
for s in (.15,.3,.5,.75,1.5,2,3,99): C[f'STOP {s} T1.5 5g']=(1.5,s,1,0,0,5,0)
for s in (.5,1): C[f'STOP {s} ilk gün yok']=(1.5,s,1,0,0,5,1)
for s in (.5,1,2): C[f'STOP {s} T3 10g']=(3,s,1,0,0,10,0)
CA=list(C); GR=['limit','teyit1s','rastgele']
def f(a):
    s,G,q,sv=a; h=yuk(s,q,sv)
    if h is None: return
    g,d=hazir(h); rng=np.random.default_rng(5); X=[]; m=2*mal(s,G); O=[d[k] for k in 'ohlc']; n=len(d['c'])
    if not len(gunler(g,sv,1,17)): return
    q0=g.i0.values[gunler(g,sv,1,17)[0]+1]; mu=100*np.mean(O[3][q0+1:]/O[3][q0:-1]-1)   # değerlendirme penceresinin bar başına ortalama getirisi
    for r in gunler(g,sv,2 if sv or G=='ON' else 4,17):
        A=g.atr.values[r]; p=g.c.values[r]; i0=g.i0.values[r+1]; i1=g.i1.values[r+5]; L=[]
        x=[(p-g[sn].values[r])/A for sn in SEV]; x=[y for y in x if .1<=y<=2.5]
        for y in (rng.choice(x,min(2,len(x)),replace=False) if x else []):
            F=girisler(*O,d['rsi'],d['son4'],d['bas4'],i0,i1,p-y*A,A)
            L+=[(int(F[k,0]),F[k,1],k==0,k) for k in (0,1) if F[k,0]>0]
        for _ in range(2): k=int(rng.integers(i0,i1+1)); L.append((k,O[0][k],False,2))
        for k,v,ici,ti in L:
            if d['gun'][k]+10>=len(g): continue
            son5=O[3][g.i1.values[d['gun'][k]+4]]
            for ci,(tp,sl,oran,iz,em,gu,iy) in enumerate(C.values()):
                e,b,ne=cik(*O,d['gun'],d['e20'],d['e4'],k,v,A,ici,float(tp),float(sl),float(oran),float(iz),em,gu,bool(iy))
                X.append((ti,ci,k,100*(e/v-1)-m,(e-v)/A-m*v/100/A,ne,d['gun'][b]-d['gun'][k],son5>v,100*(e/v-1)-m-mu*(b-k)))
    X=pd.DataFrame(X,columns=['gir','cik','k','net','atr','ned','gun','geri','ark']); X['w']=hafta(h.t.values[X.k.values.astype(int)]) if len(X) else 0; return X
def tek(D,q):
    print('\nÇıkış | gir: net% KF (tabana göre fark ATR, t) ... | ort gün | stop% | stoplananın 5. gün girişin üstünde olanı% || piyasa akıntısı düşülmüş net% (t), tabana göre fark% (t)')
    X=pd.concat(D.values(),ignore_index=True)
    for ci,ad in enumerate(CA):
        z=f'{ad:26s}'
        for ti in (0,1,2):
            a=X[(X.cik==ci)&(X.gir==ti)]; b=X[(X.cik==0)&(X.gir==ti)]; u=blok(a.w,a.atr-b.atr.values); z+=f'| {a.net.mean():+.2f} {pf(a.net):.2f} ({u[0]:+.3f} t{u[1]:+.1f}) '
        a=X[X.cik==ci]; st=a[a.ned==1]; b=X[X.cik==0]; u=blok(a.w,a.ark); v=blok(a.w,a.ark-b.ark.values); print(z+f'| {a.gun.mean():.1f} | {100*(a.ned==1).mean():.0f} | {100*st.geri.mean() if len(st) else 0:.0f} || {u[0]:+.2f} t{u[1]:+.1f}, {v[0]:+.2f} t{v[1]:+.1f}')
def grup(D):
    print('\nGrup bazında net% / KF / ATR [akıntısız net%] (bütün girişler): '+' | '.join(f'{G} n={len(x)//len(CA)}' for G,x in D.items()))
    for ci,ad in enumerate(CA):
        print(f'{ad:26s}'+' | '.join(f'{a.net.mean():+.2f} {pf(a.net):.2f} {a.atr.mean():+.3f} [{a.ark.mean():+.2f}]' for a in (x[x.cik==ci] for x in D.values())))
if __name__=='__main__':
    sv='sinav' in sys.argv
    for q in ((0,) if sv else (0,1)):
        print('######','YAPAY' if q else 'GERCEK','SINAV' if sv else 'GELISTIRME'); D={G:topla(f,G,q,sv) for G in ('ON','OYNAK','BIST100','SP')}
        tek(D,q)
        if not q: grup(D)
