import sys,re,requests,os; sys.path.insert(0,'/home/user/portfolio-midas/casper')
import pandas as pd, genis_veri as G
from concurrent.futures import ThreadPoolExecutor
U=pd.read_csv('/home/user/portfolio-midas/casper/genis_uyeler.csv')
A=[(p,s) for p,s,n in zip(U.pazar,U.sym,U.neden_disarida) if n=='' or 'önceki' in str(n) or pd.isna(n)]
t=requests.get('https://en.wikipedia.org/wiki/List_of_S%26P_400_companies',headers={'User-Agent':'research-script/1.0'},timeout=30).text
sp4=set(re.findall(r'>([A-Z]{1,5})</a>',t)); print('sp400',len(sp4))
B=[('BIST',x) for x in 'BIENY SASA SMRTG MIATK THYAO'.split()]+[('ABD',x) for x in 'RKLB CRWV SGML WYFI UAMY'.split()]
V='IONQ RGTI QBTS QUBT SOUN BBAI ACHR JOBY LUNR RDW ASTS PL BKSY SPIR OKLO SMR NNE LEU UUUU DNN UEC CCJ MP LAC ALB SQM PLL ABAT NB IREN CIFR WULF CLSK MARA RIOT HUT BTDR APLD CORZ NBIS HIVE BITF UPST AFRM SOFI HOOD LMND ROOT OPEN CVNA PLUG FCEL BLDP BE ENPH RUN SEDG ARRY NXT RIVN LCID NIO XPEV LI QS CHPT EOSE TEM RXRX CRSP BEAM NTLA HIMS SERV ENVX AEHR NVTS WOLF AI PATH S NET DKNG RBLX SNAP PINS U TTD MSTR GME AMC CELH TOST DUOL ROKU'.split()
V=[('ABD',x) for x in V if x not in sp4]; print('oynak',len(V))
E=[('ABD',x) for x in 'SPY QQQ IWM SMH LIT REMX UFO WGMI ^VIX'.split()]+[('BIST','XU100')]
L=list(dict.fromkeys(A+B+V+E)); pd.DataFrame(V).to_csv('/home/user/ar/oynak.csv',index=False,header=False)
for k,a in(('d1','1d'),('h1','60m')):
  with ThreadPoolExecutor(8) as ex: R=list(ex.map(lambda x:G.indir((*x,'/home/user/ar/'+k),a),L))
  print(k,sum(isinstance(x[1],int) for x in R),[x for x in R if isinstance(x[1],str) and x[1]!='var'][:30])
