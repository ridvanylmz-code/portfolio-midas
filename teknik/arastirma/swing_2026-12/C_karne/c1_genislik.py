from ort import *
pd.set_option('display.width',200); B=bolge(); B['yz']=100*B.w/B.p; B['wa']=B.w/B.A
q=lambda x:pd.Series(dict(n=len(x),med=x.yz.median(),p90=x.yz.quantile(.9),atr_med=x.wa.median(),atr_p90=x.wa.quantile(.9),atr_yz=(100*x.A/x.p).median()))
for s in ('pazar','guc','hisse'): print(B.groupby(s)[['yz','wa','A','p']].apply(q).round(2),'\n')
print('dönem',B.groupby(B.ref>='2026-11-10')[['yz','wa','A','p']].apply(q).round(2))
R=[]; rng=np.random.default_rng(0)
for (k,r),z in B.groupby(['hisse','r']):
    z=z.sort_values('alt'); h=H[k]; g=G[k]; A=z.A.iloc[0]; p=z.p.iloc[0]; r2=min(r+5,len(g)-1); bos=np.maximum(0,z.alt.values[1:]-z.ust.values[:-1])
    for b in bos: R.append(('bosluk',k,r,100*b/p,b/A))
    su,di=z[z.rol=='destek'],z[z.rol=='direnç']
    if len(su) and len(di):
        x=di.alt.min()-su.ust.max(); R.append(('alan',k,r,100*x/p,x/A)); x=(di.alt.min()+di.ust[di.alt.idxmin()])/2-(su.ust.max()+su.alt[su.ust.idxmax()])/2; R.append(('alan_orta',k,r,100*x/p,x/A))
    kap=np.sum(z.ust.values-z.alt.values)/(z.ust.max()-z.alt.min()); R.append(('kaplama',k,r,100*kap,0))
    if r2>r:
        c=h.c.values[g.i0.values[r+1]:g.i1.values[r2]+1]; ic=lambda a,b:100*np.mean(((c[:,None]>=a)&(c[:,None]<=b)).any(1))
        R.append(('icinde',k,r,ic(z.alt.values,z.ust.values),0)); R.append(('icinde_sahte',k,r,np.mean([ic(z.alt.values+s*A,z.ust.values+s*A) for s in np.r_[np.linspace(-1,-.35,6),np.linspace(.35,1,6)]]),0))
        hh,ll=h.h.values[g.i0.values[r+1]:g.i1.values[r2]+1],h.l.values[g.i0.values[r+1]:g.i1.values[r2]+1]
        R.append(('haftalik_salinim',k,r,100*(hh.max()-ll.min())/p,(hh.max()-ll.min())/A))
R=pd.DataFrame(R,columns=['tur','hisse','r','yz','atr']); R['pazar']=R.hisse.map(PZ)
print(R.groupby(['tur','pazar'])[['yz','atr']].quantile([.25,.5,.75]).unstack().round(2)); print(R[R.tur=='icinde'].groupby('hisse').yz.mean().round(0).to_dict(),R[R.tur.str.startswith('icinde')].groupby('tur').yz.mean())
a=R[R.tur=='alan']; print('en yakın destek–direnç arası net alan <1 ATR oranı',(a.atr<1).mean(),' <%2',(a.yz<2).mean(),'örtüşen/boşluk<0,25ATR',(R[R.tur=='bosluk'].atr<.25).mean())
