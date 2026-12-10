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
