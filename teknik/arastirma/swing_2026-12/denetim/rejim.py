"""Yöntem x dönem matrisi + hisseye özel yöntem kalıcılığı. Günlük, yalnız alış. Seçim <2022 (eski evren); sınav 2022+ ve YENI evren."""
from k1 import *
YON=['Dip limiti (kapanış-1ATR)','RSI2 geri çekilme','Bant dibi (20g dip) limiti','20g tepe kırılımı','EMA21 dokunuş limiti','Kijun26 dokunuş limiti','EMA20 trend takibi']
DON=['Yükseliş','Duraklama','Toplama','Toparlanma','Düşüş']
def ind(d):
    c,h,l,o=d.c,d.h,d.l,d.o; A=atr(d); S=c.rolling(200).mean(); E50=c.ewm(span=50,adjust=False).mean(); w=lambda x:x.ewm(alpha=1/14,adjust=False).mean()
    up=h.diff();dn=-l.diff(); p=100*w(up.where((up>dn)&(up>0),0))/A; m=100*w(dn.where((dn>up)&(dn>0),0))/A; adx=w((100*(p-m).abs()/(p+m)).fillna(0))
    dg=np.where((c>S)&(E50>S),np.where(adx>=20,0,1),np.where(c>E50,3,np.where((adx<20),2,4)))   # toplama: uzun ort. altında, yönsüz; düşüş: altında ve yönlü
    u=c.diff(); r2=100-100/(1+u.clip(lower=0).ewm(alpha=.5,adjust=False).mean()/(-u.clip(upper=0)).ewm(alpha=.5,adjust=False).mean())
    return dict(A=A.values,dg=dg,ib=((c-l)/(h-l).replace(0,np.nan)).values,r2=r2.values,L20=l.rolling(20).min().values,H20=h.rolling(20).max().values,E21=c.ewm(span=21,adjust=False).mean().values,E20=c.ewm(span=20,adjust=False).mean().values,KJ=((h.rolling(26).max()+l.rolling(26).min())/2).values,E5=c.ewm(span=5,adjust=False).mean().values,L10=l.rolling(10).min().values,adx=adx.values,p=p.values,m=m.values)
def cikis(y,I,o,h,l,c,f,g,r):
    """günlük; dolum günü yalnız kapanış kararı. 0,1: geri dönüş · 2,4,5: hedef 1.5ATR/stop 1.5ATR/10g · 3,6: trend çıkışı"""
    n=len(c);A=I['A'][r]
    if y in(0,1):
        for j in range(f,min(f+10,n-2)+1):
            if (c[j]>c[j-1] if y==0 else c[j]>I['E5'][j]): return j+1,o[j+1]
        j=min(f+10,n-2);return j+1,o[j+1]
    if y in(2,4,5):
        T,S=g+1.5*A,g-1.5*A
        if c[f]<=S: return f+1,o[f+1]
        for j in range(f+1,min(f+10,n-2)+1):
            if o[j]<=S or o[j]>=T: return j,o[j]
            if l[j]<=S: return j,S
            if h[j]>=T: return j,T
        return j,c[j]
    S=g-2*A
    for j in range(f,min(f+40,n-2)+1):
        if c[j]<S or (c[j]<I['L10'][j-1] if y==3 else c[j]<I['E20'][j]): return j+1,o[j+1]
    j=min(f+40,n-2);return j+1,o[j+1]
def tek(a):
    yol,gr=a; d=oku(yol); q=d.c.pct_change().abs()
    if (q>.75).any(): d=d.iloc[int(np.where(q>.75)[0][-1])+1:].reset_index(drop=True)
    if len(d)<300: return []
    I=ind(d); o,h,l,c=[d[k].values for k in 'ohlc']; n=len(c); A=I['A']; t=d.t.values; s=os.path.basename(yol)[:-4]; ok=(np.arange(n)>=200)&(A/c<.25)
    if yol.find('BIST')<0: ok&=((d.c*d.v).rolling(20).median().values>=2e6)
    ok&=(A/c>=.035); R=[]; rng=np.random.default_rng(n)
    E=[(ok&(I['ib']<.2),c-A),(ok&(I['r2']<10),None),(ok&(c>I['L20']+.2*A),I['L20']),(ok&(c>=np.roll(I['H20'],1)),None),(ok&(c>I['E21']+.1*A),I['E21']),(ok&(c>I['KJ']+.1*A),I['KJ']),(ok&(c>I['E20'])&(np.roll(c,1)<=np.roll(I['E20'],1))&(I['p']>I['m']),None)]
    for y,(sg,lv) in enumerate(E):
        son=-1
        for r in np.where(sg)[0]:
            if r<son or r>=n-3: continue
            f=r+1
            if lv is None: g=o[f]
            else:
                if l[f]>lv[r]-.02*A[r]: continue
                g=min(o[f],lv[r])
            e,x=cikis(y,I,o,h,l,c,f,g,r); son=e; R.append((gr,s,t[f],y,I['dg'][r],100*(x/g-1),1,e-f))
        for r in np.where(ok&(rng.random(n)<.12))[0]:
            if r<n-3: e,x=cikis(y,I,o,h,l,c,r+1,o[r+1],r); R.append((gr,s,t[r+1],y,I['dg'][r],100*(x/o[r+1]-1),0,e-r-1))
    return R
if __name__=='__main__':
    L=[(f'{K}/d1/{s}.csv',g) for g in('OYNAK','BIST100','ON') for s in liste(g)]+[(f'{K}/yeni/{f}','YENI') for f in sorted(os.listdir(f'{K}/yeni'))]
    with Pool(4) as p: X=pd.DataFrame(sum(p.map(tek,L,chunksize=6),[]),columns='g s t y d pct ger gun'.split())
    X['net']=X.pct-.3; X.to_pickle(f'{K}/denetim/rejim.pkl')
