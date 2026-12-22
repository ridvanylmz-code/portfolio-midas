# Casper 2. adım: tüm sistemin testi

Kurallar ve karar ölçüleri testten önce `PLAN2.md`'ye yazılıp commit edildi. Yalnız araştırma.

## Sonuç
1. **Sistem günlükte sınavı geçemedi.** Ortalama +0,44R kazandı, ama aynı stop ve çıkış kurallarıyla rastgele giriş +0,80R kazandı. Fark −0,36R (t −1,2).
2. **Kazanç iki işleme bağlı.** 98 günlük işlemin en iyi ikisi çıkınca ortalama 0,02R kalıyor.
3. **Al-tutu 10 hissenin 4'ünde geçti.** O dördünde al-tut da sistem de zarar etti; sistem yalnız daha az kaybetti.
4. **Kesin "işe yaramaz" da denemez.** 98 işlem ve bu oynaklıkla ancak yaklaşık 0,6R ve üstü fark görülebilir.

## T0: temel sistem
| Periyot | İşlem | Ort. R | Medyan R | Kazanan | Rastgele giriş R | Fark t | En iyi 2 işlem hariç R |
|---|---|---|---|---|---|---|---|
| 1W | 13 | 0,51 | −1,02 | %31 | 0,33 | 0,2 | −0,75 |
| **1D** | 98 | 0,44 | −0,40 | %39 | 0,80 | **−1,2** | 0,02 |
| 4h (BIST) | 173 | 0,88 | −0,59 | %35 | 1,35 | −1,1 | 0,57 |
| 1h | 645 | 0,19 | −0,80 | %33 | −0,02 | 2,0 | 0,12 |

- 1D dönemleri: ilk %60 0,56R / rastgele 1,81R (t −3,1); son %40 0,32R / −0,29R (t 1,6). İşaret değişiyor.
- **1h'de t 2,0 bir iz**, iki dönemde de artı (t 1,4 ve 1,3). Ana ölçü değildi, dört periyottan biri; en iyi %3 işlem çıkınca ortalama −0,17R. Aday, kanıt değil.
- Getirinin kaynağı uzun taşınan az sayıda işlem: günlükte hiç yükselen dip oluşmayan 35 işlem ortalama −1,14R, 3 ve üstü oluşan 17 işlem ortalama yaklaşık +4,6R.

## Seçenekler (günlük, T0'a göre fark)
| Seçenek | R farkı | t | İki dönemde artı | Karar |
|---|---|---|---|---|
| Stop değince (kapanış yerine) | +0,13 | 2,4 | evet | Plana göre geçti, **zayıf** (aşağıda) |
| Büyük bölüm (%75), kalan önceki dipte | +0,24 | 1,2 | evet | geçmedi |
| Hiç hedef satışı yok | +0,05 | 0,5 | hayır | geçmedi |
| 0.618 + 0.786 + 1.00 kısmi | −0,19 | −0,9 | hayır | geçmedi |
| 1.00 + ikinci hedef (4,24 kat) | −0,07 | −0,8 | hayır | geçmedi |
| Hepsi 1.00'de | −0,14 | −0,5 | hayır | geçmedi |
| Hızlı (0.618'de 2, 1.00'de 2) | −0,26 | −0,8 | hayır | geçmedi |
| 100 barlık dip (geçen − elenen) | +0,07 | 0,1 | hayır | geçmedi |
| Endeks EMA89 üstünde (geçen − elenen) | −1,25 | −1,1 | hayır | geçmedi |
| Haftalık yön EMA21 üstünde (n=20) | +0,36 | 0,4 | hayır | örnek az |
| Kazanç/risk ≥ 2 | +0,63 | 0,9 | evet | geçmedi |
| Üç filtre birden (n=11) | +1,46 | 1,1 | hayır | örnek az |

- **Stop değince:** 12 karşılaştırmadan biri; 1W, 4h ve 1h'de ters yönde. Bununla da sistem rastgele girişi geçmiyor (−0,03R, t −0,1).
- **Erken satış:** hızlı ve kısmi satış 1h'de T0'dan kötü (t −3,0 ve −3,0), 4h'de de kötü (t −1,9 ve −2,0). "Kısa periyotta daha hızlı kâr al" fikri desteklenmedi.
- Girişi ve stopu ertesi açılıştan yapmak sonucu değiştirmiyor.

## Al-tut (hisse başına tam pay, aynı tarihler)
| Periyot | Sistemin geçtiği | Medyan yıllık: sistem / al-tut | Medyan en büyük düşüş | Piyasada |
|---|---|---|---|---|
| 1W | 5/10 | −%3 / −%13 | −%26 / −%79 | %7 |
| 1D | 4/10 | −%2 / +%23 | −%48 / −%86 | %23 |
| 4h | 1/5 | +%4 / +%35 | −%55 / −%86 | %41 |
| 1h | 6/10 | −%1 / −%20 | −%62 / −%83 | %41 |

Sistem düşüşü azaltıyor, ama bunun başlıca nedeni zamanın çoğunda nakitte durması. BIST getirileri TL ve enflasyondan arındırılmamış.

## Boşluk riski
Planlanan 1R'den çok kaybedilenler: günlükte en kötü −1,67R, 1h'de −5,1R; 1h işlemlerin %8'i −1,5R'den kötü. Bilanço kuralı sınanamadı: geçmiş bilanço tarihleri yok.

## Doğrulama
- `test_sistem.py`: elle hesaplanmış örnekler; çıkış barında kesilen seride aynı sonuç; endeks ve haftalık filtre geleceği görmüyor; sürüklenmesiz yapay fiyatta bütün çıkışlar sıfır avantaj.
- Motordan bağımsız elle takip: RKLB 24.04.2025 (giriş 21,88, stop 18,21, 7 yükselen dip, 17.11.2025'te 43,31 çıkış, +5,07R) ve UAMY 28.02.2022 (+0,02R) birebir.

## Sınırlar
- 10 hisse kullanıcının seçimi. Rastgele taban da aynı hisselerden olduğu için karşılaştırma adil, mutlak getiri değil.
- R dağılımı çok çarpık; ortalama birkaç işlemden etkilenir, kümeli t bunu tam yakalamaz.
- Oranlar tek tek denendi, birleşimleri aranmadı (bilerek).
- BIST tavan/taban kilidinde satamama ve gerçek fiyat kayması modellenmedi.

```bash
python3 casper/sistem_test.py --saatlik ../Veri-Dosyasi/ohlcv_1h --teknik <teknik-data klasörü>
```
Dosyalar: `sistem_sonuclar.csv` · `sistem_karsilastirma.csv` · `sistem_altut.csv` · `sistem_islemler.csv`.
