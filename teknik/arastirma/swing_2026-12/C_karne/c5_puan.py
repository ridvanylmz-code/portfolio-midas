"""puan.py'nin yapay fiyatta (bilgi yok) uzaklık/genişlik yanlılığı ve gürültüsü"""
from ort import *; sys.path.insert(0,K+'/motor'); import puan as PU, karne_adil as KA
rng=np.random.default_rng(0); R=[]
sk={'✓':1.,'½':.5,'✗':0.}
for sd in range(3):
    for k in AD:
        g=O.gunluk(O.yapay(H[k],sd)); n=len(g); c,at,h,l=g.c.values,g.atr.values,g.h.values,g.l.values
        for r in rng.integers(30,n-15,120):
            for d in (.25,.75,1.25,1.75,2.5):
                for w in (.1,.36,.8):
                    y=rng.choice([-1,1]); a=c[r]+y*d*at[r]; lo,hi=(a,a+w*at[r]) if y>0 else (a-w*at[r],a); s,_=PU.bolge_puan(g,r,lo,hi); v,_=KA.vskor(h,l,c,at,r,np.array([lo]),np.array([hi])); R.append((d,w,sk.get(s,np.nan),v[0]))
R=pd.DataFrame(R,columns='uzak gen puan adil'.split()); print('puan.py'); print((100*R.pivot_table(index='uzak',columns='gen',values='puan')).round(0)); print('karne_adil'); print((100*R.pivot_table(index='uzak',columns='gen',values='adil')).round(0))
B=bolge(); s=[]
for z in B.itertuples():
    q,rol=PU.bolge_puan(G[z.hisse],z.r,z.alt,z.ust); s.append(sk.get(q,np.nan))
B['s']=s; print('gerçek: rol',(100*B.groupby('rol').s.mean()).round(0).to_dict(),B.s.notna().sum(),'uzaklık med ATR',(np.minimum(abs(B.alt-B.p),abs(B.ust-B.p))/B.A).groupby(B.rol).median().round(2).to_dict())
# aynı seviyenin tekrar puanlanması
d=B[B.s.notna()].sort_values(['hisse','r']); tek=0; son={}
for z in d.itertuples():
    m=(z.alt+z.ust)/2
    if not any(abs(m-x)<.25*z.A and z.r-r0<=7 for x,r0 in son.get(z.hisse,[])): tek+=1
    son.setdefault(z.hisse,[]).append((m,z.r))
print('puanlanan',len(d),'yeni seviye',tek)
# puan ✓ olup kural parası kaybeden
X=pd.read_pickle('c2.pkl'); X=X[X.gercek&X.dol&(X['mod']=='kapanis')&(X.kenar=='ilk')]; key=B[B.rol!='pivot'].copy(); key['y']=np.where(key.rol=='destek',1,-1); key['uzak']=(np.where(key.y>0,key.p-key.ust,key.alt-key.p)/key.A).round(6); X['uzak']=X.uzak.round(6)
M=X.merge(key[['hisse','r','y','uzak','s']],on=['hisse','r','y','uzak']); print('puan → para',M.groupby('s').yuzde.agg(['size','mean','median',lambda v:(v>0).mean()]).round(2))
# gürültü: gereken hafta
Z=pd.read_pickle('c2.pkl'); Z=Z[Z.dol&(Z['mod']=='kapanis')&(Z.y>0)]
for ken in ('ilk','orta'):
    f=O.ozet(Z[Z.kenar==ken]); se=f['fark']/f['t']; print(ken,'AL fark SE',round(se,3),'ATR; 7 haftada seçilebilir en küçük fark (t=2, %80 güç)',round(2.8*se,2),'0,15 ATR için hafta',round(f['hafta']*(2.8*se/.15)**2),'0,10 için',round(f['hafta']*(2.8*se/.10)**2))
