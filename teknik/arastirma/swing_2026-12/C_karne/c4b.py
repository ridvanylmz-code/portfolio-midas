from ort import *; import re
T=pd.DataFrame(json.load(open(V+'pano_tahminler.json'))); E=T[T.olasilik.str.contains('%',na=False)&T.olasilik.str.contains('A ')].copy()
def pa(o):
    a=re.search(r'A %(\d+)',o); b=re.search(r'B %(\d+)',o); return float(a[1]) if a else 100-float(b[1])
E['pa']=E.olasilik.map(pa); E['ana']=np.where(E.pa>50,'A',np.where(E.pa<50,'B','='))
def ne(r):
    i=r.isabet
    if re.search(r'A ✓|✓ \(A|A1 ✓',i): return 'A'
    if re.search(r'B ✓|✓ \(B|B hedefi ✓',i): return 'B'
    if i.startswith('✓') and r.ana!='=': return r.ana
    if i.startswith('½'): return '½'
    return '?'
E['s']=E.apply(ne,axis=1); print(len(E),E.groupby(['ana','s']).size().unstack(fill_value=0)); x=E[(E.ana!='=')&E.s.isin(['A','B'])]; print('güçlü taraf bildi',(x.ana==x.s).mean().round(2),len(x),'½ yarım sayılırsa',((x.ana==x.s).sum()+.5*((E.ana!='=')&(E.s=='½')).sum())/((E.ana!='=')&E.s.isin(['A','B','½'])).sum())
y=E[E.s.isin(['A','B'])]; print('Brier',((y.pa/100-(y.s=='A'))**2).mean().round(3),len(y),'A gerçekleşme',(y.s=='A').mean().round(2)); print('ana B/A yazılıp karşı taraf olunca yine ✓ yazılan',E[(E.ana!='=')&(E.ana!=E.s)&E.isabet.str.startswith('✓')&E.s.isin(['A','B'])].id.tolist())
u=pd.read_csv('senaryo.csv'); q=[]
for z in bolge().drop_duplicates(['hisse','r']).itertuples():
    g=G[z.hisse]
    for j in range(z.r+1,min(z.r+5,len(g)-2)+1): e=min(j+5,len(g)-1); q.append((z.pazar,z.hisse,j,g.t.values[j],100*(g.c.values[e]/g.o.values[j+1]-1) if j+1<=e else np.nan))
q=pd.DataFrame(q,columns='pz k j t g5'.split()).dropna().drop_duplicates(['k','j']); print('aynı günlerde rastgele al 5 gün %',q.g5.mean().round(2),q.groupby('pz').g5.mean().round(2).to_dict()); a=u[(u.ilk=='A')&u.g5.notna()]; a=a.assign(k0=a.k.map(q.groupby('k').g5.mean())); print('A tetiği − aynı hissenin ortalaması',boot(a.g5-a.k0,a.t)); print(a.groupby('pz').g5.agg(['size','mean','median']).round(2)); b=u[(u.ilk=='B')&u.g5.notna()]; b=b.assign(k0=-b.k.map(q.groupby('k').g5.mean())); print('B tetiği (kaçınılan) − ort',boot(b.g5-b.k0,b.t),b.groupby('pz').g5.agg(['size','mean']).round(2))
