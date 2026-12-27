from rejim import *
X=pd.read_pickle(f'{K}/denetim/rejim.pkl'); X=X[X.t>='2012']; X['yl']=X.t.dt.year
R=X[X.ger==0].groupby(['g','y','d','yl']).net.mean().rename('ras'); G=X[X.ger==1].join(R,on=['g','y','d','yl']); G['f']=G.net-G.ras; G=G.dropna(subset=['f'])
eski=G.g!='YENI'; D=dict(secim=G[eski&(G.t<'2022')],sinav=G[eski&(G.t>='2022')],yeni=G[~eski])
rows=[]
for d in range(5):
    for y in range(7):
        r=[DON[d],YON[y]]
        for k,v in D.items():
            v=v[(v.d==d)&(v.y==y)]; r+=[len(v),v.net.mean(),v.f.mean(),v.f.mean()/bt(v,v.f) if len(v)>30 else np.nan]
        rows.append(r)
T=pd.DataFrame(rows,columns=['dönem','yöntem']+[f'{a}_{b}' for a in D for b in('n','net','fark','t')]); pd.set_option('display.width',250); print(T.round(2).to_string(index=False))
print('\nHİSSEYE ÖZEL YÖNTEM: hissenin <2022 en iyi yöntemi 2022+ da en iyi mi? (fark, yöntem başı >=8 işlem)')
P=G.assign(h=np.where(G.t<'2022',0,1)).groupby(['g','s','y','h']).f.agg(['mean','size']).unstack('h'); P=P[(P['size'].min(axis=1)>=8)&P['size'].notna().all(axis=1)]['mean']; P.columns=['a','b']; P['a']-=P.groupby(['g','y']).a.transform('mean'); bb=P.b-P.groupby(['g','y']).b.transform('mean')
for g in P.index.get_level_values(0).unique():
    q=P.loc[g]; b=bb.loc[g]; en=q.a.groupby(level=0).idxmax(); print(g,'hisse',len(en),'korelasyon',round(q.a.corr(b,method='spearman'),3),'| hissenin geçmişte en iyisi sonraki dönem ort. üstü fark',round(b.loc[en].mean(),2),'| en kötüsü',round(b.loc[q.a.groupby(level=0).idxmin()].mean(),2))
print('\nBUGÜNKÜ DÖNEM (10 hisse)')
for s in ON:
    d=oku(f'{K}/d1/{s}.csv'); I=ind(d); print(s,d.t.iloc[-1].date(),round(d.c.iloc[-1],2),'gün',len(d),DON[I['dg'][-1]] if len(d)>=200 else 'geçmiş yetersiz','ADX',round(I['adx'][-1]),'ATR%',round(100*I['A'][-1]/d.c.iloc[-1],1))
