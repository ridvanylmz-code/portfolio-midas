import sys; sys.path.insert(0,'teknik/kod')
import numpy as np, pandas as pd, glob, os
import v25_swing as s
M=0.001
rows=[]
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    h=os.path.basename(p).split('_')[0]; d,g=s.hazirla(p)
    o,hh,l,c=(d[x].to_numpy() for x in 'ohlc'); fi=np.where(d.ilk)[0]; si=np.where(d.son)[0]
    # gün j: son bar si[j], ertesi gün ilk bar fi[j+1]
    G=[]
    for j in range(len(si)-1):
        a=si[j]; b=fi[j+1]
        if b<=a: continue
        gun_ac=o[fi[j]] if fi[j]<=a else np.nan
        G.append(dict(
            hisse=h, idx=a,
            standart=o[b]/c[a]-1,                       # kapanışta al, açılışta sat
            al_1saat_once=o[b]/o[a]-1,                  # son barın açılışında al (kapanıştan ~1 saat önce)
            sat_1saat_sonra=c[b]/c[a]-1,                # ilk barın kapanışında sat (açılıştan ~1 saat sonra)
            gunici=(c[a]/gun_ac-1),                     # o günün gün içi getirisi (filtre için)
            trend=bool(d.d_UST89.iat[a]) if not pd.isna(d.d_UST89.iat[a]) else False,
            cuma=d.t.iat[a].dayofweek==4,
            rsi2=d._rsi2.iat[a] if '_rsi2' in d else np.nan))
    G=pd.DataFrame(G); n=len(G); G['donem']=np.where(np.arange(n)<int(n*.6),'eg','te'); rows.append(G)
G=pd.concat(rows)
def oz(m, kol='standart', ad=''):
    x=G[m]; r=x[kol]-2*M
    e=r[x.donem=='eg']; t=r[x.donem=='te']
    ph=x.assign(r=r).groupby('hisse').r.mean()
    print(f'{ad:46s} gece/yıl≈{len(x)/len(G)*250:5.0f}  eğitim {e.mean()*100:+.3f}%  test {t.mean()*100:+.3f}%  isabet {(r>0).mean():.2f}  artı hisse {int((ph>0).sum())}/10')
tum=np.ones(len(G),bool)
print('— işlem başına net (tek yön %0,10) —')
oz(tum,ad='Standart: kapanışta al → açılışta sat')
oz(tum,'al_1saat_once','Al 1 saat önce (son barın açılışı)')
oz(tum,'sat_1saat_sonra','Sat 1 saat sonra (ilk barın kapanışı)')
oz(G.gunici<0,ad='Yalnız gün içi düşen günler')
oz(G.gunici>=0,ad='Yalnız gün içi yükselen günler')
oz(G.gunici<-0.02,ad='Yalnız gün içi −%2\'den fazla düşen günler')
oz(G.trend,ad='Yalnız günlük trend üstü (dünkü kapanış>EMA89)')
oz(~G.trend,ad='Yalnız trend altı')
oz(~G.cuma,ad='Cuma hariç (hafta sonu taşınmaz)')
oz(G.cuma,ad='Yalnız cuma (hafta sonu)')
