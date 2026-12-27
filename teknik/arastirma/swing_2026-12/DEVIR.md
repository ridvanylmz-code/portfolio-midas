# Devir: dar seviye ve swing araştırması (27.12.2026, sürüyor)
Amaç (Rıdvan): salınımlardan para kazanmak, yalnız spot alış; geniş bölge yerine tek fiyat; hisse ve döneme göre farklı yöntem kullanılabilir. Kural dondurma kaldırıldı. Sunumdan önce ayrı bir Opus ajanı sıfırdan denetleyecek.
Sonuçlar (hepsi orkestra tarafından ayrı kodla yeniden hesaplandı; `denetim/`):
- Mevcut bölgeler kaydırılmış sahte bölgeden iyi değil; "en doğru çıkana yüksek puan" desteklenmiyor (C_karne).
- Tek çizgi türleri (Fib düzeltme, EMA, Ichimoku) tek başına avantajsız (A_seviye). Teyit beklemek ve 0,15 ATR stop işe yaramıyor (D_teyit).
- Ön kayıtlı son sınav, 946 yeni hisse (denetim/SON_SINAV.md, son.log): dip limiti GEÇTİ (net +0,68, t 4,4; 2022+ net +0,37), Fib uzatmaya denk gelen dip limiti GEÇTİ (+2,00'a karşı +0,61, t 2,3, n 190), toparlanmada RSI2 GEÇTİ (net +0,47, t 2,8). Yükseliş/duraklama ayrımı ve tek başına Fib uzatma GEÇEMEDİ.
- Hisseye özel yöntem seçimi kalıcı değil.
Kalan: iki kuralın birlikte portföy sonucu, bugünkü emir taraması, taslak öneri, bağımsız Opus denetimi, sunum. Bağlayıcı kurallar değişmedi.
Veri repoda yok: `indir.py`, `denetim/yeni_evren.py`, `denetim/son_evren.py` yeniden indirir (yollar /home/user/ar'a göre).
