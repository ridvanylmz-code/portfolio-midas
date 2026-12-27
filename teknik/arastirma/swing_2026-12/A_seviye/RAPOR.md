# A — Fiyat hangi çizgide dönüyor?
**Sonuç: Hiçbir çizgi türünün, 0,35–1 ATR yanına çizilen rastgele çizgiden daha iyi tepki verdiği gösterilemedi. Türlere (Fib 61,8, EMA200, bulut, POC…) farklı/yüksek puan vermek verilerle savunulamaz.** Dar çizgi kullanılabilir, ama gerekçesi emir netliğidir; dönüş gücü değil.

Yöntem: çizgiye limit emir (5 gün geçerli), hedef 1,5 / stop 0,75 ATR; sahte çizgiler aynı gün, aynı hisse, aynı yön; uzaklık ve grup eşlendi; t hafta blok bootstrap. Birim ATR.
Veri: saatlik geliştirme 04.2025–02.2026 (274 hisse, SP’den 100), günlük geliştirme 2010–2021 (113 hisse); sınav 03–12.2026 ve 2022–2024. Tür/yön testi: saatlik 78, günlük 82.

## 1. Türler
| Dönem | test | t'lerin std'si (saf gürültüde 1) | en yüksek t | BH geçen |
|---|---|---|---|---|
| saatlik geliştirme | 78 | 1,00 | 2,33 | 0 |
| günlük geliştirme | 82 | 1,02 | 2,33 | 0 |
| yapay fiyat (saatlik) | 78 | 1,08 | – | 0 |
| saatlik sınav | 82 | 1,01 | 2,28 | – |
| günlük sınav 2022–24 | 82 | 1,08 | 2,32 | – |

- Tür sıralaması kalıcı değil: geliştirme→sınav sıra korelasyonu saatlik 0,21, günlük 0,09; saatlik↔günlük 0,05.
- Grup bazında 624 testte 1 geçen (BIST100, zigzag-3 dip/tepe desteği, yalnız günlük geliştirme; t 3,9). Yapay fiyatta da 1 geçen çıktı.
- Fib oranları (saatlik destek farkı): 23,6 +0,005 · 38,2 +0,009 · 50 +0,045 · 61,8 −0,014 · 78,6 +0,029; hepsi |t|<1,7. 61,8 öne çıkmıyor.
- EMA/Ichimoku'yu her gün yenilemek (24 test) sonucu değiştirmedi; en yüksek t 1,7.

Dört dönem birleşik sıralama (Stouffer Z; sınavı da kullandığı için kanıt değil, betimleme):
| Destek | Z | Direnç | Z |
|---|---|---|---|
| boşluk kenarı | 2,7 | haftalık EMA50 | 3,35 |
| hacim düğümü | 2,2 | önceki hafta kapanışı | 1,9 |
| eski tepe/dip (fraktal) | 1,9 | Fib uzatma 1,0 | 1,6 |
| EMA21 | 1,9 | EMA233 | 1,6 |
| Fib 78,6 / 23,6 | 1,8 | Fib 61,8 | 1,5 |
| POC | 1,5 | eski hafta tepe/dip | 1,4 |

Tek aday haftalık EMA50 DİRENCİ: üç dönemde de artı (saatlik sınav +0,063 n 875; günlük +0,090 n 938; 2022–24 +0,114 n 373); 82 test düzeltmesini %10 düzeyinde kıl payı geçiyor. Sınav görüldükten sonra bulundu; ayrılmış veride (S&P 400) sınanmadan puan verilmez. Alış seviyesi değil.

## 2. Hassasiyet
Yerel saatlik dip/tepe (±6 bar) yoğunluğu, aynı türün başka günkü uzaklığına oranla (1 = yoğunlaşma yok):
| Bant (ATR) | 0,05 | 0,10 | 0,25 | 0,50 |
|---|---|---|---|---|
| gerçek fiyat | 1,014 | 1,015 | 1,020 | 1,013 |
| yapay fiyat | 1,003 | 1,005 | 1,006 | 1,007 |

- Dönüşler çizgiye anlamlı biçimde toplanmıyor; ideal bant yok. Emri çizginin 0,25 ATR önüne/arkasına koymak destekte işlem başı sonucu 0,10–0,12 ATR arasında tutuyor, tam çizgide (0) tepe yok.
- Dolum: çizgiye 0,14 · 0,25 ATR önüne 0,19 · 0,5 önüne 0,24 (1,1 ATR'den uzak destekler, 5 gün).

## 3. Kesişim ve koşullar
| Kesişen başka aile (0,15 ATR) | dönüş yoğunluğu gerçek (destek) | yapay fiyat |
|---|---|---|
| 0 | 0,77 | 0,70 |
| 1 | 0,95 | 0,97 |
| 2 | 1,06 | 1,04 |
| 3+ | 1,20 | 1,17 |

**Kesişimin "çalışıyor" görünmesinin nedeni bu:** çok kesişen yerde dönüş gerçekten fazla, ama gerçek seviye bilgisi içermeyen karıştırılmış fiyatta da aynı kadar fazla. Geometri etkisi; tahmin gücü değil.
- İşlem sonucu, destek 3+ aile: saatlik +0,035 (t 2,9), günlük +0,008 (t 0,8). Direnç: sıfır.
- İlk dokunuş +0,015 (t 0,9), 4+ gün dokunulmuş +0,016 (t 2,0): fark yok. Kesişim + ilk dokunuş: +0,037 (t 1,5), günlükte −0,032.
- Trend (EMA50/200) ve uzaklık: iki dönemde birden geçen koşul yok. Saatlikte trend, geçmiş kısa olduğundan satırların üçte birinde "bilinmiyor". Haftalık trend ayrı koşul olarak sınanmadı.

## Donmuş 3 kural, sınav (bir kez; dondurma.md; geçme t ≥ 2,4)
| Kural (destek) | geliştirme saatlik | sınav saatlik | sınav günlük | sonuç |
|---|---|---|---|---|
| K1 en az 2 başka aile kesişimi | +0,026 (t 3,1; n 58.531) | +0,006 (t 1,0; n 66.244) | +0,007 (t 0,6) | KALDI |
| K2 eski tepe/dip (fraktal) | +0,010 (t 0,9; n 7.600) | +0,005 (t 0,3; n 8.737) | +0,009 (t 0,4) | KALDI |
| K3 haftalık EMA21 | +0,036 (t 1,0; n 1.207) | +0,030 (t 1,0; n 1.318) | −0,080 (t −1,4) | KALDI |

K1 maliyet sonrası sınavda işlem başı: OYNAK −%0,64, BIST100 −%0,61, ON −%0,89, SP +%0,05. OYNAK'taki +0,047 (t 4,1) sınavda 0,000 oldu.

## 4. Öneri: tek çizgi + tolerans
- Bölge yerine **tek fiyat**; emir toleransı ±0,15 ATR. Bu bir emir uygulama tercihidir, ölçülmüş en iyi değer değildir (±0,25 ATR içinde fark yok).
- Çizgiyi tür puanıyla değil, okunabilirlik ve stop yeriyle seç: eski tepe/dip ya da boşluk kenarı. Kesişim sayısı puanı artırmamalı.
- Stop/hedef: 25 bileşimin hiçbirinde gerçek çizgi sahteyi anlamlı geçmedi. Brüt sonuç stop ve hedef genişledikçe artıyor (stop 0,25/hedef 1,5: 0,033; 1/2: 0,113; 1,5/3: 0,166); yapayda bu artış çok küçük, yani piyasa yükselişinden gelir. 0,25–0,5 ATR'lik dar stop maliyete yenilir; en az 1 ATR stop, en az 2 ATR hedef daha makul.
- Kazanç aranacaksa çizgide değil; hisse seçimi, rejim ve çıkışta aranmalı.

## Zayıf noktalar
- Küçük etki dışlanamaz: standart hata sık türlerde 0,01–0,03, EMA200 gibi seyreklerde 0,06 ATR civarı.
- Günlük barda dolum günü yalnız stop sayılır (gerçek ve sahte için aynı). Hayatta kalma yanlılığı: bugünkü üyeler; brüt getiriyi şişirir, gerçek−sahte farkını az etkiler.
- 52 hafta ve haftalık EMA50 saatlik geliştirmede ölçülemedi (geçmiş kısa). Yapay sınama yalnız saatlikte yapıldı.
- Deneme: ~160 tür/yön + 624 grup + ~70 koşul + 100 stop/hedef + ~80 yoğunluk (4 bant) + 24 günlük yenileme ≈ 1.050 kıyas; donan 3.

Çalıştırma: `olc.py h1|d1 gercek|yapay [sinav]` → `cozum.py`, `hassas.py`, `yogun.py`, `gunluk_yenile.py`, `sinav.py`. Not: `hassas.py`nin YOĞUNLUK bölümü yanlı bir kıyas kullanır (sahte fiyata yakın düşer), kullanılmadı; geçerlisi `yogun.py`.
