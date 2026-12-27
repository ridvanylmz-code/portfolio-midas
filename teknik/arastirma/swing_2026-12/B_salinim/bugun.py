"""ON: K1 emri bugün var mı, seviye ne? + 2022 sonrası emir/dolum oranı."""
from motor import *
o=[]
for s in ON:
    d=oku(s,True)
    if d is None: o.append((s,'veri<260')); continue
    G=gost(d); L=d.c-G.A; e=(G.ibs<.2)&G.yuk&(G.A/d.c<.25)&(np.arange(len(d))>=210)&(d.t>='2022'); f=e&(d.l.shift(-1)<=L-.02*G.A)
    i=len(d)-1; o.append((s,str(d.t[i])[:10],round(d.c[i],2),round(100*G.A[i]/d.c[i],1),bool(G.yuk[i]),round(G.ibs[i],2),bool(e[i]),round(L[i],2),int(e.sum()),round(100*f.sum()/max(1,e.sum()))))
print(pd.DataFrame(o,columns='s tarih kapanis ATR% trend IBS emir_var K1_limit emir_gunu dolum%'.split()).to_string())
