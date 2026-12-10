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
