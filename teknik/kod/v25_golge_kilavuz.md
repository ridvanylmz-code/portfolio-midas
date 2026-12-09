# v2.5 Gölge — kısa kullanım kılavuzu

**Amaç:** Büyük kutular yerine net emir fiyatları vermek ve "dokunuşta al" kuralıyla "teyitte al" kuralından hangisinin daha iyi çalıştığını grafikteki geçmiş veride göstermek. Bilgi amaçlıdır; haftalık plan bağlayıcı olmaya devam eder (kural dondurma 08.01.2027'ye kadar).

## 1. Çizgiler (her pazartesi kurulur, hafta boyunca sabit kalır)

Önce hissenin modu belirlenir, sonra çizgiler ona göre çizilir:

| Mod | Nasıl anlaşılır | AL çizgileri | SAT çizgileri | Stop |
|---|---|---|---|---|
| **Trend** | fiyat > EMA21 > 34 > 89, ADX > 25 | EMA21 ve EMA34 (geri çekilmede al) | yok (trendde satılmaz) | EMA34 − 1 ATR |
| **Bant** | ikisi de değil | EMA21 − 1 ATR, − 2 ATR | EMA21 + 1 ATR, + 2 ATR | EMA21 − 3 ATR |
| **Savunma** | Trend'in tersi | yok (alım yapılmaz) | EMA21 ve EMA34 (tepkide sat) | yok |

ATR, günlük ortalama gerçek aralıktır; hissenin bir günde ortalama ne kadar oynadığını gösterir. Bu yüzden oynak hisselerde çizgiler birbirinden daha uzak olur.

## 2. İşaretler: ne zaman hareket edilir

- **▲ AL:** Fiyat AL çizgisinin altına sarkar, sonra tekrar **üstünde kapanır**. Bu "teyitli alım"dır; çizgiye sadece dokunmak yetmez. Yarım porsiyon alınır.
- **▼ SAT:** Fiyat SAT çizgisini aşar, sonra tekrar **altında kapanır**. SAT-1'de 1 porsiyon, SAT-2'de 1 porsiyon daha satılır.
- **✕ Stop:** Kapanış stop çizgisinin altına iner.
- Her çizgi haftada **bir kez** sinyal verir.

## 3. Karne tablosu (sağ üst)

Tablo, grafikteki tüm geçmişte şu soruyu cevaplar: "Bu kurala uysaydım ne olurdu?"

- **n:** Kaç kez sinyal oluştu.
- **İsabet:** +1 ATR kâr, −1 ATR zarardan önce geldiyse başarılı sayılır. Şans seviyesi yaklaşık **%50**'dir.
- **Ort. R:** İşlem başına ortalama kazanç (1 R = 1 ATR risk). **0'ın üstü (yeşil) kural kazandırıyor, altı (kırmızı) kaybettiriyor** demektir. En önemli sütun budur.

**Nasıl okunur:** 10 hissenin tablosuna birlikte bak. "Al · teyitli" satırı çoğunda "Al · dokunuş" satırından iyiyse ve pozitifse, v2.5'e geçmek için gerekçemiz var demektir. Tek bir hissenin sonucuna güvenme.

## 4. Ayarlar (göstergenin dişli simgesi)

| Ayar | Ne işe yarar |
|---|---|
| Son kaç hafta çizilsin | Varsayılan 2. Grafik karmaşıklaşırsa 1 yap; 0 tüm geçmişi gösterir. **Karne her durumda tüm geçmişi sayar.** |
| Stop çizgisi | Stop çizgisini aç/kapa. |
| Teyitli / dokunuş işaretleri | ▲▼ işaretlerini aç/kapa. Dokunuş noktaları yalnız karşılaştırma içindir. |
| Karne tablosu | Tabloyu aç/kapa. |
| Bant kademeleri, hedef/zarar, süre | Deneme amaçlıdır; değiştirirsen karne de değişir. Varsayılanlarla başla. |

**Önerilen grafik:** 1 saatlik. Daha uzun geçmiş sunduğu için karne daha anlamlı çıkar.
