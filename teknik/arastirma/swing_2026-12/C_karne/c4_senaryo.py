"""A/B senaryoları (v2.4 biçimi): tetik önce hangisi, hedefe varış, yazı-tura (sürüklenmesiz yürüyüş) kıyası, para."""
from ort import *; import re
T=json.load(open(V+'pano_tahminler.json')); num=lambda s:float(s.replace('.','').replace(',','.')) if ',' in s else float(s)
def ilk(s):
    s=re.sub(r'\d\d\.\d\d(\.\d\d(\d\d)?)?','',s or ''); m=re.findall(r'\d+(?:\.\d{3})*(?:,\d+)?',s); return [num(x) for x in m[:2]]
R=[]; Bz=bolge().drop_duplicates(['analiz','hisse']).set_index(['analiz','hisse']).r
for t in T:
    m=re.search(r'B: ([\d.,]+) altı kapanış → (.*?), sonra .*?/ A: ([\d.,]+) üstü kapanış → (.*?), sonra',t['ana_senaryo'])
    k=t['hisse']; r=Bz.get((t['hafta'],k))
    if not m or r is None: continue
    bt,at=num(m[1]),num(m[3]); bh,ah=ilk(m[2]),ilk(m[4]); g=G[k]; A=g.atr.values[r]; c=g.c.values; p=c[r]; N=len(g)-1
    ts=next(((j,'A' if c[j]>at else 'B') for j in range(r+1,min(r+7,N)+1) if c[j]>at or c[j]<bt),(None,None)); q=dict(an=t['hafta'],t=g.t.values[r],k=k,p=p,A=A,ilk=ts[1],pA=(p-bt)/(at-bt),isabet=t.get('isabet'))
    j=ts[0]
    if j and j<N:
        y=1 if ts[1]=='A' else -1; hd=(min(ah) if y>0 else max(bh)) if (ah if y>0 else bh) else None; e=g.o.values[j+1]; st=bt if y>0 else at; q|=dict(giris=e,yanlis_yon=y,)
        # sabit getiri: tetikten sonra 5 gün
        z=min(j+5,N); q['g5']=y*100*(c[z]/e-1); q['g5A']=y*(c[z]-e)/A
        if hd and y*(hd-e)>0:
            q['sans']=y*(e-st)/(y*(hd-st)); q['so']=None
            for i in range(j+1,min(j+10,N)+1):
                if y*((g.h if y>0 else g.l).values[i]-hd)>=0: q['so']=1; q['pnl']=y*(hd-e)/A; break
                if y*(c[i]-st)<0: q['so']=0; q['pnl']=y*(c[i]-e)/A; break
            else: q['pnl']=y*(c[min(j+10,N)]-e)/A
        elif hd: q['gecmis']=1
        else: q['hedefyok']=1
    R.append(q)
R=pd.DataFrame(R); R['pz']=R.k.map(PZ); print(len(R),'ilk tetik',R.ilk.value_counts(dropna=False).to_dict(),'beklenen A payı (uzaklıktan)',R.pA.mean().round(2),'gerçek A payı',(R.ilk[R.ilk.notna()]=='A').mean().round(2)); print(R.groupby('pz').ilk.value_counts().unstack())
u=R[R.ilk.notna()].copy(); u['uid']=[f'{a}{b}{c}' for a,b,c in zip(u.k,u.ilk,u.giris)]; u=u.drop_duplicates('uid'); print('tekil tetik',len(u))
for s in 'AB':
    x=u[u.ilk==s]; print(s,'tetik sonrası 5 gün yön getirisi %',{a:round(float(b),2) for a,b in boot(x.g5.dropna(),x.t[x.g5.notna()]).items()},'doğru yön',round((x.g5>0).mean()*100),'hedef zaten geçilmiş',int(x.get('gecmis',pd.Series()).sum()),'hedef yok',int(x.hedefyok.sum()))
    y=x[x.so.notna()]; y=y.assign(f=y.so.astype(float)-y.sans); print('   hedef mi iptal mi: n',len(y),'isabet',round(100*y.so.astype(float).mean()),'yazı-tura',round(100*y.sans.mean()),'fark',{a:round(100*float(b),1) if a in('ort','a','u') else round(float(b),2) for a,b in boot(y.f,y.t).items()},'bitmemiş',int(x.sans.notna().sum()-len(y)),'pnl ATR',{a:round(float(b),2) for a,b in boot(x.pnl.dropna(),x.t[x.pnl.notna()]).items()})
u.to_csv('senaryo.csv',index=False)
# elle puanlar + olasılık yazılmış eski dönem
E=pd.DataFrame(T); E=E[E.olasilik.str.contains('%',na=False)]
def coz(o):
    a=re.search(r'A\D{0,4}%(\d+)',o); b=re.search(r'B\D{0,4}%(\d+)',o); return (float(a[1]) if a else (100-float(b[1]) if b else None))
E['pa']=E.olasilik.map(coz); print('olasılıklı kayıt',len(E),E.olasilik.value_counts().head(12).to_dict()); print(E.isabet.value_counts().to_dict())
def son(i):
    i=str(i)
    if 'A ✓' in i or '(A' in i and i.startswith('✓'): return 'A'
    if 'B ✓' in i or i.startswith('✓ (B'): return 'B'
E['s']=E.isabet.map(son); x=E[E.s.notna()&E.pa.notna()]; print('olasılık sınaması n',len(x),'A payı',(x.s=='A').mean().round(2),'yazılan A ort',x.pa.mean().round(1),'Brier',((x.pa/100-(x.s=='A'))**2).mean().round(3),'(yazı-tura 0,25)','yüksek olasılıklı doğru',((x.pa>50)==(x.s=='A'))[x.pa!=50].mean().round(2),(x.pa!=50).sum())
E2=pd.DataFrame(T); E2['s']=E2.isabet.map(son); print('elle sonuç tüm',E2.s.value_counts().to_dict(),'dönem',E2.groupby(E2.hafta>='2026-11-01').s.value_counts().to_dict())
