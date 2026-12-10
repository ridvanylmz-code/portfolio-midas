"""Donchian/gece sağlamlık (komşuluk, maliyet, yıl, gece/gün içi ayrışması). python3 teknik/kod/v25_swing_saglam.py"""
import sys; sys.path.insert(0,'teknik/kod')
import numpy as np, pandas as pd, glob, os
import v25_swing as s
V={}
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    d,g=s.hazirla(p); V[os.path.basename(p).split('_')[0]]=d
def donch(d,ng,nc):
    d=d.copy(); d['dch']=d.h.rolling(ng).max().shift(1); d['dcl']=d.l.rolling(nc).min().shift(1)
    return s.sinyal_cikis(d, lambda d:(d.c>d.dch).to_numpy(), lambda d:(d.c<d.dcl).to_numpy(), max_bar=10**6)
print('== Donchian komşuluk: işlem başı net % (maliyet %0,10 tek yön) eğitim/test, artı hisse ==')
rows=[]
for ng in (10,20,40,80):
    for nc in (5,10,20,40):
        if nc>ng: continue
        res={'eg':[],'te':[]}; cnt={'eg':0,'te':0}; ny=[]
        for h,d in V.items():
            T=np.array(donch(d,ng,nc)); n=len(d); b=int(n*.6)
            r=T[:,3]/T[:,1]-1-0.002; gi=T[:,0]
            for k,m in (('eg',gi<b),('te',gi>=b)):
                res[k].append(r[m].mean()*100); cnt[k]+= r[m].mean()>0
            ny.append(len(T)/(d.gun.nunique()/252))
        rows.append(dict(giris=ng,cikis=nc,eg=np.mean(res['eg']),eg_arti=cnt['eg'],te=np.mean(res['te']),te_arti=cnt['te'],islem_yil=np.mean(ny)))
print(pd.DataFrame(rows).round(2).to_string(index=False))

print('\n== Donchian 20/10: maliyet duyarlılığı ve yıllar ==')
TT={}
for h,d in V.items():
    T=np.array(donch(d,20,10)); TT[h]=(T,d)
for M in (0.0005,0.001,0.002,0.003):
    a=[ (T[:,3]/T[:,1]-1-2*M).mean()*100 for T,d in TT.values()]
    print(f'tek yön %{M*100:.2f}: ort {np.mean(a):.2f}% artı {sum(x>0 for x in a)}/10')
yy={}
for h,(T,d) in TT.items():
    yl=d.t.dt.year.to_numpy()[T[:,0].astype(int)]; r=T[:,3]/T[:,1]-1-0.002
    for y in np.unique(yl): yy.setdefault(y,[]).append(r[yl==y].mean()*100)
print('yıllar:',{y:(round(np.mean(v),2),f'{sum(x>0 for x in v)}/{len(v)}') for y,v in sorted(yy.items())})
print('hisse bazında (net %/işlem, işlem/yıl, isabet):',{h:(round((T[:,3]/T[:,1]-1-0.002).mean()*100,2),round(len(T)/(d.gun.nunique()/252)),round(((T[:,3]/T[:,1]-1-0.002)>0).mean(),2)) for h,(T,d) in TT.items()})

print('\n== Gece/gün içi ayrışması (ortalama %/gün, maliyetsiz) ==')
for h,d in V.items():
    ilk=d.ilk.to_numpy(); son=d.son.to_numpy(); o=d.o.to_numpy(); c=d.c.to_numpy()
    fi=np.where(ilk)[0]; si=np.where(son)[0]
    gece=[o[fi[j+1]]/c[si[j]]-1 for j in range(len(si)-1) if fi[j+1]>si[j]]
    gun=[c[si[j]]/o[fi[j]]-1 for j in range(min(len(fi),len(si)))]
    n=len(gece); b=int(n*.6)
    print(f'{h:6s} gece eğitim {np.mean(gece[:b])*100:+.3f} test {np.mean(gece[b:])*100:+.3f} | gün içi {np.mean(gun)*100:+.3f} | başabaş maliyet (tek yön) ≈ %{np.mean(gece)*50:.3f}')
