# v2.5 Gölge — kısa kullanım kılavuzu (haftalık Camarilla kırılımı)

**Durum:** Deneme. Yalnız bilgi amaçlıdır; haftalık plan bağlayıcı olmaya devam eder (kural dondurma 08.01.2027'ye kadar).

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

## Gece taşıma (gün içi, yılda ~250 işlem)

| İşaret | Ne yapılır |
|---|---|
| **G-AL** (mavi, seansın son barı) | Kapanışa yakın al (kapanış seansı / son dakikalar) |
| **G-SAT** (turuncu, seansın ilk barı) | Açılışta sat (açılış seansı) |

- Bu 10 hissede fiyat gece yükseliyor, gün içinde düşüyor (10/10 hisse).
- **Kazanç tamamen maliyete bağlı:** başabaş tek yön ~%0,1–0,2. Karne ayarındaki maliyeti kendi gerçek komisyon + spread'ine göre gir. Karne eksiye dönüyorsa sistem senin maliyetinde çalışmıyor demektir.
- Maliyetsiz kısa yol: alımları kapanışa yakın, satışları açılışa yakın yap.

## Karne (sağ üst)

Durum (pozisyonda / nakit), işlem/yıl, isabet, işlem başına ortalama net getiri, bileşik toplam ve aynı dönemde al-tut. Grafikteki tüm geçmiş sayılır.

## Alarmlar

Göstergenin alarm koşulları: "Donchian AL", "Donchian SAT", "Gece AL hatırlatma", "Gece SAT hatırlatma". Hisse başına en fazla 5 alarm kuralına dikkat.
