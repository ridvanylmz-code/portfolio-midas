"""Görev C ortak: hisse verisi, bölge tablosu, haftalık blok aralığı."""
import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0,'/home/user/ar'); import ortak as O
V='/home/user/portfolio-midas/teknik/veri/'; K=os.path.dirname(os.path.abspath(__file__))
AD={s.split('_')[1]:s for s in O.ON}; PZ={k:s.split('_')[0] for k,s in AD.items()}
H={k:O.yukle(s,'h1',True) for k,s in AD.items()}; G={k:O.gunluk(h) for k,h in H.items()}
MAL={k:.15 for k in AD}                                  # tek yön %; hepsi oynak/küçük ya da BIST
def ri(k,ref): return int(np.flatnonzero(G[k].t.values<=np.datetime64(ref))[-1])
def rejim():
    T=json.load(open(V+'pano_tahminler.json')); o={}
    for t in T:
        m=t.get('momentum','') or ''; o[(t['hafta'],t['hisse'])]=next((x for x in ('risk-off','risk-on','nötr') if '→ '+x in m or '→ **'+x in m),None)
    return o
def bolge():
    B=pd.read_csv(V+'bolgeler.csv'); B['r']=[ri(z.hisse,z.ref) for z in B.itertuples()]
    B['p']=[G[z.hisse].c.values[z.r] for z in B.itertuples()]; B['A']=[G[z.hisse].atr.values[z.r] for z in B.itertuples()]
    B['pazar']=B.hisse.map(PZ); B['w']=(B.ust-B.alt); B['rol']=np.where(B.alt>B.p,'direnç',np.where(B.ust<B.p,'destek','pivot'))
    B['guc']=B.guc.replace({'izleme':'İzleme'}); B['ref']=pd.to_datetime(B.ref)
    s=B.drop_duplicates(['hisse','r'])[['hisse','r']].sort_values(['hisse','r']); s['r2']=s.groupby('hisse').r.shift(-1)
    B=B.merge(s,on=['hisse','r']); B['r2']=[int(min(z.r+5,len(G[z.hisse])-1,z.r2 if z.r2==z.r2 else 9e9)) for z in B.itertuples()]   # emir sonraki analize dek (en çok 5 gün) geçerli
    return B
def boot(x,w,B=2000):
    """ortalama, t, %95 aralık: takvim haftası blokları"""
    x=np.asarray(x,float); g=pd.DataFrame(dict(x=x,w=pd.to_datetime(pd.Series(np.asarray(w))).dt.to_period('W').astype(str).values)).groupby('w').x.agg(['sum','count']).values
    if len(g)<2: return dict(n=len(x),ort=x.mean() if len(x) else np.nan,t=np.nan,a=np.nan,u=np.nan)
    i=np.random.default_rng(0).integers(0,len(g),(B,len(g))); b=g[i,0].sum(1)/g[i,1].sum(1); return dict(n=len(x),ort=x.mean(),t=x.mean()/b.std(),a=np.quantile(b,.025),u=np.quantile(b,.975))
