# Çıkış kuralı sınaması — ön kayıt (28.12.2026, veri çekilmeden yazıldı)

Soru: Stop merdiveni (1s / 4s / haftalık) masraf sonrası işe yarıyor mu, daha iyi bir çıkış kuralı var mı? ABD ve BIST ayrı değerlendirilir. Bağlayıcı kural bu çalışmayla değişmez.

## Evren (bugünkü ölçütle, sonuç görülmeden)
- **ABD:** TradingView taraması: ABD hisse senedi (adi hisse), piyasa değeri ≥ 300 mn $, 30 günlük ortalama ciro ≥ 20 mn $, 14 günlük ATR / fiyat ≥ %4; ciroya göre ilk 250 + Rıdvan'ın 5 hissesi (RKLB, CRWV, SGML, WYFI, UAMY).
- **BIST:** ciroya göre ilk 150 hisse + BIENY, SASA, SMRTG, MIATK, THYAO.
- Bilinen kusur: yalnız bugün yaşayan hisseler var (hayatta kalma yanlılığı). Batan hisseler olmadığı için stoplar olduğundan **kötü**, al-tut olduğundan **iyi** görünür. Rastgele çıkış kıyası aynı evreni kullandığından bu yanlılığı azaltır, gidermez.

## Kurallar (çizgiler `merdiven.py` VARSAYILAN; hisseye özel SECIM ayrı bilgi)
Pay = o an elde tutulan oran. Karar bar kapanışında, işlem **bir sonraki barın açılışında**. Kapanış çizgi üstüne dönünce pay geri alınır. Masraf tek yön %0,15 (duyarlılık %0,30). Nakit faizi 0 (duyarlılık: BIST yıllık %25, ABD %4).
| Kod | Kural |
|---|---|
| **M** | Merdiven: 4s dip kırılımı n10 altı → ¼ · haftalık EMA10 altı → 0 |
| **M1** | M + 1s EMA89 altı → ½ (yalnız 1 saatlik verinin olduğu yıllar) |
| K1 | Yalnız haftalık EMA10 → 0 |
| K2 | Yalnız 4s dip kırılımı n10 → ¼ |
| A1 | Haftalık EMA40 → 0 |
| A2 | Günlük Chandelier 22·3 → 0 |
| A3 | Günlük Chandelier 22·5 → 0 |
| A4 | Günlük SMA200 → 0 |
| A5 | Haftalık EMA10 → ½ (yarım satış) |
| A6 | En yüksek kapanıştan −%25 → 0; 50 günün en yüksek kapanışıyla geri |
| A7 | Haftalık EMA10 altında **iki** kapanış üst üste → 0 |
| A8 | Haftalık EMA10 → 0, yalnız endeks (SPY / XU100) 200 günlük ortalamasının altındayken |

## Ölçüm
Hisseler eşit ağırlık, günlük getiri; çizgiler oluştuktan sonra (hisse başına ilk 250 gün hariç; 1 saatlik için ilk 200 bar).
- **Geliştirme:** 31.12.2021'e kadar. **Sınav:** 01.01.2022 ve sonrası. K1–A8 içinden piyasa başına **bir** alternatif, yalnız geliştirme döneminde rastgele yüzdeliğine (eşitlikte Sharpe'a) göre seçilir; sınava o girer. Diğerlerinin sınav sonucu yalnız bilgidir.
- M ve M1 ayarlanmadığı için doğrudan sınanır. M1 saatlik dönemin iki yarısında ayrı bakılır.
- **Rastgele çıkış:** payların zaman çizgisi bütün hisselerde **aynı** miktarda dairesel kaydırılır (2.000 kez, en az 20 gün): dışarıda geçen süre, işlem sayısı ve hisselerin birlikte çıkması aynı, zaman yanlış.
- **Sabit pay:** kuralın ortalama payı kadar hisseyi hiç satmadan tutmak ("az al, hiç satma").

## Geçme şartı (sınav döneminde, masraf sonrası, hepsi birden)
1. Sharpe (günlük, faiz 0) al-tuttan yüksek; geliştirme döneminde de öyle (M1: iki yarıda da).
2. Sharpe rastgele çıkışların en az **%97,5**'inden yüksek (iki aday sınandığı için).
3. En büyük düşüş, aynı ortalama paydaki sabit payın düşüşünden en az **dörtte bir** küçük.

## Yalnız bilgi
Sinyal sonrası 4 ve 8 haftalık getiri (evren ortalamasına göre) · 5 hisselik rastgele portföylerde sonuç · Rıdvan'ın 10 hissesinde SECIM ile VARSAYILAN farkı, seçimin yapıldığı dönem dışında · masraf ve faiz duyarlılığı · yapay (karıştırılmış) fiyatta sıfır denetimi.
