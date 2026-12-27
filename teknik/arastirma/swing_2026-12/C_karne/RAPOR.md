# C — Bugüne kadarki analizler para kazandırır mıydı? (1 Kas – 24 Ara 2026, 10 hisse, 692 bölge)
**Kısa cevap: Hayır, kanıt yok.** Bölgeler, 0,35–1 ATR kaydırılmış sahte bölgelerden ayırt edilemiyor. Bu dönem yalnız betimlendi; buradan kural seçilmedi.
Asıl sorun: bölgeler fiyatın gezdiği alanın yarısını kaplıyor ve en yakın destek ile direnç arasında çoğu zaman 1 ATR bile yok.
## 1. Bölge genişliği
| | medyan % | %90'lık | ATR katı | hissenin 1 ATR'si |
|---|---|---|---|---|
| ABD | 4,1 | 5,7 | 0,36 | %11,8 |
| BIST | 2,1 | 2,9 | 0,36 | %6,2 |
| KRİTİK / ÖNEMLİ / İzleme | 4,0 / 2,7 / 2,3 | 5,8 / 5,0 / 4,3 | 0,37 / 0,36 / 0,35 | |

Hisse medyanı %: WYFI 5,1 · CRWV 4,4 · SGML 4,3 · UAMY 4,2 · RKLB 3,0 · BIENY 2,4 · SMRTG 2,4 · MIATK 2,1 · SASA 1,8 · THYAO 1,0.
- Bölge günlük hareketin üçte biri: "geniş" görünmesi ABD hisselerinin günde ~%12 oynamasından. Yalnız daraltmak kazandırmaz.
- Komşu bölgeler arası boşluk (medyan): ABD %3,4 (0,28 ATR), BIST %2,9 (0,50 ATR). Boşlukların %36'sı 0,25 ATR'den küçük. Bölgeler kendi aralıklarının ABD'de %54'ünü, BIST'te %42'sini kaplıyor.
- Sonraki 5 günde kapanışların %37'si bir bölgenin içinde; kaydırılmış haritada %32. Yani fiyat bölgelerden kaçmıyor, içinde oturuyor.
- En yakın destek üstü → direnç altı: ABD %7,3 (0,64 ATR), BIST %5,0 (0,87 ATR); haritaların %66'sında 1 ATR'den az. 5 günlük salınım ise ABD %27, BIST %11. Hedefler hareketin küçük parçasını alıyor.
## 2. Kural parası (net, komisyon+kayma gidiş-dönüş %0,30)
Emir sonraki analize dek (en çok 5 gün), en çok 10 gün tutma, stop = bölge altı − 0,15 ATR **günlük kapanış**. İlk = fiyata yakın kenar.

| İşlem | kenar | dolan | kazanan | dolan başı | emir başı | sahteyle fark (ATR) | t |
|---|---|---|---|---|---|---|---|
| Destekte al | ilk (üst) | 102 | %44 | %+0,1 | %+0,04 | −0,05 | −0,7 |
| | orta | 80 | %40 | %+1,4 | %+0,47 | +0,03 | 0,5 |
| | uzak (alt) | 71 | %45 | %+2,0 | %+0,62 | −0,01 | −0,1 |
| Sat, destekte geri al | ilk (alt) | 127 | %51 | %−0,1 | %−0,04 | +0,10 | 0,9 |
| | orta | 103 | %44 | %−0,1 | %−0,02 | +0,09 | 0,5 |
| | uzak (üst) | 84 | %37 | %−0,2 | %−0,04 | +0,08 | 0,5 |

- **Alışta derin kenar daha iyi:** alt − üst kenar emir başına +0,58 puan (t 2,1, [0,16; 1,21]). Ama sahte bölgelerde de +0,36 (t 2,0): kazanç "daha ucuza almak"tan, bölgeden değil. Satışta kenar fark etmiyor.
- Kazanç birkaç işlemde: üst kenarda en iyi 3 işlem (23 Kas WYFI/CRWV, 18 Kas CRWV) çıkınca −%0,8; alt kenarda +%0,8. Medyan işlem her kenarda zararda (−1,3…−1,6). RKLB, WYFI, CRWV kazandırdı; SGML, SMRTG, UAMY kaybettirdi.
- **Stop biçimi seviyeden önemli:** aynı stop fitille çalışsaydı üst kenar işlem başı −%2,0 (t −3,0; kapanışla +%0,1). 0,15 ATR'lik pay gün içi gürültünün içinde.
- KRİTİK destek ortası +0,46 ATR fark verdi (t 2,5), fakat yalnız 12 işlem, 9 bölme arasından; ipucu, kanıt değil.
- Yapay fiyat sınaması (12 tekrar): fark −0,02…+0,03 ATR, hepsi 1 standart hata içinde; ölçüm sıfır veriyor.
## 3. Bileşen karnesi
Motor o günkü veriyle yeniden çalıştırıldı: 616 bölgenin %91'i birebir (±0,05 ATR), %99'u örtüşüyor. 1–7 Kasım ayarları kayıtlı olmadığı için dışarıda.
Ölçü: fiyat çizgiye geldiyse dönüş ±0,2 ATR içinde mi? "Düz. fark" = gerçek − sahte − yapay fiyattaki yanlılık.

| Aile | dokunma | isabet | sahte | fark, %95 | düz. fark | işlem farkı ATR (t) |
|---|---|---|---|---|---|---|
| Fib uzatma | 135 | %24 | %13 | +11 [+2, +18] | +15 | +0,12 (1,4) |
| Yapı (tepe/dip, boşluk) | 709 | %16 | %13 | +3 [−4, +6] | +3 | +0,03 (0,8) |
| Fib düzeltme | 1028 | %9 | %12 | −3 [−4, 0] | −2 | −0,08 (−2,4) |
| Kanal/yelpaze | 279 | %13 | %17 | −4 [−6, −1] | −5 | −0,03 (−0,4) |
| Hacim/ÇVWAP | 191 | %6 | %12 | −6 [−8, −3] | −6 | −0,11 (−1,3) |
| EMA | 96 | %6 | %19 | −12 [−19, −3] | −14 | −0,25 (−2,1) |

- En iyi tek tür: uzatma 0,618 (31 dokunma, %35'e karşı %8, +27 [−1, +48]). Ardışık analizler aynı dönüşü yeniden saydığından bu yalnız birkaç ayrı dönüş. Uzatma 1,0: 59, +8 [−2, +19].
- Düzeltme oranları (fark): 23,6 −5 · 38,2 +4 [+1, +7] · 50 −6 · 61,8 −3 · 78,6 −1 · 88,6 −3. 38,2 işlemde para kaybetti (−0,15 ATR).
- **Bölgeye giren çizgiler (−3) girmeyenlerden (+3) kötü:** kesişim sayısı isabet eklememiş.
- **"En doğru çıkana daha yüksek puan" desteklenmiyor:** 27 Kas öncesi en iyi 5 türün farkı sonraki dönemde −9; en kötü 5'in +4. Sıra korelasyonu −0,54 (15 tür); 4 Ara'dan bölünce −0,16. Tür etiketleri karıştırılınca en iyi türün şansla çıkma olasılığı 0,04: sınırda, yanında kalıcılık yok. İlk yarıya göre ağırlık vermek ikinci yarıda işe yaramazdı. Yalnız Fib uzatma uzun geçmişte ayrıca sınanmaya değer.
## 4. A/B senaryoları
- **Yazılı olasılıklar (13 Eki–8 Kas, 72 kayıt):** olası denen taraf 36 net sonucun %36'sında geldi; Brier 0,268, yazı-tura 0,25. 7–8 Kasım'da karşı taraf gelen 4 kayda da "✓" yazılmış.
- **Tetikli biçim (14 Kas sonrası, 79 tekil tetik):**

| | n | 5 gün sonra yönünde | hedef/iptal | yazı-tura |
|---|---|---|---|---|
| A (tepe üstü kapanış → al) | 32 | %−4,2 (t −2,0), doğru %25 | %77 (n 13) | %81 |
| B (dip altı kapanış) | 45 | %−1,3 (t −0,5), doğru %49 | %85 (n 20) | %82 |

- Hedef isabeti yüksek görünüyor çünkü hedef tetiğin dibinde; ayrıca 26 tetikte hedef ertesi açılışta zaten geçilmişti. **A tetiğinde alınsaydı sonuç en kötüsü olurdu** (hissenin olağan 5 gününden 5,1 puan kötü, t −2,6). B daha az kötü ama bilgi taşımıyor; ABD'de B sonrası fiyat ortalama %4,1 yükseldi, BIST'te %1,1 düştü.
## 5. Karne neyi yanlış ölçüyor?
| Sorun (puan.py) | Kanıt |
|---|---|
| Uzak bölge bedava ✓ | Bilgisiz yapay fiyatta isabet 0,25 ATR'de %48, 2,5 ATR'de %68 (0,36 ATR genişlik). `karne_adil` bunu düzeltmiş (%43–47) |
| Geniş bölge ödüllü | Aynı yerde genişlik 0,1 → 0,8 ATR: %41 → %56; iki karnede de. Dar seviye isteği cezalandırılıyor |
| Pivot neredeyse hep ✓ | "Fiyat içinde" bölge iki yönden biriyle kazanır: %86 |
| Aynı seviye tekrar sayılıyor | 361 puanın yalnız ~115'i yeni seviye; gerçek örnek üçte bir |
| Para, stop, maliyet, dolmayan emir yok | "½" yarım başarı sayılıyor; stop biçimi hiç görünmüyor |

**Yeni karne tanımı** (`karne_yeni.py` 1–3 ile 12 hafta kuralını yapıyor, çıktı `karne_yeni.txt`; İzleme ayrımı, net alan, 5 ve iki yarı koşulu henüz kodda değil):
1. Birim **emir**: hisse, yön, tek fiyat, hedef, stop. Sonraki analize kadar geçerli; pivot ve İzleme ayrı.
2. Ana ölçü: **emir başı net %** (dolmayan 0). Yanında dolma %, kazanan %, dolan başı net %.
3. Kıyas: aynı gün, aynı yön, aynı genişlik/hedef/stopla 8 sahte seviye (±0,35–1 ATR) → **fark ATR**, hafta bloklu %95 aralık.
4. Harita sağlığı: genişlik %/ATR, en yakın al–sat arası net alan; 1 ATR'den azsa uyarı (eşik sınanmadı).
5. A/B: tetik sonrası 5 gün net % − hissenin olağan 5 günü. Tek yön önceden yazılır; öbür taraf gelirse ✗.
6. Karar: en az 12 hafta **ve** aralık sıfırın dışında **ve** iki yarıda aynı işaret; yoksa "karar için az veri". Bileşen tablosu yalnız bilgi.
Gürültü: 0,15 ATR'lik gerçek üstünlüğü görmek için ~9–18 hafta, 0,10 ATR için 20–40 hafta gerek. Haftalık karneye bakıp puan değiştirmek gürültü kovalamaktır; ağırlık kararı uzun geçmişle verilmeli.
## Doğru / yanlış
Doğru: stopu fitille değil kapanışla tanımlamak · şans kıyası tutmak. Yanlış: alışı bölge üstüne yazmak · bölgeleri sıkışık dizmek · kesişim sayısını güç saymak · tepe kırılımını yükseliş işareti saymak · iki yöne de ✓ vermek.
## Sınırlar
7–8 hafta, birbirine bağlı 10 hisse, tek piyasa dönemi. t değerleri 8–9 hafta bloğuna dayanır, iyimser olabilir. RSI/çift dip teyidi, porsiyon ve risk-off alım yasağı uygulanmadı. Açık işlemler 24–25 Ara kapanışıyla kapatıldı. 6 işlem (2 yön × 3 kenar) × 2 stop, ~30 çizgi türü incelendi; hiçbiri kural olarak seçilmedi. Betikler: ort.py, c1_genislik, c2_para, c2b_kenar, c3_motor → c3b_bilesen → c3c_yapay, c4_senaryo, c4b, c5_puan, karne_yeni.
