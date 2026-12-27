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

## Açıklama (veri indikten sonra, hiçbir geçerli sonuç görülmeden eklendi)
BIST 4 saatlik verisi 2020'de başlıyor; bu yüzden geliştirme dönemi çok kısa kalırdı. Alternatif seçimi (K1, A1–A8) günlük barlarla, 2000–2021 döneminde yapılır. K2 seçime girmez, yalnız merdivenin parçası olarak raporlanır. Sınav bütün kurallarda 4 saatlik barlarla yapılır.

## Dondurma (sınav dönemi açılmadan önce)
Geliştirme yüzdeliğine göre seçilen alternatif: **ABD A8** (%97,9; Sharpe 1,37, al-tut 1,25) · **BIST A2** (%100; 0,98, al-tut 0,83). Merdivenin geliştirme sonucu: ABD %52 (Sharpe 1,47, al-tut 1,75: şart 1 daha burada kaldı) · BIST %91 (2,02 / 1,58).
Ölçüm denetimi (`yapay.py`): günleri karıştırılmış ABD fiyatında yüzdelik ortalamaları 51–65 (beklenen 50, hata payı ±8), geleceği bilen pay %100.

---

# Sonuç (28.12.2026): ABD KALDI · BIST merdiven kâğıt üzerinde GEÇTİ, ama kanıt kırılgan

Sınav 2022 → 12/2026, masraf sonrası (yıllık · Sharpe · en büyük düşüş):

| | ABD (243 hisse) | BIST (135 hisse) |
|---|---|---|
| Al-tut | %32,1 · 1,01 · −%37 | %59,5 · 1,85 · −%54 |
| **Merdiven (4s + haftalık)** | %13,6 · 0,91 · −%21 | %51,6 · 2,75 · −%18 |
| Aynı ortalama pay, hiç satmadan | %16,3 · 1,01 · −%20 | %30,2 · 1,85 · −%34 |
| Rastgele çıkış yüzdeliği (şart %97,5) | %74 | %98,4 |
| Seçilen alternatif | A8: %19,0 · 0,81 · −%37 · %27 | A2: %48,5 · 2,47 · −%22 · %99,95 |
| Hüküm | merdiven ve A8 kaldı | ikisi de ön kayıtlı şartları geçti |

- **ABD:** 12 kuralın hiçbiri rastgele çıkışı geçmedi (en iyisi %84). Merdivenin düşüşü azaltması zamanlamadan değil, ortalama yarı yarıya nakitte durmaktan geliyor. Kırılımdan sonraki 4–8 haftada hisseler evrenden kötü gitmiyor (fark +0,5 / −0,4 puan, t < 1).
- **BIST:** kırılan hisse sonraki 4 / 8 haftada evrenden 1,0 / 1,9 puan geri kalıyor (t −2,9 / −2,5).
- **1 saatlik kademe (M1): iki piyasada da KALDI.** İşlem devri merdivenin yaklaşık 3 katı (BIST yılda 37'ye 12,5; ABD 30'a 11); Sharpe eklemiyor (BIST 1,93'e 1,94; ABD 1,20'ye 1,38), getiriyi BIST'te 4,9, ABD'de 6,4 puan düşürüyor.
- **Hisseye özel çizgiler (SECIM):** seçimde kullanılmayan 2024 öncesinde varsayılandan iyi değil (Sharpe BIST 2,36'ya 2,45; ABD 0,36'ya 0,46; yalnız 4 ve 3 hisse).

## BIST sonucunun zayıf yanları
| Denetim | Merdiven | A2 |
|---|---|---|
| Masraf %0,30 · bir bar gecikme · %25 faiz | yüzdelik 98,4 · 97,6 · 98,4 | 100 · 100 · 99,8 |
| Tabanda satış yapılamaz (`kilit.py`) | %45,7 · 2,49 · −%24, yüzdelik 97,6, düşüş oranı 0,69 (denetçide 98,0 / 0,747; sınır 0,75) | düşüş oranı 0,86: **kalıyor** |
| 2026 hariç | yüzdelik 96,6, düşüş oranı 1,19: **kalıyor** | 99,6, oran 1,25: **kalıyor** |

- Üstünlük büyük ölçüde Eylül–Kasım 2026 düşüşünden. 2022–2025'in her yılında getirisi al-tutun altında.
- Rastgele kıyasta etkin deneme sayısı azdır (denetçi: BIST ~27, ABD ~16); yüzdeliğin ondalığına güvenilmez.
- Evren bugün yaşayan ve bugün çok işlem gören hisseler; yanlılığın büyüklüğü ölçülemedi. Portföy her barda masrafsız eşitleniyor.
- Merdivenin geri alımı burada "kapanış çizgi üstüne dönünce" varsayıldı; gerçek düzende salınım teyidi de gerekir, o sınanmadı.

## Denetim
Bağımsız denetçi ayrı kodla aynı sayıları buldu (BIST 2,75, ABD 0,91), geleceği görme bulmadı. Karıştırılmış fiyatta yüzdelik ortalaması 51–65; BIST'in karıştırma denetimi zaman sınırına takıldı, sonucu yok.

## Öneri (gölge; karar Rıdvan'ın)
1. 1 saatlik kademe satıştan çıkıp 15 dk gibi yalnız uyarı olsun (iki piyasa).
2. BIST'te 4s + haftalık kademe kalsın.
3. ABD'de merdiven getiri aracı değil, düşüş sınırlayıcı olarak görülsün; aynı koruma daha küçük pozisyonla da sağlanıyor. Tek hisse çöküşüne karşı haftalık çıkış korunabilir.
