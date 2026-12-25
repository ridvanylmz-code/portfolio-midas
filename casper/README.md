# Casper: dip tanımı testi (1. adım)

> 2. adım (tüm sistem): [SISTEM.md](SISTEM.md) · 3. adım, v1 son karar: [GENIS.md](GENIS.md) · v2 geliştirme: [V2.md](V2.md) · **tarama ve gösterge: [TARAMA.md](TARAMA.md)**

Yalnız araştırma. Reponun bağlayıcı kurallarını, alarmlarını ve planlarını değiştirmez.

## Sonuç

1. **Önerilen tanım (bütün periyotlarda aynı):** son 50 barın en düşüğü + en az 2 ATR ralli + rallinin en az %23,6'sı kadar geri çekilme.
2. **Avantaj kanıtlanmadı.** Günlükte zayıf ve olumlu bir iz var, istatistik eşiğinin altında. 4 saat ve 1 saatte ilk tepe kırılımı rastgele girişten iyi değil. Haftalıkta örnek çok az.
3. **50 mi, 100 mü?** İşlem sonucunda kanıtlanmış fark yok. Günlükte 100 barlık dipler daha çok tutuyor, ama bu sonradan yapılan bir karşılaştırma. 2. adımda tek bir alternatif olarak sınanmalı.
4. Onaysız "yeni dip" işe yaramaz: günlükte 50 bar sonra yalnız %8'i ayakta (rastgele %7).

## Önerilen tanım (ileriye bakmaz)

| Öğe | Kural |
|---|---|
| Dip D | Barın dibi, kendisi dahil son 50 barın en düşüğü (eşitlik sayılır). Aynı ya da daha düşük dip gelirse D oraya taşınır |
| ATR | Wilder ATR14, dip barında sabitlenir |
| İlk tepe P1 | D'den **sonraki** barların en yükseği; P1 − D ≥ 2 ATR |
| Onay | P1'den **sonraki** bir barda düşüş ≥ 0,236 × (P1 − D). P1 o anda donar. Dip onay barının kapanışında bilinir |
| İptal | Fiyat D'ye iner ya da altına düşer; ya da D 50 bardan eski kalıp yeni bir 50 bar dibi oluşur |
| Giriş | P1 üstünde ilk kapanış. Bar içi seçeneği: P1 geçilince, açılış üstündeyse açılıştan |
| İlk stop L1 | P1'den girişe kadarki en düşük |
| Ölçek | fiyat(x) = D + x·(P1 − D)/0,382 |
| Önceki düşüş şartı | Yok (5 ATR neredeyse hiç dip elemiyor, 10 ATR dip sayısını yarıdan üçte bire kadar düşürüyor, belirgin fayda yok) |

## Ana sayılar (önerilen tanım, bütün dönem)

**Dip tutuyor mu?** Onaydan sonraki 50 barda D kırılmayanlar. t, pazar×çeyrek kümeli; |t| < 2 kanıt sayılmaz.

| Periyot | Dip | Hisse-yıl başına | Ölçülebilen (eksik) | Tuttu | Rastgele | t | Bekleme maliyeti (medyan) |
|---|---|---|---|---|---|---|---|
| 1W | 28 | 0,75 | 20 (8) | %30 | %30 | 0,0 | 1,7 ATR / %27,8 |
| 1D | 190 | 4,2 | 170 (20) | %38 | %31 | 1,5 | 1,8 ATR / %11,3 |
| 4h (BIST) | 325 | 12,3 | 320 (5) | %34 | %33 | 0,3 | 1,9 ATR / %4,4 |
| 1h | 1254 | 37,6 | 1246 (8) | %34 | %31 | 1,9 | 2,0 ATR / %3,0 |

**P1 üstü kapanıştan sonra 1.00 hedefi, L1 stopundan önce geliyor mu?**

| Periyot | İşlem | Hedef | Sürüklenmesiz | Rastgele giriş | t | Ort. R | Rastgele R | R farkı t |
|---|---|---|---|---|---|---|---|---|
| 1W | 12 | %33 | %40 | %48 | −1,0 | −0,36 | 0,21 | −1,5 |
| **1D** | 95 | **%47** | %34 | %37 | 1,8 | **0,38** | 0,05 | 1,7 |
| 4h (BIST) | 170 | %38 | %37 | %42 | −0,7 | −0,03 | 0,12 | −1,0 |
| 1h | 631 | %35 | %36 | %36 | −0,9 | −0,06 | −0,06 | 0,0 |

**İlk %60 / son %40 (1.00 hedefi, oran / rastgele):**

| Periyot | İlk %60 | Son %40 |
|---|---|---|
| 1W | %25 / %58 (n=4) | %38 / %43 (n=8) |
| 1D | %45 / %42 (n=51, t 0,5) | %50 / %31 (n=44, t 2,0) |
| 4h | %41 / %47 (n=99) | %34 / %34 (n=71) |
| 1h | %36 / %37 (n=372) | %32 / %34 (n=259) |

Günlükteki fark neredeyse tümüyle son dönemden geliyor. RKLB ve UAMY çıkınca %41'e karşı %35'e iniyor (n=73, t 0,7).

**Diğer hedefler (gerçek / rastgele):** 1D 0.618 %67/%61 · 0.786 %53/%47 · 1.00@0.236 %24/%23. 1h %56/%58 · %44/%46 · %24/%22. 4h %64/%64 · %53/%51 · %29/%28. Hiçbirinde anlamlı fark yok.

**Kapanışla mı, bar içinde mi?** (ortalama R, 1.00 hedefi)

| Periyot | Ortak işlemler: kapanış / bar içi | Yalnız bar içinin girdiği işlemler |
|---|---|---|
| 1D | 0,38 / 0,51 (n=95) | −1,04 (n=11) |
| 4h | −0,03 / 0,15 (n=170) | −1,09 (n=31) |
| 1h | −0,06 / 0,05 (n=631) | −1,14 (n=114) |

Bar içi giriş daha ucuz, ama sahte kırılımların tamamına yakınına da giriyor. Toplamda günlükte eşit, 4h ve 1h'de kapanış daha iyi. R'ler farklı stop mesafesiyle ölçüldüğü için toplamlar yaklaşıktır.

**50 ile 100:** yalnız N=50'nin bulduğu dipler / N=100'ün de bulduğu dipler, rastgeleye göre fark:

| Periyot | 50 bar tutma farkı | %95 aralık (iki grup arası) | 1.00 hedefi farkı | %95 aralık |
|---|---|---|---|---|
| 1D | −3 / +13 puan (n=70/94) | +4…+29 | +7 / +16 puan (n=37/55) | −15…+29 |
| 4h | −5 / +3 puan (n=96/223) | 0…+17 | −13 / −1 puan (n=48/121) | 0…+26 |
| 1h | +3 / +3 puan (n=330/906) | −5…+7 | +1 / −2 puan (n=175/454) | −10…+5 |

Haftalıkta gruplar 5-17 olay, sonuç çıkmaz.

## Nasıl seçildi

- **336 dip tanımı** denendi (4 periyot × 4 N × 7 onay × 3 düşüş), her biri iki giriş türü ve dört hedefle.
- Seçim kuralı sonuçlardan önce konuldu: varsayılan N=50 / 2 ATR yapısal / düşüş şartı yok. Bir alternatif ancak **ilk %60'ta** hem tutma hem hedef ölçüsünde t ≥ 3 ve n ≥ 30 ile öne geçer ve son %40 bunu doğrularsa yerini alır. **Hiçbiri geçemedi**; ilk %60'ta hedef ölçüsünün en iyi t'si 1,65.
- 30 olaydan büyük 215 hücrenin yalnız 3'ünde hedef ölçüsü t > 2: tesadüften beklenen kadar.
- Yani bu tanım "en iyi çıkan" değil, **yenilemeyen başlangıç tanımıdır**.

## Yöntem

- **Tek aktif dip:** aynı düşüşte tek olay. "Onay yok" seçeneğinde yeni olay için son dipten 1 ATR yukarıda kapanış gerekir.
- **Taban 1 (tutma):** aynı hisse, periyot ve yarıdaki bütün barlar; onay barıyla aynı ATR uzaklığı aynı sürede kırılıyor mu?
- **Taban 2 (hedef):** aynı hisse, periyot ve yarıdan 300'e kadar rastgele bar; aynı ATR'lik stop ve hedef. Sürüklenmesiz oran (E−S)/(T−S).
- **Oynaklık denetimi:** iki taban da oynaklığı benzer %20'lik barlarla tekrarlandı (`farkoyn`, `rasoyn` sütunları). Karar değişmedi; günlükte 1.00 hedefi farkı 11 puandan 8 puana, t 1,3'e indi (iz daha da zayıf).
- **Kötü sıra önce:** aynı barda stop ve hedef varsa stop. Boşluk açılıştan dolar. Gidiş dönüş masraf %0,2.
- **Bar içi giriş barında** L1'e değilmişse stop sayılır.
- Stop burada L1'e **değme** ile çalışır; kapanışla stop 2. adımın konusu.
- Hedefi girişte zaten geçilmiş ve veri sonunda açık kalan işlemler ayrı sayıldı, orana girmedi.

## Veri

- 1h: `Veri-Dosyasi` (BIST'te yarım gün 10.12.2026 atıldı). BIST 4h, RKLB/SGML/UAMY 1D: `teknik-data` dalı. BIST 1D 4h'ten, CRWV/WYFI 1D 1h'ten, 1W 1D'den kuruldu; yarım son hafta atıldı.
- **Kaynak uyumu:** BIST'te 4 fiyat da aynı (tek istisna BIENY'nin yarım ilk günü). RKLB kapanış farkı medyan %0,04. SGML açılışı medyan %0,35 farklı. **UAMY zayıf:** kapanış medyan %0,36, en çok %11,9 fark. Bu yüzden ABD'de iki kaynak tek seride karıştırılmadı.
- **Baştan atılanlar:** RKLB 1D 25.08.2021 öncesi (SPAC kabuğu), SGML 1D 13.09.2021 öncesi (Nasdaq öncesi, çok seyrek işlem). Tam geçmişle sonuç aynı: 1D %46'ya karşı %37, t 1,5.
- UAMY 1h 2022'de barların %43'ü tek fiyatlı. 2024 öncesi atılınca 1h sonucu değişmiyor.

## Doğrulama

- `test_dip.py`: seri onay, P1 donma ya da giriş barında kesildiğinde aynı olay bulunuyor (7 onay türü, gerçek veri dahil). Kurallar ham dizilerle bağımsız sınandı. Sürüklenmesiz yapay fiyatta avantaj sıfır çıkıyor.
- Ham barlardan elle kontrol edilenler:

| Olay | D | P1 | Onay | Giriş | L1 | 1.00 | Sonuç |
|---|---|---|---|---|---|---|---|
| RKLB 1D | 12.10.2022 3,77 | 18.10 4,49 | 19.10 | 25.10 4,63 | 4,065 | 5,65 | 10.11 hedef, +1,80R |
| THYAO 4h | 29.06.2021 13,28 | 02.07 13,85 | 02.07 | 05.07 14,04 | 13,66 | 14,77 | 08.07 stop, −1,07R |
| SGML 1h | 26.03.2024 11,42 | 27.03 12,50 | 27.03 | 28.03 12,66 | 12,09 | 14,25 | 01.04 hedef, +2,74R |

## Sınırlar

- 10 hisse kullanıcının kendi seçimi; sonuç olduğundan iyi görünebilir.
- Aynı hissenin periyotları ve aynı pazarın hisseleri bağımsız değil. Kümeleme bunu azaltır, bitirmez.
- Haftalık (12 işlem) hakkında hüküm verilemez. 15 dk verisi yok.
- Dört hedef oranı iç içedir, ayrı kanıt sayılmaz.
- Test L1/hedef çifti içindir; yükselen dip stopu, kısmi satış, al-tut karşılaştırması ve filtreler 2. adımda.
- BIST ±%10 fiyat sınırında stopun dolmama riski modellenmedi.

## Çalıştırma

```bash
pip install numpy pandas numba pytest
```
```bash
python3 casper/dip_test.py --saatlik ../Veri-Dosyasi/ohlcv_1h --teknik <teknik-data klasörü>
```

`--tam-gecmis` atılan dönemleri geri ekler. Dosyalar:

- `sonuclar.csv`: bütün tanımlar (pazar ve dönem kırılımlı). `k_` kapanışla, `i_` bar içi giriş.
- `sonuclar_yalniz_kucuk_N.csv`: yalnız küçük N'in bulduğu dipler.
- `olaylar.csv`: önerilen tanımın olay listesi.
