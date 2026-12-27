"""Geliştirme taraması (yalnız <2022)."""
import sys; from motor import *; from multiprocessing import Pool; import itertools
KR=['her+.5','her+1','her+1.5','her+2','rsi2<10','rsi2<5','rsi3<15','ibs<.2','dus3','dus4','z<-2','rsi2<10+.5','rsi2<10+1','ibs<.2+.5','ibs<.2+1','dus3+.5','dus3+1','z<-2+1']
GC=['e21','e34','kij','f38','f50','f62']; KM=['kirilim20','kirilim20v','kirilim55v']
CK=['ilkyukselen','EMA5ustu','EMA10ustu','hedef1A_5g','hedef1A_stop2A_10g','sure5g','EMA5_stop3A']
KU=[*itertools.product(KR,['yok','trend'],CK),*itertools.product(GC,['trend'],['ilkyukselen','EMA5ustu','hedef1A_stop2A_10g','hedef2A_stop2A_10g','sure5g']),*itertools.product(KM,['yok','trend'],['dip10_40g','sure20g','sure5g'])]
def hisse(g):
    L=liste(g)
    return sorted(np.random.default_rng(1).choice(L,150,replace=False)) if g=='SP' else L
def bir(a): return calis(a[0],a[1],KU,yap=a[2],gec=.02)
if __name__=='__main__':
    print('varyant',len(KU)); pd.set_option('display.width',250,'display.max_rows',500,'display.max_columns',30)
    ya=[None]
    with Pool(2) as p:
        for y in ya:
            for g in ['SP','BIST100','OYNAK']:
                X=pd.concat([x for x in p.map(bir,[(s,g,y) for s in hisse(g)],chunksize=4) if x is not None]); T=tablo(X,KU); T.to_csv(f'tara_{g}_{"y" if y else "g"}.csv',index=False)
                print('\n',g,'YAPAY' if y else 'GERCEK','hisse',X.s.nunique()); 
                if y: print(T[['net','rast','fark','t_fark']].describe().round(2)); print(T.groupby('giris').fark.mean().round(2).to_dict()); 
                else: print(T[T.n>=150].sort_values('t_fark',ascending=False).head(22).round(2).to_string())
