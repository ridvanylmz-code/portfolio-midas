# v2.8 araştırması: bölgeler rastgeleyi geçiyor mu? (22.12.2026, gölge)

**Sonuç: Hayır, ve denenen hiçbir seviye türü de geçmiyor.** Bölge yöntemi değiştirilmedi. Bağlayıcı kurallar aynı.

## 1. Karne neden ABD'yi kötü gösteriyordu?

`puan.py` iki noktada eşit karşılaştırmıyor: dokunma barının dokunmadan önceki dip/tepesini tepki sayıyor; rastgele bölgeleri ±4 ATR'den çekiyor, oysa isabet uzaklıkla artıyor (0,5 ATR içinde %39, 3 ATR ötesinde %88).

| Pazar | puan.py farkı | iki hata düzeltilince | Komşu gün şansıyla (`karne_adil.py`) |
|---|---|---|---|
| ABD | −9 | −6 | −7 [−15, 0], n=126 |
| BIST | 0 | +1 | +2 [−6, +9], n=73 |

Hatalar ABD açığının yalnız ~3 puanını açıklar. Kalan açık 6 haftalık, birbirine bağlı veriye dayanır: "kötü" de "şansa eşit" de denemez, veri az. KRİTİK derecesi de şansı geçmiyor (ABD %43, şans %51).

## 2. Daha iyi seviye türü var mı? (`v28_tarama.py`)

22 seri, birkaç yıl; seçim < 2025-07, sınama sonrası. Her türün farkından, günleri karıştırılmış verideki farkı çıkarıldı.

- 23 türün hiçbiri iki dönemde de anlamlı artı vermedi. En iyiler: yuvarlak sayı +1,2 puan (z 1,5; 10 hisse), boşluk kenarı +1,6 (z 1,4; tüm seriler). 23 denemede bu kadarı şansla çıkar.
- Kesişim ≥ 4 aile: −1,8 (z −1,7). Aile sayısının artması isabeti artırmıyor.
- Test gücü: seviyelerin %10'u gerçek dönüş noktası olsaydı ~5 puan görünürdü. Az örnekli türlerde (52 hafta, 55 gün) ancak ~5 puan ve üstü yakalanır.

## 3. Bütün bilgiler birlikte (tür + trend, ivme, oynaklık, uzaklık)

Lojistik model ve karar ağaçları görmediği dönemde AUC 0,51–0,52 (0,50 = yazı tura). Seviye türleri uzaklığa ek bilgi getirmiyor.

## Yolda düzeltilen hatalar

- İlk şans tanımı (aynı gün, ±0,35 ATR) aynı dönüşü paylaşıyordu; geleceği bilen seviyeleri bile göremiyordu. Atıldı.
- Komşu gün şansı da geçmişten kurulan seviyelerde yanlı (kesişim −2, 52 hafta +4 puan). Bağımsız eleştiri turu buldu; karıştırılmış veriyle düzeltildi.

## Kontrol edilmeyen

- Taramadaki otomatik kesişim, elle seçilen pivotlu gerçek motorun (`eng.py`) zayıf bir vekilidir; motorun kendisi yalnız 6 haftalık kayıtla ölçüldü.
- İşlem getirisi (maliyet, porsiyon, stopla birlikte) ölçülmedi; bu yalnız "fiyat bölgede dönüyor mu" sorusudur.

## 08.01.2027 için öneri (karar Rıdvan'ın)

1. Resmi karneyi `karne_adil.py` ile değiştir.
2. KRİTİK/ÖNEMLİ derecesine göre porsiyon büyütme; bölgeyi emir için düzenli bir fiyat noktası say, dönüş tahmini sayma.
3. Sonraki araştırma bölge yeri değil, çıkış kuralları ve porsiyon boyu olsun.
