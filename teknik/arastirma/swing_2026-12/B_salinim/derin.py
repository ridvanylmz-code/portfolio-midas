"""Seçilen adayların geliştirme dönemi derinliği: rejim, stop, oynaklık, yıl, portföy (yalnız <2022)."""
import motor; from portfoy import *; from tara import hisse; from multiprocessing import Pool
S3=[('ibs<.2+1','trend','ilkyukselen'),('rsi2<10+1','trend','EMA5ustu'),('ibs<.2+.5','trend','ilkyukselen')]
motor.FIL.update({'t+r':FIL['trend+rejim'],'t-r':lambda G,R:G.yuk.values.astype(bool)&~R.up.values,'t+vk':lambda G,R:G.yuk.values.astype(bool)&(R.vix<20).values,'t+vo':lambda G,R:G.yuk.values.astype(bool)&(R.vix>=20).values&(R.vix<30).values,'t+vy':lambda G,R:G.yuk.values.astype(bool)&(R.vix>=30).values})
motor.CIK.update({'iy_stop1.5':(1,10,0,1.5),'iy_stop3':(1,10,0,3),'e5_stop1.5':(2,10,0,1.5),'iy_h1':(1,10,1,0)})
KU=S3+[(a,f,c) for a,_,c in S3 for f in ['dususte','t+r','t-r','t+vk','t+vo','t+vy']]+[(a,'trend',c) for a,_,_ in S3 for c in ['iy_stop1.5','iy_stop3','e5_stop1.5','iy_h1','EMA5ustu','ilkyukselen']]
def bir(a): return calis(a[0],a[1],KU,gec=.02)
if __name__=='__main__':
    pd.set_option('display.width',250,'display.max_rows',500)
    with Pool(2) as p:
        for g in ['SP','BIST100','OYNAK','ON']:
            H=hisse(g); X=pd.concat([x for x in p.map(bir,[(s,g) for s in H]) if x is not None]); T=tablo(X,KU).round(2); print('\n',g); print(T.to_string() if g!='ON' else T.head(3).to_string())
            if g=='ON': continue
            Y=X[X.k<3]; Y=Y.assign(fark=Y.net-Y.rast,ob=pd.cut(Y.atrp,[0,2,3,4.5,7,25]),yil=Y.t.dt.year)
            print(Y.groupby(['k','ob'],observed=True).agg(n=('net','size'),net=('net','mean'),fark=('fark','mean')).round(2).unstack(0).to_string()); print(Y.pivot_table(index='yil',columns='k',values='net',aggfunc=['size','mean']).round(2).to_string())
            C=fiyatlar(H,g,False)
            for k in range(3):
                x=X[X.k==k]
                for N,b in ((5,None),(10,None),(10,.5)): print(KU[k],N,b,{a:round(float(v),2) for a,v in rapor(x,C,g,N,b,3).items()})
            print('al-tut',np.round(olc(altut(C,X.t.min())),2))
