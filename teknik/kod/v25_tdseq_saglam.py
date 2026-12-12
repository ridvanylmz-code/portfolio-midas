import sys; sys.path.insert(0,'teknik/kod'); import v25_tdseq as t, glob, os, numpy as np, pandas as pd
rows=[]
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    h=os.path.basename(p).split('_')[0]; d=t.td(t.yukle(p,'4s')); o=d.o.to_numpy()
    for ad,sg,cik,H in (('HA 4s, HA kırmızıda çık','ha_y','TD',None),('TD13 4s, 13 bar tut','b13','H',13),('RSI30 4s, 5 bar','rsi30','H',5)):
        for g,x in t.islemler(d,sg,cik,H):
            rows.append(dict(ad=ad,h=h,yil=d.t.iat[g].year,r=o[x]/o[g]-1,bar=x-g))
R=pd.DataFrame(rows)
for ad,G in R.groupby('ad',sort=False):
    print(f'\n{ad}: ort. süre {G.bar.mean():.1f} bar (4s)')
    for m in (0.001,0.002,0.003): print(f'  maliyet tek yön %{m*100:.1f}: net/işlem {(G.r-2*m).mean()*100:+.2f}%  artı hisse {int(((G.r-2*m).groupby(G.h).mean()>0).sum())}/{G.h.nunique()}')
    y=G.assign(n=G.r-0.002).groupby('yil').n.agg(['mean','count']); print('  yıl yıl (%0,1):', ' '.join(f"{i}:{v*100:+.2f}%({c})" for i,(v,c) in y.iterrows()))
    print('  hisse:', ' '.join(f"{i}:{v*100:+.1f}" for i,v in (G.r-0.002).groupby(G.h).mean().items()))
