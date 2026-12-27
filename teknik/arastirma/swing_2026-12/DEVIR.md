# Devir: dar seviye ve swing araştırması (27.12.2026, bitti; ilk iki öneri 27.12.2026'da onaylandı ve kuruldu)
Amaç (Rıdvan): salınımlardan para kazanmak, yalnız spot alış; geniş bölge yerine tek fiyat; hisse ve döneme göre farklı yöntem kullanılabilir. Kural dondurma kaldırıldı. Bağlayıcı kurallar ve stop merdiveni DEĞİŞMEDİ.
## Sonuç (orkestra ayrı kodla yeniden hesapladı, bağımsız denetçi çürütmeye çalıştı: F_denetci/RAPOR.md)
1. Mevcut bölgeler ve tek tek çizgiler (Fib düzeltme, EMA, Ichimoku) kaydırılmış sahte çizgiden iyi değil. "En doğru çıkana yüksek puan" desteklenmiyor.
2. Tek aday "Dip limiti": kapanış>SMA200, EMA50>SMA200, ATR>=%4,5, IBS<0,20 -> ertesi gün limit = kapanış-1 ATR14; ilk yükselen kapanışın ertesi açılışında sat, azami 10 gün. 946 yeni hissede 2022+ işlem başı net +%0,37..+0,56, gün ağırlıklı +%0,40 (t 1,5). Gerçekçi portföy (20 yer, yalnız boş yer kadar emir) yılda ~%6,5, masraf %0,60 olursa ~%2.
3. Ön kayıtlı 5 testten 3'ü geçti (S1, S2, S4), 2'si kaldı (S1b yükseliş/duraklama ayrımı, S3 tek başına Fib uzatma). S4 (RSI2) gün ağırlıklı ortalamada zayıf (t 1,0).
4. Fib uzatmaya denk gelen dip limiti daha iyi (+1,4 puan t 2,3; denetçide +1,1 puan, t 1,7): ipucu, kanıt değil.
5. Dar stop zararlı: stopsuz +0,65, 0,15 ATR -0,12, 1 ATR +0,25, 3 ATR +0,62 (denetçi).
6. SMA200 altında alış yasağı kanıtlı değil, risk tercihi. Hisseye özel yöntem kalıcı değil. BIST'te kanıt yok.
## Kurulan
- Tek çizgi (`teknik/kod/cizgi.py`), yeni karne (`teknik/kod/karne_net.py`), dip limitinin parasız izlemesi (`teknik/dip_golge.py`, `dip-golge` dalı; süre sınırı yok, hüküm için en az 300 biten işlem).
## Karar bekleyen
- Gerçek alım başlarsa: ayrı cep ve 3 ATR stop, stop merdiveniyle çelişir; Rıdvan'a sorulmadan uygulanmaz.
Veri repoda yok: `indir.py`, `denetim/yeni_evren.py`, `denetim/son_evren.py` yeniden indirir.
