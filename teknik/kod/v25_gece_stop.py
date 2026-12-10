import sys; sys.path.insert(0,'/tmp/claude-0/s/715174339653/scratchpad'); sys.path.insert(0,'teknik/kod')
import numpy as np, pandas as pd, glob, os
exec(open('teknik/kod/v25_gece_atr.py').read().split('rows=[]')[0])
def sim2(g,kural,k,giris='hep'):
    O,H,L,C,A=g.O.values,g.H.values,g.L.values,g.C.values,g.atr.values
    r=np.zeros(len(g)); tut=False; n=0; gt=0; giris_f=stop=0
    for j in range(len(g)):
        if tut:
            if kural=='std': sat_ac=True
            elif kural=='karda': sat_ac=O[j]>giris_f           # açılış alıştan yüksekse kârı al
            elif kural=='hic': sat_ac=False
            if sat_ac: r[j]+=O[j]/C[j-1]-1-M; tut=False
            elif O[j]<=stop: r[j]+=O[j]/C[j-1]-1-M; tut=False   # boşlukla stop altı
            elif L[j]<=stop: r[j]+=stop/C[j-1]-1-M; tut=False   # gün içi stop
            else:
                r[j]+=C[j]/C[j-1]-1; gt+=1
                if kural=='hic': stop=max(stop,C[j]-k*A[j])     # iz süren
        if not tut and (giris=='hep' or C[j]>=O[j]):
            tut=True; r[j]-=M; n+=1; giris_f=C[j]; stop=C[j]-k*A[j]
    return r,n,gt
rows=[]
for p in sorted(glob.glob('teknik/is/test/*_1h.csv')):
    h=os.path.basename(p).split('_')[0]; g=gunluk(p); m=int(len(g)*.6); yil=len(g)/250
    for ad,kural,k,gir in [('Standart: her açılışta sat','std',9,'yukselen'),
        ('Açılış kârdaysa sat, değilse tut; stop 0,5 ATR','karda',.5,'yukselen'),
        ('Açılış kârdaysa sat, değilse tut; stop 1 ATR','karda',1,'yukselen'),
        ('Açılış kârdaysa sat, değilse tut; stop 1,5 ATR','karda',1.5,'yukselen'),
        ('Açılış kârdaysa sat, değilse tut; stop 2 ATR','karda',2,'yukselen'),
        ('Hiç açılışta satma, iz süren stop 1 ATR','hic',1,'yukselen'),
        ('Hiç açılışta satma, iz süren stop 2 ATR','hic',2,'yukselen')]:
        r,n,gt=sim2(g,kural,k,gir)
        for dn,sl in (('eg',slice(0,m)),('te',slice(m,None))):
            x=r[sl]; rows.append(dict(ad=ad,h=h,d=dn,yil=(1+x).prod()**(250/len(x))-1,sh=x.mean()/x.std()*np.sqrt(250),isl=n/yil,gti=gt/len(g)))
R=pd.DataFrame(rows); st=R[(R.ad.str.startswith('Standart'))&(R.d=='te')].set_index('h').sh
for ad,G in R.groupby('ad',sort=False):
    e,t=G[G.d=='eg'],G[G.d=='te']
    print(f"{ad:48s} işlem/yıl {G.isl.mean():4.0f} gün içi %{G.gti.mean()*100:3.0f} | yıllık eğt {e.yil.median()*100:+4.0f}% test {t.yil.median()*100:+4.0f}% | Sharpe {e.sh.mean():+.2f}/{t.sh.mean():+.2f} | std'den iyi {int((t.set_index('h').sh>st).sum())}/10")
