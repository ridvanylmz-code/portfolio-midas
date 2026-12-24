import pandas as pd,numpy as np
d=pd.read_pickle('/tmp/claude-0/s/763525766974/scratchpad/v3_sinyal.pkl')
d['R']=np.where(d.tf.isin(['1D','1W']),d.R_ust,d.R_kendi)
d['z']=pd.to_datetime(d.zaman)
d['pct']=(d.P1/d.D-1)*100
print(d.groupby('tf').ralli.describe(percentiles=[.1,.25,.5,.75,.9]).round(2))
def tq(x):
    k=x.groupby(x.z.dt.to_period('Q' if (x.z.max()-x.z.min()).days>1500 else 'M')).R.agg(['sum','count']); n=len(x);m=x.R.mean()
    u=k['sum']-m*k['count'];g=len(k); return m/np.sqrt((u**2).sum()*g/(g-1))*n
for tf in['1W','1D','4h','1h']:
    x=d[(d.tf==tf)&d.R.notna()]
    for a,b in[(0,99),(2,3),(3,4),(4,6),(6,99),(4,99)]:
        y=x[(x.ralli>=a)&(x.ralli<b)]
        mid=x.z.median(); 
        print(tf,f'{a}-{b}',len(y),f'%{100*len(y)/len(x):.0f}','ort',round(y.R.mean(),2),'t',round(tq(y),1),'kazanma',round((y.R>0).mean(),2),'| ilk yarı',round(y[y.z<=mid].R.mean(),2),'son',round(y[y.z>mid].R.mean(),2),'ABD',round(y[y.pazar=='ABD'].R.mean(),2),'BIST',round(y[y.pazar!='ABD'].R.mean(),2),'medyan',round(y.R.median(),2))
