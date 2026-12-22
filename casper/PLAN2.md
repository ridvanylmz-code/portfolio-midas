# Casper 2. adım: sınama planı

Bu dosya, test çalıştırılmadan önce yazılıp commit edildi. Dip tanımı 1. adımdaki gibi sabit (N=50, 2 ATR, %23,6).

## Temel sistem (T0)
- Giriş: P1 üstünde kapanış. Pozisyon 4 porsiyon.
- İlk stop L1. Fiyat bar **kapanışıyla** stop altına inerse kalan porsiyonların tamamı o kapanıştan satılır.
- Yükselen dip: son stop dibinden yükselişin en az %23,6'sı kadar geri çekilme + önceki tepenin üstünde kapanış. Stop o dibe taşınır, asla aşağı inmez.
- 1.00'de (0,382 ölçeği) 1 porsiyon satılır, 3 porsiyon stopla taşınır.
- Masraf gidiş dönüş %0,2. Veri sonunda açık işlem son kapanıştan değerlenir ve sayılır.

## Seçenekler (T0'dan her seferinde tek değişiklik)
| Kod | Değişiklik |
|---|---|
| deger | Stop kapanışla değil, değince |
| buyuk_bolum | İlk kırılımda kalanın %75'i satılır; gerisi bir önceki yükselen dipte (yoksa D'de), ikinci kırılımda biter |
| hedefsiz | Hiç hedef satışı yok |
| kismi | 0.618, 0.786 ve 1.00'de birer porsiyon |
| ikinci_hedef | 1.00'de 1, 0,236 ölçeğinin 1.00'inde 1 porsiyon |
| hepsi_1.00 | 4 porsiyon da 1.00'de |
| hizli | 0.618'de 2, 1.00'de 2 porsiyon, stop değince (4h ve 1h için düşünüldü, hepsinde ölçülür) |
| ertesi_acilis | Giriş ve stop satışı bir sonraki barın açılışından (gerçekçilik denetimi) |
| N100 | Dip 100 bar |
| f_endeks | SPY / XU100 günlük kapanışı EMA89 üstünde |
| f_haftalik | Hissenin son tamamlanmış haftalık kapanışı haftalık EMA21 üstünde |
| f_ko2 | Girişte 1.00 hedefine kazanç/risk ≥ 2 |
| f_ucu | Üç filtre birden |

## Karar ölçüleri
- **Sistem:** günlükte T0'ın ortalama R'si, aynı hisse ve dönemde aynı ATR geometrisi ve aynı çıkış kurallarıyla rastgele girişten t ≥ 2 ile iyi olmalı; iki dönemde de fark pozitif olmalı.
- **Çıkış seçeneği:** aynı girişlerde T0'a göre eşli R farkı t ≥ 2 ve iki dönemde pozitif ise T0'ın yerini alır.
- **Filtre / N100:** geçen işlemler elenenlerden t ≥ 2 ile iyi ve iki dönemde de iyi ise alınır (her grupta n ≥ 30).
- Ana periyot günlük. Öteki periyotlar yalnız raporlanır.
- Al-tut: hisse başına tam pay, aynı tarihler; getiri, en büyük düşüş, piyasada kalma süresi.
- Bilanço kuralı sınanamaz: geçmiş bilanço tarihleri elimizde yok. Yalnız boşluk kaybının kuyruğu raporlanır.
