"""Portföy eğrisi: Donchian 20/10, gece taşıma, al-tut. python3 teknik/kod/v25_swing_portfoy.py"""
import sys; sys.path.insert(0,'teknik/kod')
import numpy as np, pandas as pd, glob, os
import v25_swing as s
M=0.001
V={os.path.basename(p).split('_')[0]: s.hazirla(p)[0] for p in sorted(glob.glob('teknik/is/test/*_1h.csv'))}
def egri(d, T):
    """Her bar sonunda sermaye (işlemde: hisseyle, dışında nakit). Günlük kapanışlara indir."""
    c=d.c.to_numpy(); eq=np.ones(len(d)); e=1.0; pos=False; j=0; T=sorted(T); gi=0; cur=None
    k=0
    for (a,fa,b,fb) in T:
        a,b=int(a),int(b)
        eq[k:a]=e; # nakit
        e_in=e*(1-M)
        if b>a: eq[a:b]=e_in*c[a:b]/fa
        e=e_in*fb/fa*(1-M); eq[b]=e; k=b+1
    eq[k:]=e
    return pd.Series(eq,index=d.t).groupby(d.gun.values).last()
def ozet(seri):
    r=seri.pct_change().dropna(); yil=len(seri)/252
    return dict(yillik=100*((seri.iloc[-1]/seri.iloc[0])**(1/yil)-1), mdd=100*(seri/seri.cummax()-1).min(), sharpe=r.mean()/r.std()*np.sqrt(252))
for pazar,H in (('ABD',['RKLB','CRWV','SGML','WYFI','UAMY']),('ABD-3 uzun',['RKLB','SGML','UAMY']),('BIST',['BIENY','SASA','SMRTG','MIATK','THYAO'])):
    E={'Donchian 20/10':[], 'Gece taşıma':[], 'Al-tut':[]}
    for h in H:
        d=V[h]
        E['Donchian 20/10'].append(egri(d,[t for t in s.SISTEMLER['Donchian 1s 20 bar kırılımı → 10 bar dibi'](d)]))
        E['Gece taşıma'].append(egri(d,s.gece(d)))
        E['Al-tut'].append(pd.Series(d.c.values/d.c.values[0],index=d.t).groupby(d.gun.values).last())
    print(f'== {pazar} (5 hisse eşit sermaye, ortak dönem, maliyet tek yön %0,10) ==')
    for ad,L in E.items():
        df=pd.concat(L,axis=1).dropna(); df=df/df.iloc[0]; port=df.mean(axis=1)
        b=int(len(port)*.6); o1,o2,o3=ozet(port),ozet(port.iloc[:b]),ozet(port.iloc[b:])
        print(f'{ad:15s} tüm: yıllık %{o1["yillik"]:6.1f} MDD %{o1["mdd"]:6.1f} Sharpe {o1["sharpe"]:.2f} | eğitim yıllık %{o2["yillik"]:6.1f} | test yıllık %{o3["yillik"]:6.1f} MDD %{o3["mdd"]:6.1f}  ({port.index[0]}→{port.index[-1]})')
