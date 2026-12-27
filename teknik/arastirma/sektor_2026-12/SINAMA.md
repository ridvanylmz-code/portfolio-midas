# Sektör kuralı sınaması — ön kayıt (27.12.2026, veri çekilmeden yazıldı)

Soru: "Güçlü sektörde ol, zayıflayınca çık" kuralı masraf sonrası endeksi ve şansı geçiyor mu? ABD ve BIST ayrı değerlendirilir.

## Kural (tek sürüm; sonuç görülünce değişmez)
- **Güç:** sektörün getirisi − endeks getirisi; 63, 126 ve 252 işlem günü, eşit ağırlıklı ortalama.
- **Trend:** uygulamadaki 0–7 puan (`market.py trend_points` koşulları: EMA20, EMA50, SMA50, SMA200, haftalık EMA20 ve SMA50).
- **Al:** güç sırası ilk 3 ve trend ≥ 5. **Çık:** sıra > 6 ya da trend < 3. En fazla 3 sektör, yuva başına 1/3.
- Karar haftanın son kapanışında, işlem **bir sonraki işlem gününün kapanışında**. Masraf işlem tutarının %0,30'u (alışta ve satışta ayrı ayrı).
- Boş yuva nakittir, faizi 0 sayılır (kurala karşı temkinli).

## Veri
- ABD: 11 SPDR sektör fonu, temettü dahil; kıyas SPY. XLRE ve XLC kendi 252 günlük geçmişi oluşunca katılır.
- BIST: Borsa İstanbul alt sektör fiyat endeksleri; kıyas XU100. XBANK hariç (banka alınmıyor); üst gruplar (XUSIN, XUMAL, XUHIZ) hariç, çünkü alt sektörleri iki kez sayar.

## Geçme şartı (hepsi birden)
1. Sharpe (haftalık getiri, faiz 0) endeksten yüksek: örneklemin **ilk yarısında ve ikinci yarısında ayrı ayrı**.
2. Rastgele kıyas: aynı günlerde aynı sayıda yuva dolu, sektörler rastgele seçilmiş 2.000 denemenin tüm dönemde en az **%95**'inden yüksek Sharpe.

## Yalnız bilgi (karar değiştirmez)
Boş yuva endekste sürümü · eşik duyarlılığı · en büyük düşüş · yıllık getiri · işlem sayısı · en son 5 yıl · bankasız ABD (XLF hariç).

Sonuç geçse de bağlayıcı kural kendiliğinden değişmez; Rıdvan karar verir.
