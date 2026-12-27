"""Yeni karne taslağı (gölge). Girdi bolgeler.csv + saatlik veri. Tek ana ölçü: sinyal başı net % ve sahte seviyeyle fark (ATR).
Kural: 12 haftadan az ya da aralık sıfırı içeriyorsa 'karar için az veri'; tür/güç satırları yalnız bilgi."""
from c2_para import *
def satir(x,ad):
    g=x[x.gercek]; d=x[x.dol]; gd=d[d.gercek]
    if len(gd)<10: return f'{ad}: örnek az (emir {len(g)}, dolan {len(gd)})'
    f=O.ozet(d); hk='karar için az veri' if f['hafta']<12 or f['alt']<=0<=f['ust'] else 'sahteden iyi' if f['alt']>0 else 'sahteden kötü'
    return f"{ad}: emir {len(g)} · doldu {len(gd)} (%{100*g.dol.mean():.0f}) · kazanan %{100*(gd.yuzde>0).mean():.0f} · dolan başı net %{gd.yuzde.mean():+.2f} · emir başı %{g.yuzde.mean():+.2f} · sahteyle fark {f['fark']:+.2f} ATR [{f['alt']:+.2f}, {f['ust']:+.2f}] → {hk} ({f['hafta']} hafta)"
if __name__=='__main__':
    B=bolge(); X=calis(B,modlar=('kapanis',)); X['pz']=X.hisse.map(PZ)
    for pz in ('ABD','BIST'):
        b=B[B.pazar==pz]; print(f"\n# {pz} · bölge genişliği medyan %{(100*b.w/b.p).median():.1f} = {(b.w/b.A).median():.2f} ATR")
        for y,ad in ((1,'Destekte al'),(-1,'Dirençte sat, destekte geri al')):
            for k in KEN: print('  '+satir(X[(X.pz==pz)&(X.y==y)&(X.kenar==k)],f'{ad} · {k} kenar'))
