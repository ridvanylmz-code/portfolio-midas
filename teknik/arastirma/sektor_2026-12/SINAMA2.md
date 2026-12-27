# Sektör alternatifi — ön kayıt 2 (27.12.2026, French verisi çekilmeden yazıldı)

İlk sınama (SINAMA.md) "en güçlü 3 sektörü seç" kuralını eledi. Orada görülen: ABD'de işe yarayan kısım seçim değil, zayıf trendde kenarda durmaktı.
Yeni soru: **zayıf sektörden uzak durmak** (A) ya da literatürdeki **12 aylık momentum** (B) masraf sonrası işe yarıyor mu?

## Kurallar (ay sonu kapanışıyla karar, bir sonraki işlem gününün kapanışında işlem, masraf %0,30)
- **A · Trend süzgeci:** her sektöre sabit 1/N pay. Sektör kapanışı 200 günlük ortalamasının üstündeyse o pay sektörde, altındaysa nakitte (faiz 0).
- **B · 12 ay momentum:** son 12 ayın getirisine göre (son ay hariç) üst üçte bir sektör, eşit pay; her zaman dolu.

## Veri
- **ABD asıl sınama:** Ken French 12 sektör portföyü (günlük, temettü dahil), 1926–1998. Bu dönem ilk sınamada kullanılmadı.
- ABD yakın dönem: SPDR fonları 1999–2026 (kısmen görülmüş veri; tutarlılık için).
- BIST: 21 alt sektör endeksi 2008–2026 (kısmen görülmüş veri; geçse bile "ön onay" sayılır, gölge kayıtla izlenir).

## Geçme şartı
Kıyas: bütün sektörler eşit pay, al-tut (masrafsız).
1. Sharpe iki yarıda da kıyastan yüksek.
2. Rastgele kıyas: A için her sektörün sinyali zamanda rastgele kaydırılır (aynı süre içeride, yanlış zamanda); B için aynı sayıda rastgele sektör. 2.000 denemenin **%97,5**'inden iyi (iki kural denendiği için %95 yerine).
3. Yalnız A: en büyük düşüş kıyastan en az dörtte bir küçük.
Bir piyasada kural olarak önerilmesi için 1–3'ün hepsi o piyasada; ABD'de asıl sınama dönemi 1926–1998'dir ve 1999–2026'da en az şart 1'in tüm dönem hali ile şart 3 tutmalıdır.

A geçerse kullanım: "zayıf sektörde yeni alım yok" uyarısı (al önerisi değil). Bağlayıcı olması Rıdvan'ın kararıdır.

---

# Sonuç (27.12.2026): A · ABD GEÇTİ, BIST KALDI · B · ikisinde de KALDI

| Yıllık · Sharpe · en büyük düşüş (ay sonu) | ABD 1927–1998 | ABD 2000–2026 | BIST 2008–2026 |
|---|---|---|---|
| Bütün sektörler, al-tut (masrafsız) | %11,2 · 0,65 · −%84 | %8,8 · 0,62 · −%51 | %25,8 · 0,98 · −%42 |
| **A · 200 gün süzgeci** | %8,6 · 0,77 · −%56 | %6,2 · 0,76 · −%19 | %20,4 · 1,00 · −%22 |
| B · 12 ay momentum | %12,0 · 0,70 · −%77 | %7,2 · 0,53 · −%43 | %27,8 · 1,00 · −%48 |
| A rastgele yüzdelik (şart %97,5) | %100 | %100 | **%96,7** |
| B rastgele yüzdelik | %100 (2. yarı kıyası geçemedi) | %70 | %94 |

- A riski düşürür, **getiriyi artırmaz**: üç dönemde de yıllık getiri 2,6–5,4 puan daha az (nakit faizi 0 sayıldı).
- Kontrol (`kontrol2.py`): ayrı yazılmış günlük simülasyon aynı sonucu verdi (ABD 0,78, BIST 1,01 Sharpe). Gün içi yolda düşüş biraz daha büyük: −%21 ve −%31.
- Sonradan bakılan (karar değildir): aynı süzgeç piyasanın bütününe uygulanınca Sharpe 0,65 / 0,69 / 0,94; sektör sektör uygulamak az farkla iyi. Piyasa iyiyken zayıf sektörler sonraki ay güçlülerden 0,45 / 0,37 / 1,09 puan geri kaldı (t −2,9 / −1,1 / −2,4); yakın dönem ABD'de fark tek başına anlamlı değil.
- Sınır: rastgele kıyasta sinyaller sektör başına ayrı kaydırıldı; bu, sektörlerin aynı anda zayıflamasını bozar, yani geçilen çıta "piyasa zamanlaması"nı da içerir. Temalar (uranyum, siber…) sınanmadı. Uygulamadaki BIST etiketi endeksi değil, üyelerin çoğunluğunu kullanır; sınanan kuralın aynısı değildir.

Kullanım: `docs/risk.js` alım listesinde "sektörü zayıf (200 gün altı)" uyarısı, iki piyasada da yalnız bilgi. Alımı kendiliğinden durdurmaz.
