"""Haftalık cfg'lerle motoru o günkü veriyle yeniden çalıştırır; her çizgiyi türüyle kaydeder → cizgi.pkl"""
import sys,os,json,glob,importlib.util,re; from ort import *
sys.path.insert(0,K+'/motor'); os.chdir(K+'/motor')
json.dump({},open('ind.json','w')); import eng as E, struct_ as S, lib as L
HAM='/home/user/portfolio-midas/teknik/is/ham/'
def gun(k):
    d=O.yukle(AD[k],'d1',True).set_index('t')[['o','h','l','c','v']]; d.index.name='date'; return d
D={k:gun(k) for k in AD}
def tur(f,l):
    l=l.split(' ≈ ')[0]
    if f==1: return 'Düz %'+l.split('%')[-1]
    if f==2: return 'Uz '+l.split()[-1]
    if f==3: return ' '.join(l.split()[:2])
    if f==6: return l
    if f==7: return 'Boşluk' if 'boşluk' in l else 'Tepe/dip'
    return 'Hacim düğümü' if 'düğüm' in l else 'ÇVWAP'
B=bolge(); out=[]; uy=[]
for f in sorted(glob.glob('/home/user/portfolio-midas/teknik/cfg/*.py')):
    pz,ta=re.search(r'(abd|bist)_(\d+)',f).groups(); an=f'{ta[:4]}-{ta[4:6]}-{ta[6:]}'
    sp=importlib.util.spec_from_file_location('c'+ta+pz,f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    for k,cfg in m.CFG.items():
        b=B[(B.analiz==an)&(B.hisse==k)]
        if not len(b): print('bölge yok',an,k); continue
        r=b.r.iloc[0]; d=D[k][D[k].index<=b.ref.iloc[0]].iloc[-1500 if pz=='bist' else 0:].copy()
        if pz=='bist' and ta<'20261213': d['v']=0.
        c=d.c; A=L.atr(d).iloc[-1]; E.load=lambda s,_d=d:_d; e={str(n):L.ema(c,n).iloc[-1] for n in (21,34,89,144,233)}
        E.IND={k:dict(atr=A,E=e)}; st=[]
        for q in [q for q in L.zz(d.iloc[-260:],.12)[:-1]]+[q for q in L.zz(d.iloc[-45:],.05)[:-1] if q[1]>=d.index[-45]]: st.append((q[2],'tepe' if q[0]=='H' else 'dip'))
        for kk,dt,lo,hi in S.gaps(d): st+=[(lo,'boşluk alt'),(hi,'boşluk üst')]
        cfg=dict(cfg); cfg['struct']=st+[(p,x) for p,x in cfg['darvas']]
        if d.v.sum()==0: cfg['avwap']=[]
        try: _,cc,_,LL,_=E.build(k,cfg)
        except Exception as ex: print('HATA',an,k,repr(ex)); continue
        Z=E.zones_v2(LL,A,cc,'Bant'); b2=b[b.guc!='yok']
        uy.append((an,k,len(b2),sum(any(abs(z['lo']-x.alt)<.05*A and abs(z['hi']-x.ust)<.05*A for z in Z) for x in b2.itertuples()),sum(any(z['lo']<=x.ust and z['hi']>=x.alt for z in Z) for x in b2.itertuples())))
        for p,fam,l in LL:
            out.append((an,k,r,b.ref.iloc[0],p,fam,tur(fam,l),bool(((b.alt-.03*A<=p)&(b.ust+.03*A>=p)).any())))
X=pd.DataFrame(out,columns='analiz hisse r t p aile tur bolgede'.split()); X.to_pickle(K+'/cizgi.pkl')
u=pd.DataFrame(uy,columns=['an','k','n','ayni','ort']); print('kayıtlı bölge',u.n.sum(),'birebir (±0,05 ATR)',u.ayni.sum(),'örtüşen',u.ort.sum()); print(u.groupby('an')[['n','ayni','ort']].sum().T.to_string())
print(len(X),X.groupby(['aile','tur']).size().to_string())
