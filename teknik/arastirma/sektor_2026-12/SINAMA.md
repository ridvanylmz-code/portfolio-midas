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

---

# Sonuç (27.12.2026): iki piyasada da KALDI

| | ABD (12/1999–12/2026) | BIST (6/2008–12/2026) |
|---|---|---|
| Kural: yıllık · Sharpe · en büyük düşüş | %5,6 · 0,46 · −%33 | %24,9 · 0,90 · −%47 |
| Endeks | %8,0 · 0,51 · −%55 | %20,5 · 0,83 · −%47 |
| Bütün sektörler eşit (masrafsız) | %8,8 · 0,56 · −%53 | %24,8 · 1,04 · −%46 |
| Şart 1: iki yarıda da endeksten iyi Sharpe | hayır (0,30/0,22 · 0,62/0,88) | evet (0,64/0,57 · 1,11/1,07) |
| Şart 2: rastgele sektörlerin %95'inden iyi | hayır (%40) | hayır (%54) |

- Hangi sektörün seçildiği rastgele seçimden ayırt edilemiyor. ABD'de düşüşün azalması sektör seçiminden değil, zayıf trendde nakitte durmaktan geliyor (aynı günlerde rastgele sektör tutan denemelerin medyan Sharpe'ı 0,48).
- 36 eşik denemesinde ABD Sharpe'ı 0,40–0,55, BIST 0,88–1,08; hiçbiri rastgele %95 çizgisini (0,62 / 1,09) geçmedi.
- Keşif (karar değildir): BIST'te ilk 3 − son 3 sektör farkı 13 haftada yaklaşık 4 puan (t +1,7 ve −1,9), ağırlığı ikinci yarıda. ABD'de fark yok.
- Kontrol (`kontrol.py`): ayrı yazılmış günlük pay simülasyonu ABD 0,45, BIST 0,97 Sharpe (yeniden dengelemesiz, BIST düşüşü −%66). Geleceği bilen sürüm 3,8 / 8,3: hesap sinyali görebiliyor.
- Sınır: 11 geniş sektör ve BIST alt sektör fiyat endeksleri. Temalar (siber güvenlik, uranyum…) geçmişi kısa olduğu için sınanmadı; sektör içi hisse seçimi sınanmadı. BIST endeksleri doğrudan alınamaz, temettü ve faiz hariçtir.

Karar: "al / çık" sektör kuralı yazılmaz; sıra ve trend uygulamada bilgi olarak kalır.
