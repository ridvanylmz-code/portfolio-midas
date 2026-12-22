# Casper 3. adım: BIST100 ve S&P 500'de son sınav

## Karar: GEÇMEDİ. Tarama kurulmamalı.

1. Casper 19.815 işlemde ortalama **+0,43R** kazandı. Yanlı olmayan rastgele girişler **+0,34 ile +0,41R** kazandı. Fark +0,02 ile +0,09R, t 0,5–1,2; kanıt eşiği 2.
2. Kazanç giriş sinyalinden değil, piyasanın yükselişinden, zararı kesip kârı taşıyan çıkıştan ve bugün ayakta olan hisseleri seçmiş olmaktan geliyor.
3. Hisse başına al-tutu S&P'de 483 hissenin 33'ünde, BIST'te 87 hissenin 16'sında geçti.

## Önemli: PLAN3'teki ölçüm hatası
PLAN3'teki beş koşulun **hepsi kâğıt üstünde sağlandı** (fark +0,19R, t 2,6). Ama o planda taban olarak girişin çevresindeki ±250 bar seçilmişti ve bu taban hatalı:

- Casper ancak yeni bir 50 bar dibinden sonra girer. Girişten **önceki** barlardan rastgele alım yapan, o düşüşü kesin yaşar. Taban haksız yere zayıflar.
- Hiç avantaj içermeyen yapay fiyatta bile bu taban Casper'ı +0,06R (t 5,4) "iyi" gösterdi. Yalnız önceki 250 bar alınınca +0,15R (t 12,3).
- Yapay fiyatta sıfır veren tabanlar geçerli sayıldı. 2. adımda kullanılan "yarı dönem" tabanı bunlardan biri.

| Taban | Yapay fiyatta fark (t) | Gerçekte rastgele R | Gerçekte fark (t) | Geçerli mi |
|---|---|---|---|---|
| ±250 bar (PLAN3) | +0,06 (5,4) | 0,23 | +0,19 (2,6) | Hayır, yanlı |
| Sonraki 250 bar | −0,02 (−1,2) | 0,34 | +0,08 (1,2) | Evet |
| Sonraki 20 bar | −0,01 (−0,9) | 0,41 | +0,02 (0,5) | Evet |
| Yarı dönem (2. adımdaki) | 0,00 (0,3) | 0,34 | +0,09 (1,1) | Evet |
| Bütün geçmiş | −0,01 (−0,5) | 0,37 | +0,06 (0,7) | Evet |

Taban sonuç görüldükten sonra düzeltildi; bunun açıkça bilinmesi gerekir. Düzeltmenin gerekçesi gerçek sonuç değil, yapay fiyat testidir. PLAN3'ün 1. koşulu (t ≥ 2) geçerli tabanların hiçbirinde sağlanmıyor.

## Kırılım (geçerli tabanlar)
| Grup | İşlem | Casper R | Sonraki 250 bar: fark (t) | Yarı dönem: fark (t) |
|---|---|---|---|---|
| Hepsi | 19.815 | 0,43 | +0,08 (1,2) | +0,09 (1,1) |
| BIST100 | 2.419 | 1,27 | +0,44 (1,9) | +0,38 (1,5) |
| S&P 500 | 17.396 | 0,31 | +0,03 (0,5) | +0,05 (0,6) |
| 2019 öncesi | 9.436 | 0,40 | −0,01 (−0,1) | +0,04 (0,4) |
| 2019 sonrası | 10.379 | 0,46 | +0,17 (1,8) | +0,13 (1,3) |

- **BIST'te bir iz var** ama eşiğin altında. En çok BIST'te yanıltıcı olabilir: bugünkü BIST100 listesi geçmişte çok yükselmiş hisselerden oluşuyor. Sonraki 20 bara göre fark +0,22R (t 1,4): dipten sonraki haftalarda rastgele bir gün almak da benzer sonuç veriyor.
- S&P'de yalnız endeks üyesiyken: 14.067 işlem, 0,25R, yarı dönem tabanına göre +0,04R (t 0,5).
- 1.00'e L1'den önce ulaşma: Casper %40,5. ±250 taban %37,6 (yanlı taban, t 1,7).
- Medyan işlem −0,33R, kazanan %42. En iyi %1 çıkınca ortalama 0,22R.
- "Stop değince": 0,27R, kapanışla stoptan (0,43R) kötü. 2. adımdaki küçük üstünlük burada tersine döndü.

## Al-tut (hisse başına medyan, en uzun kesintisiz veri)
| Pazar | Casper yıllık | Al-tut yıllık | Casper en büyük düşüş | Al-tut en büyük düşüş | Piyasada |
|---|---|---|---|---|---|
| S&P 500 (483) | %2,7 | %11,5 | −%40 | −%55 | %36 |
| BIST100 (87) | %9,5 | %23,5 | −%42 | −%63 | %38 |

Temettü dahil değil (al-tutun aleyhine). BIST TL cinsinden, enflasyondan arındırılmamış.

## Veri
- Üyeler: TradingView tarayıcısı (100 + 503), 22.12.2026. Banka/alkol (26) ve önceki testte kullanılan 2 hisse çıkarıldı: 575 hisse indirildi, yeterli verisi olan 570'i kullanıldı.
- Yahoo günlük, 2010'dan 21.12.2026'ya. THYAO, SASA, RKLB, CRWV'de eldeki veriyle medyan fark %0,04'ün altında.
- Düzeltme hatası şüphesiyle bölünen: 16 BIST, 1 ABD hissesi. Ayrıntı `genis_veri_kalitesi.csv`.

## Sınırlar
- Güncel üyeler kullanıldı: iflas eden ve endeksten düşenler yok. Mutlak R'ler olduğundan iyi görünür.
- Bu testin gücüyle yaklaşık 0,2R'den küçük bir avantaj görülemez. Varsa bile kayma ve uğraşa değecek boyutta olduğu gösterilemedi.
- Yalnız günlük. Haftalık, 4h ve 1h geniş evrende sınanmadı.
- Çıkış, dip ve filtre ayarları burada **aranmadı**. Bu veride yeniden ayar yapmak sınavı geçersiz kılar.

## Çalıştırma
```bash
python3 casper/genis_veri.py <veri klasörü>
```
```bash
python3 casper/genis_test.py <veri klasörü>
```
```bash
python3 casper/genis_taban_kontrol.py <veri klasörü>
```
Ham fiyat repoya konmadı.
