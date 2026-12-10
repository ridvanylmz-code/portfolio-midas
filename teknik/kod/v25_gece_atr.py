import sys; sys.path.insert(0,'teknik/kod')
import numpy as np, pandas as pd, glob, os
import v25_swing as s
M=0.001
def gunluk(p):
    d,_=s.hazirla(p)
    d['gun']=d.t.dt.date
    g=d.groupby('gun').agg(O=('o','first'),H=('h','max'),L=('l','min'),C=('c','last')).reset_index()
    tr=np.maximum(g.H-g.L,np.maximum(abs(g.H-g.C.shift()),abs(g.L-g.C.shift())))
    g['atr']=tr.rolling(14).mean().shift(1)   # dünkü ATR (bugünü bilmeden)
    g['cuma']=pd.to_datetime(g.gun).dt.dayofweek==4
    return g.dropna().reset_index(drop=True)
def sim(g,kural,k,giris='hep'):
    O,C,A=g.O.values,g.C.values,g.atr.values
    r=np.zeros(len(g)); tut=False; n=0; gun_tut=0
    for j in range(len(g)):
        if tut:
            gap=(O[j]-C[j-1])/A[j]
            sat = (kural=='std') or (kural=='abs' and abs(gap)>=k) or (kural=='yukari' and gap>=k) \
               or (kural=='yuk_stop' and (gap>=k or gap<=-k))
            if sat: r[j]+=O[j]/C[j-1]-1-M; tut=False
            else:   r[j]+=C[j]/C[j-1]-1; gun_tut+=1          # gün boyu tut
        if not tut:
            ok = giris=='hep' or (giris=='yukselen' and C[j]>=O[j])
            if ok: tut=True; r[j]-=M; n+=1
    return r,n,gun_tut
rows=[]
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    h=os.path.basename(p).split('_')[0]; g=gunluk(p); m=int(len(g)*.6); yil=len(g)/250
    bh=g.C.pct_change().fillna(0).values
    for ad,kural,k,gir in [('Standart (her açılışta sat)','std',0,'hep'),
        ('Fark ≥0,25 ATR ise sat','abs',.25,'hep'),('Fark ≥0,5 ATR ise sat','abs',.5,'hep'),('Fark ≥1 ATR ise sat','abs',1,'hep'),
        ('Yalnız yukarı ≥0,25 ATR sat','yukari',.25,'hep'),('Yalnız yukarı ≥0,5 ATR sat','yukari',.5,'hep'),
        ('Yukarı ≥0,5 sat, aşağı ≥0,5 stop','yuk_stop',.5,'hep'),
        ('Standart + yalnız yükselen gün al','std',0,'yukselen'),
        ('Yukarı ≥0,25 ATR sat + yükselen gün al','yukari',.25,'yukselen')]:
        r,n,gt=sim(g,kural,k,gir)
        for dn,sl in (('eg',slice(0,m)),('te',slice(m,None))):
            x=r[sl]; b=bh[sl]
            rows.append(dict(ad=ad,h=h,d=dn,yil=(1+x).prod()**(250/len(x))-1,sh=x.mean()/x.std()*np.sqrt(250),
                 bh=(1+b).prod()**(250/len(b))-1,isl=n/yil,gunici=gt/len(g)))
R=pd.DataFrame(rows)
for ad,G in R.groupby('ad',sort=False):
    e,t=G[G.d=='eg'],G[G.d=='te']
    print(f"{ad:40s} işlem/yıl {G.isl.mean():4.0f} gün içi tutma %{G.gunici.mean()*100:3.0f} | yıllık medyan eğt {e.yil.median()*100:+5.0f}% test {t.yil.median()*100:+5.0f}% | Sharpe eğt {e.sh.mean():+.2f} test {t.sh.mean():+.2f} | standarttan iyi(test) ", end='')
    st=R[(R.ad=='Standart (her açılışta sat)')&(R.d=='te')].set_index('h').sh
    print(f"{int((t.set_index('h').sh>st).sum())}/10")
print('Al-tut yıllık medyan test', f"{R[(R.d=='te')&(R.ad=='Standart (her açılışta sat)')].bh.median()*100:+.0f}%")
