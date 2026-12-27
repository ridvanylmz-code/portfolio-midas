import sys,re,requests; sys.path.insert(0,'/home/user/portfolio-midas/casper'); sys.path.insert(0,'/home/user/ar')
import numpy as np,pandas as pd,genis_veri as G,ortak
from concurrent.futures import ThreadPoolExecutor
r=requests.post('https://scanner.tradingview.com/america/scan',headers=G.H,timeout=30,json={"filter":[{"left":"type","operation":"equal","right":"stock"},{"left":"exchange","operation":"in_range","right":["NASDAQ","NYSE"]},{"left":"market_cap_basic","operation":"egreater","right":3e8},{"left":"average_volume_30d_calc","operation":"greater","right":3e5}],"columns":["name","typespecs","market_cap_basic","industry"],"range":[0,4000]}).json()['data']
S=[x['d'][0] for x in r if 'common' in (x['d'][1] or []) and re.fullmatch('[A-Z]{1,5}',x['d'][0]) and x['d'][3] not in G.SEKTOR]
sp4=set(re.findall(r'>([A-Z]{1,5})</a>',requests.get('https://en.wikipedia.org/wiki/List_of_S%26P_400_companies',headers={'User-Agent':'research-script/1.0'},timeout=30).text))
eski={x[4:] for g in('ON','OYNAK','SP') for x in ortak.liste(g)}; S=sorted(set(S)-sp4-eski-{'BNY','IP'}); print('aday',len(S))
S=list(np.random.default_rng(20261227).permutation(S)[:450])
with ThreadPoolExecutor(12) as ex: R=list(ex.map(lambda s:G.indir(('ABD',s,'/home/user/ar/yeni'),'1d'),S))
print('indi',sum(isinstance(x[1],int) for x in R))
