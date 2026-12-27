# v2.5 Gölge — kısa kullanım kılavuzu (haftalık Camarilla kırılımı)

**Durum:** Deneme. Yalnız bilgi amaçlıdır; haftalık plan bağlayıcı olmaya devam eder (kural dondurma 27.12.2026'da kaldırıldı).

## 1. Çizgiler (pazartesi kurulur, hafta boyunca sabit kalır)

Seviyeler geçen haftanın en yüksek (H), en düşük (L) ve kapanış (C) fiyatından hesaplanır; R = H − L.

| Çizgi | Formül | Anlamı |
|---|---|---|
| **H3** (yeşil, kalın) | C + 1,1·R/4 | Fiyat bunun üstüne çıkarsa **½ porsiyon AL** |
| **L3** (kırmızı, kalın) | C − 1,1·R/4 | Fiyat bunun altına inerse **½ porsiyon SAT** |
| H4 / L4 (soluk) | C ± 1,1·R/2 | Yalnız bilgi amaçlı (güçlü kırılım bölgesi) |

- Her çizgi haftada **bir kez** işlem üretir. Emir önceden stop emri olarak girilebilir.
- Porsiyon tamken AL gelirse ya da nakitteyken SAT gelirse işlem yapılmaz.

## 2. Karne tablosu (sağ üst, grafikteki tüm geçmiş)

| Satır | Anlamı |
|---|---|
| Şu anki porsiyon | Gölge sistemde ticaret porsiyonu: tam, yarım ya da nakit |
| **Zamanlama alfası** | Sistemin, aynı ortalama porsiyonla rastgele tutmaya göre kazancı (maliyet düşülmüş). **0'ın üstü işe yarıyor demektir.** |
| Al-tut | Aynı dönemde hisseyi hiç satmadan tutmanın getirisi |
| İşlem / yıl | Ne sıklıkla emir gerektiriyor |

Ayarlardaki **Maliyet + kayma** değerini, gerçek işlemlerdeki ortalama kaymana göre ayarla. Küçük hisselerde %0,3 ile başla.

## 3. Ne zaman güvenilir sayılır

1 saatlik veriyle yapılan testte (10 hisse, `teknik/kod/v25_pivot.py`) bu kural, test edilen haftalık kurallar arasında en tutarlısı çıktı. Ama kazancı küçük ve hisseden hisseye çok değişiyor. 08.01'e kadar canlıda izlenir: alfa çoğu hissede artı kalırsa v2.5'e alınır.

---

# v2.5 Denge — ana aday (gösterge "Claude v2.5 Denge", `USER;a3f6e271767b48eea849006c30654d1f`)

**Fikir:** Fiyat tahmini yok. Ticaret bölümünün yarısı hissede, yarısı nakitte durur; hisse payı bandın dışına çıkınca yarı yarıya geri dengelenir. Test (`teknik/kod/v25_denge.py`): 10 hissenin 10'unda al-tut'tan daha iyi Sharpe (riske göre getiri) ve yaklaşık 25 puan daha az düşüş; hisse başına yılda 3–5 işlem.

| Çizgi | Anlamı |
|---|---|
| **SAT eşiği** (kırmızı) = çapa × 1,5 | Günlük **kapanış** bunun üstündeyse ticaret hisselerinin ~1/6'sı satılır |
| **AL eşiği** (yeşil) = çapa ÷ 1,5 | Günlük **kapanış** bunun altındaysa ticaret hisselerinin ~1/4'ü alınır |
| Çapa (gri) | Son dengeleme fiyatı; işlemden sonra yenilenir, eşikler de onunla kayar |

- Eşikler gün içi değil, **kapanış** fiyatına göredir. Haftada bir (cuma) kontrol etmek de yeterli.
- Sağ alttaki tablo, başlangıç tarihinden bu yana dengelemeyi al-tut ile karşılaştırır (getiri, en büyük düşüş).
- **Geçmişi görmek için:** Ayarlar › Başlangıç'ı eski bir tarihe çek. Örnek: RKLB'de 2023'ten bu yana denge +%341, al-tut +%959. Çok güçlü yükselişte geride kalır; bedeli budur.
- Haftalık plan defterindeki "Denge (gölge)" tablosu aynı kuralı kullanır, çapayı `teknik/veri/denge_capa_<pazar>.json`'da tutar ve adetleri yazar.

---

# v2.5 Swing — kısa vadeli iki sistem (gösterge "Claude v2.5 Swing", `USER;d0be4ca1fa6644a1a0bdf047798b96e6`)

**1 saatlik grafikte** kullanılır. İki sistem birbirinden bağımsızdır; ayarlardan biri kapatılabilir. Test: `teknik/kod/v25_swing.py`, `v25_swing_saglam.py`, `v25_swing_portfoy.py`.

## Donchian 20/10 (swing, hisse başına yılda ~27 işlem)

| İşaret | Kural | Ne yapılır |
|---|---|---|
| Yeşil basamak çizgi | Son 20 saatin tepesi | **1s kapanış** bunun üstündeyse → **D-AL**: sonraki bar açılışında al |
| Kırmızı basamak çizgi | Son 10 saatin dibi | Pozisyondayken **1s kapanış** bunun altındaysa → **D-SAT**: sonraki açılışta sat |
| Açık yeşil arka plan | Sistem pozisyonda | — |

- İsabet ~%35: çok sayıda küçük zarar, az sayıda büyük kazanç. Kaybeden seriler normaldir; sinyal atlanırsa büyük kazanç kaçabilir.
- Test: işlem başına net +%0,75 (tek yön %0,10 maliyetle), 10 hissenin 9–10'unda şansın üstünde.

## Gece taşıma (gün içi, yılda ~110 işlem)

| İşaret | Ne yapılır |
|---|---|
| **G-AL** (mavi, seansın son barı) | Gün yükselişteyse (fiyat ≥ seansın açılışı) kapanışa yakın al: son saat ya da kapanış seansı |
| **gri ×** (seansın son barı) | Gün düşüşte: **taşıma yok**, nakitte kal |
| **G-SAT** (turuncu, seansın ilk barı) | Ertesi sabah açılışta **koşulsuz sat** (kârda da zararda da) |

**Kurallar (10 hisse testi, maliyet tek yön %0,10):**
- **Satış açılışta, koşulsuz.** Stop yok; stop açılışın kendisi. 1 saat geç satmak kazancı neredeyse sıfırlıyor (test +%0,12 → −%0,03/işlem).
- **Alış yalnız yükselen günde.** Düşen günde taşınan geceler başabaş civarında. Filtreyle: yıllık medyan eğitim +%23 / test +%8, Sharpe 1,13 / 0,54. Filtresiz: +%15 / −%4. Ayarlardaki "Gece: yalnız yükselen günde al" seçeneğinden kapatılabilir.
- **Denenip reddedilenler:**
  - "Açılış farkı 0,25/0,5/1 ATR değilse satma": test −%45…−%51/yıl.
  - "Açılış zarardaysa tut, stop alış − 0,5…2 ATR": hepsi standarttan kötü.
  - İz süren stopla tutmak: kötü.
  - Sebep: bu hisselerde kazanç gece, kayıp gün içinde (10 hisseden 9'unda). Açılıştan sonra tutmak kaybettiren saatleri satın almak demek.
- **Cuma taşımaları** (hafta sonu) en verimli geceler.
- **Gece boşluğu riski:**
  - Yalnız ticaret porsiyonuyla yapılır, çekirdekle asla.
  - Bilançodan önceki gece taşınmaz.
  - Kazanç maliyete çok duyarlı: başabaş tek yön ~%0,1–0,2. Karnedeki maliyeti kendi komisyon + spread'ine göre gir. Karne eksiye dönüyorsa sistem senin maliyetinde çalışmıyor demektir.

## Heikin-Ashi 4s (yılda ~74 işlem, ortalama ~2 gün tutma)

| İşaret | Ne yapılır |
|---|---|
| **H-AL** (camgöbeği etiket) | Kapanmış 4 saatlik HA mumu kırmızıdan yeşile döndü: yeni 4s barın açılışında al |
| **H-SAT** (bordo etiket) | 4s HA mumu yeşilden kırmızıya döndü: açılışta sat |

- 1 saatlik grafikte çalışır; sinyal 4s bar kapanınca gelir, geriye dönüp değişmez.
- Test (10 hisse, maliyet tek yön %0,10): net/işlem +%0,4–0,5, isabet ~%35. Az sayıda büyük kazanç, çok sayıda küçük zarar (trend takibi).
- Şanstan iyi hisse: eğitim 7/10, test 10/10.
- Maliyete duyarlı: tek yön %0,2'de net +%0,14, %0,3'te kâr biter.
- BIENY ve SMRTG'de eksi (Donchian'da da öyle).

## Karne (sağ üst)

Durum (pozisyonda / nakit), işlem/yıl, isabet, işlem başına ortalama net getiri, bileşik toplam ve aynı dönemde al-tut. Grafikteki tüm geçmiş sayılır.

## Alarmlar

Göstergenin alarm koşulları: "Donchian AL", "Donchian SAT", "Heikin-Ashi AL", "Heikin-Ashi SAT", "Gece AL hatırlatma" (yalnız gün yükselişteyse çalar), "Gece SAT hatırlatma". Hisse başına en fazla 5 alarm kuralına dikkat.

---

# Trend v2.6 (gölge) — TradingView adı "Trend v2.6"

Ayrı gösterge: eski v2.5 göstergeleri aynen duruyor. **1 saatlik grafikte** kullanılır. Trendin başını ve sonunu iki çizgiyle gösterir.

| Çizgi / işaret | Anlamı | Ne yapılır |
|---|---|---|
| **Yeşil çizgi** (giriş = EMA20 + 2,5 ATR) | Trend başı eşiği | 1s kapanış bunun üstünde **ve** ADX > 20, +DI baskın → **T-AL**: sonraki bar açılışında al |
| **Kırmızı çizgi** (çıkış = EMA20) | Trend sonu eşiği (iz süren stop) | 1s kapanış bunun altında → **T-SAT**: sonraki bar açılışında sat |
| Yeşil arka plan | Trenddesin | Tut; çıkış çizgisi yükseldikçe stop da yükselir |
| Gri arka plan | Kırılım var ama ADX onayı yok | Girme |

**Test (10 hisse, 1s, maliyet tek yön %0,10):**
- Yılda ~19 işlem/hisse, ortalama ~20 bar (~3 gün) tutma, isabet ~%40.
- Net/işlem: eğitim +%0,6, test +%2,3. Şanstan iyi hisse: eğitim 8/10, test 9/10.
- Test döneminde en büyük düşüş −%28; al-tut −%73.
- Parametre komşuluğunda (k 2–2,5; ADX 20/25; EMA20 ya da Chandelier çıkışı) sonuçlar benzer, ayar şansına bağlı değil.

**Dikkat:**
- Kazanç az sayıda büyük trendden gelir; 10 işlemin ~6'sı küçük zararla kapanır. Sinyal seçmeden hepsine girmek gerekir.
- Sürekli yükselen dönemde al-tut'un gerisinde kalır (RKLB 6 yıl: sistem +%142, al-tut +%473). Buna karşılık düşüşü yarıya indirir (−%54'e karşı −%83).
- BIENY ve SMRTG'de trend sistemleri çalışmadı; bu iki hissede kullanma.
- Yalnız ticaret porsiyonuyla kullanılır; çekirdek stopu ve haftalık plan bağlayıcıdır.

**Karne (sağ üst):**
- Durum, giriş/çıkış çizgisinin değerleri.
- İşlem/yıl, isabet, ortalama net, bileşik toplam, al-tut.
- En büyük düşüş (sistem / al-tut), piyasada kalma oranı.

**Alarmlar:** "Trend AL", "Trend SAT".

**Ayarlar:** ADX filtresi aç/kapa · çıkış EMA20 ya da Chandelier (22 bar tepesi − 3,5 ATR).
