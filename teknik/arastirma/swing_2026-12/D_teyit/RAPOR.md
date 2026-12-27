# D: Limit mi, dönüş teyidi mi; kâr nasıl alınmalı?

## Sonuç: seçilen 3 kuralın hiçbiri sınavı geçmedi
1. **Teyit beklemek limitten kanıtlanır biçimde iyi değil.** Geliştirmede en iyi görünen 4 saatlik sahte kırılım (+0,14%, t 1,9) sınavda −0,08% (t −0,8).
2. **Çıkış türü beklentiyi değiştirmiyor, yalnız dağılımı değiştiriyor.** Uzun taşıyan çıkışlar 2025 yükselişinde iyi, 2026 sınavında kötü çıktı. Piyasa akıntısı düşülünce 36 çıkışın hiçbiri tabandan t≥2 ile iyi değil.
3. **Dar stop gürültüyle patlıyor:** 0,15 ATR stop işlemlerin %88'inde değiyor, bunların %48'i 5. gün girişin üstünde. Yapay fiyatta aynı oran %46.
4. **Trend v2.6 ve Donchian 20/10 geniş evrende rastgele girişi geçmiyor** (sınav farkı +0,02% t 0,1 ve −0,03% t −0,1).
5. **Fib 1.00/1.272/1.618'de satmak, aynı uzaklıktaki sahte hedeften iyi değil. Casper girişi de rastgeleden ayrışmıyor.**

## Yöntem
Saatlik veri. Geliştirme 2025-01..2026-02, sınav 2026-03..2026-12 (42 hafta, tek çalıştırma, `dondurma.md`). ON 10, OYNAK 84, BIST100 87, SP 100 (sabit örnek). Gidiş-dönüş maliyet SP %0,10, diğerleri %0,30. Yaklaşık 85 varyant denendi. t: haftalık blok bootstrap (trendde 2 haftalık blok). Yapay fiyatta giriş farkları sıfıra yakın.

## 1. Giriş türleri (HEPSİ, geliştirme; hedef 1,5 / stop 1 ATR / 5 gün)
| Giriş | n | Net % | Kâr faktörü | Sahte çizgiye fark % (t) | Dolum |
|---|---|---|---|---|---|
| a) Limit | 29.100 | +0,30 | 1,12 | +0,02 (0,4) | %100 |
| b) 1s kapanış üstte | 23.885 | +0,32 | 1,14 | +0,08 (1,3) | %82 |
| c) Sahte kırılım 1s | 15.618 | +0,33 | 1,14 | +0,14 (1,9) | %54 |
| c) Sahte kırılım 4s | 14.464 | +0,35 | 1,15 | +0,14 (1,9) | %50 |
| d) RSI 30 dönüşü | 13.245 | +0,28 | 1,12 | +0,04 (0,7) | %46 |
| e) Çizgi − 0,15 ATR | 25.500 | +0,29 | 1,12 | −0,01 (−0,2) | %88 |
| Rastgele saat | 66.365 | +0,27 | 1,12 | – | – |

Teyit, limitte dolan sinyallerin %18–54'ünü kaçırıyor. Seviye bazında yalnız Fib %38,2 öne çıktı (limit t 2,4, 1s teyit t 2,8); 21 denemenin en iyilerinden, sınavda tutmadı.

## Sınav (HEPSİ)
| Kural | n | Net % | Kâr faktörü | Kıyasa fark | Karar |
|---|---|---|---|---|---|
| K1 sahte kırılım 4s | 19.430 | −0,39 | 0,86 | −0,08% (t −0,8) | Kaldı |
| K2 Fib %38,2 + 1s teyit | 5.345 | −0,62 | 0,78 | +0,10% (t 0,7) | Kaldı |
| K3 stop 1,5 + 3 ATR iz süren, 10 gün | 91.981 | −0,95 | 0,78 | tabana −0,40% (t −1,2); akıntısız −0,30% (t −0,9) | Kaldı |
| v2.6 (EMA20 çıkışı) | 3.385 | −0,19 | 0,91 | rastgeleye +0,02% (t 0,1) | Kaldı |
| Donchian 20/10 | 5.792 | −0,31 | 0,87 | rastgeleye −0,03% (t −0,1) | Kaldı |

v2.6 farkı gruplarda: OYNAK −0,12, BIST100 +0,22 (t 1,1), SP −0,23. ON'da +2,14 (t 1,8, n 121), ama kural bu 10 hissede bulunduğu için bağımsız kanıt değil.

## 2. Fib hedefi ve Casper (geliştirme; aday çıkmadığı için sınava girmedi)
| Sat | n | Sahte hedefe fark, ATR (t) |
|---|---|---|
| Uzatma 1.00 / 1.272 / 1.618 | 2.234 / 1.834 / 1.302 | 0,00 (0,0) / +0,04 (1,0) / −0,01 (−0,1) |
| Casper 1.00 / 1.618 | 549 / 98 | +0,02 (0,3) / −0,11 (−0,7) |

Casper girişi, 1.00 hedefli, en çok 10 gün: 1s −0,23% (t −1,2), 4s +0,28% (t 0,5). 1.00'e varış %34 / %22, rastgele girişte %35 / %21. 1.618'e varış %16 / %6.

## 3. Stop eğrisi (geliştirme, hedef 1,5 ATR, 5 gün)
| Stop ATR | Stop olan | Stop olup 5. gün girişin üstünde | Limit net % / KF | Akıntısız net % (üç giriş) |
|---|---|---|---|---|
| 0,15 | %88 | %48 | −0,10 / 0,89 | −0,23 |
| 0,3 | %78 | %43 | +0,02 / 1,02 | −0,24 |
| 0,5 | %67 | %35 | +0,09 / 1,05 | −0,27 |
| 0,75 | %55 | %26 | +0,16 / 1,07 | −0,27 |
| 1 | %44 | %19 | +0,18 / 1,07 | −0,26 |
| 1,5 | %27 | %11 | +0,27 / 1,10 | −0,27 |
| 2 | %16 | %6 | +0,33 / 1,12 | −0,26 |

- Akıntısız sütun düz: stop genişliği avantaj yaratmıyor; her satır yaklaşık maliyet kadar ekside. Ham artış daha uzun piyasada kalmaktan.
- Dar stopta maliyet riskin büyük payı: 0,15 ATR'de OYNAK %23, BIST100 %57; 1 ATR'de %3,5 ve %8,5 (medyan günlük ATR: ON %5,7, OYNAK %8,6, BIST100 %3,5, SP %2,4).
- "Bölge altı − 0,15 ATR" kuralında gerçek stop, giriş yerine göre 0,15 ATR ile bölge genişliği + 0,15 ATR arası. Dar tek çizgiye geçilirse aynı kural çok dar kalır.
- Diğer çıkışlar (limit giriş, net % / KF): 1 ATR hedef +0,06/1,03 · 3 ATR +0,34/1,13 · yarı + iz süren 10 gün +0,58/1,20 · chandelier 3 +1,18/1,33 · EMA20 1s −0,08/0,87 · 10 gün stopsuz +1,66/1,46. Giriş günü stop yok: +0,01 (fark yok).
- Sıralama gruplarda benzer (uzun taşıma önde), ama sınavda OYNAK, BIST100 ve ON'da tersine döndü.

## Şablon (kazandırdığı kanıtlı değil; düzen sağlar)
| Parça | Öneri | Dayanak |
|---|---|---|
| Giriş | Tek çizgiye limit; isteyen 1s kapanış teyidi | İkisi eşit. Teyit yalnız tercih |
| Stop | Girişten 1–1,5 ATR, 0,5'ten dar değil | Gürültü ve maliyet payı ölçüldü; kazanç artışı kanıtsız |
| Hedef | 1,5–2 ATR'de yarısı, kalan stop ya da süreyle | Yalnız düzen |
| Süre | 5–10 gün | Yalnız düzen; uzun taşıma piyasa yönüne bahistir |
| Boy | Stop genişlerse porsiyon aynı oranda küçülür | Aritmetik |

Bu, bağlayıcı stop merdivenini değiştirmez; stop satırı ancak yeni salınım işlemleri için gölge öneridir.

## Zayıf noktalar
- Sınav yalnız 42 hafta ve düşen/yatay bir dönem; girişte yaklaşık %0,2, trend ve çıkışta %0,5–0,7 altındaki avantaj görülemez. "Yok" değil, "gösterilemedi".
- Bugünkü üyeler kullanıldı (hayatta kalma yanlılığı); mutlak kazançlar iyimser, farklar daha az etkilenir.
- Akıntı düzeltmesi aynı pencerenin ortalama getirisini kullanır; ölçüm içindir, uygulanabilir kural değildir.
- Yapay fiyatta Casper 4s farkı sıfırdan saptı (−0,59%, t −1,4; bir satırda t −2,3); 4s Casper sayıları kaba okunmalı.
- BIST maliyeti tek yön %0,10 / %0,30 olursa net sonuç +0,10 / −0,30 puan kayar; sahte çizgiye farklar değişmez.
- ABD verisinde gece barı yok. SP'de 100 hisse örneklendi.

Çalıştırma: `python3 b1_giris.py`, `b2_casper.py`, `b3_cikis.py`, `b4_trend.py` (geliştirme), `sinav.py` (sınav, bir kez çalıştırıldı).
