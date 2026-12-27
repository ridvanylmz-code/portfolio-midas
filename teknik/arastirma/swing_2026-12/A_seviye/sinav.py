"""Donmuş 3 kural + betimleyici sıra korelasyonu (dondurma.md). Sınav pkl'leri: olc.py h1|d1 gercek sinav"""
from cozum import *
from hassas_tz import tz
def rk(x,y): return pd.Series(x).rank().corr(pd.Series(y).rank())
G={'h1':pd.read_pickle('h1_gercek_X.pkl'),'h1s':pd.read_pickle('h1_gercek_sinav_X.pkl'),'d1':pd.read_pickle('d1_gercek_X.pkl'),'d1s':pd.read_pickle('d1_gercek_sinav_X.pkl')}
G['h1s']=G['h1s'][G['h1s'].t>='2026-03-01']; G['d1s']=G['d1s'][(G['d1s'].t>='2022-01-01')&(G['d1s'].t<'2025-01-01')]
MAL={'SP':.05,'ON':.15,'OYNAK':.15,'BIST100':.15}
K={'K1 kesişim>=2':lambda X:X[X.kes>=2],'K2 fraktal':lambda X:X[X.tur=='eskiTD_fraktal5'],'K3 hEMA21':lambda X:X[X.tur=='hEMA21']}
print({k:(str(v.t.min())[:10],str(v.t.max())[:10],len(v)) for k,v in G.items()})
for ad,f in K.items():
    for k,X in G.items():
        x=f(X[X.yon==1]); z=es(x); print(ad,k,'HEPSİ',{a:round(b,3) for a,b in z.items()},end=' | ')
        for g,y in x.groupby('grup'):
            z=es(y); r=y[y.gercek]; s=y[~y.gercek]; 
            if z: print(f"{g} n{z['n']} f{z['fark']:.3f} t{z['t']:.1f} net%{r.yuzde.mean()-2*MAL[g]:.2f} (sahte {s.yuzde.mean()-2*MAL[g]:.2f})",end=' ; ')
        print()
TT={k:tablo(X.assign(tur=tz(X)),['tur','yon']).set_index(['tur','yon']).t for k,X in G.items()}; T=pd.DataFrame(TT); T.round(2).to_csv('sinav_turler.csv')
print('test',T.count().to_dict(),'std',T.std().round(2).to_dict(),'max',T.max().round(2).to_dict()); print('sıra korelasyonu\n',T.rank().corr().round(2)); 
for y in (1,-1): x=T.xs(y,level='yon'); print('yön',y,'h1→h1s',round(x.h1.rank().corr(x.h1s.rank()),2)); print(x.sort_values('h1',ascending=False).head(6).round(2))
Z=T.sum(axis=1)/T.notna().sum(axis=1)**.5; print('dört dönem birleşik t (Stouffer)\n',Z.sort_values().round(2).tail(8),Z.std())
