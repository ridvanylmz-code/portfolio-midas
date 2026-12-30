# Casper devir belgesi (24.12.2026)

Yeni oturum **önce bunu**, sonra `TARAMA.md`'yi okur. Bu dosyadaki kararları Rıdvan verdi; yeniden sorma, kendiliğinden değiştirme.

## Nerede ne var
| Şey | Yer |
|---|---|
| Kod, testler, sonuçlar | Repo `ridvanylmz-code/portfolio-midas`, klasör `casper/`, dal **`main`** (Rıdvan'ın kararıyla 25.12.2026'da alındı; eski geliştirme dalı 28.12.2026'da kapatıldı) |
| Casper (son 50 bar) | TradingView `USER;cdbaf00e88ae427ca439c81d59a43ffc`, adı **Casper v17**, kaynak `casper.pine` |
| Casper - Yakın Dönem (son 20 bar) | TradingView `USER;63b225182cb945848bf10eeb0b864f3b`, adı **Casper Yakın v17**, kaynak `casper_yakin.pine` |
| Tarama | `tarama.py` → `tarama/son.md`, `tarama/son.csv` (23.12.2026, elle); güncel sonuç `casper-tarama` dalında |
| BIST izleme listeleri | TradingView "Casper BIST100", "Casper BIST Tümü"; kaynak `listeler/` |
| Kural ayrıntısı ve test tabloları | `TARAMA.md` |

## Otomatik tarama (Rıdvan'ın kararı, 25.12.2026)
`.github/workflows/casper-tarama.yml` hafta içi her gece çalışır (22:52 UTC; GitHub 2–5 saat geciktiriyor, sonuç sabah). Sonuç `casper-tarama` dalında: `son.md`, `son.csv`, `ozet.txt`. Yeni sinyal varsa ana Telegram botuna günde tek özet gider (`tarama_ozet.py`): izlenen 10 hissede her periyot, bütün listede yalnız haftalık ve günlük yeni girişler. 520'den az hisse taranırsa sonuç yayınlanmaz. Kapatmak için iş akışında `TELEGRAM: "0"`.

## Sınırlar
- Yalnız `casper/` klasörü. Geliştirme oturumun kendi dalında yapılır; bundan sonraki değişiklikleri de Rıdvan söylemeden `main`'e gönderme, PR açma.
- Repo herkese açık: adet, maliyet, nakit, pozisyon yazma.
- 8 Ocak 2027'ye kadar yalnız izleme; haftalık yöntemin kuralları, planı ve alarmları değişmez.
- Yalnız spot alış. Açığa satış, kaldıraç, opsiyon yok. Banka ve alkol üreticisi elenir. Tam pozisyon 4 porsiyon.
- Rıdvan'ın TradingView çizimlerine, alarmlarına, kendi listelerine dokunma. TradingView günde en çok 40 çağrı.

## Geçerli kurallar
1. **Dip:** son N barın dibi (Casper 50, Yakın 20). "Önceki tepeden en az 2 ATR aşağıda" şartı yalnız Yakın'da var (Rıdvan, 28.12.2026); 50 barda 585 hissenin hiçbir dibini elemiyordu, büyük Casper'dan ve taramadan çıkarıldı.
2. **İlk tepe (P1):** dipten en az 2 ATR yükseliş, ardından yükselişin en az %38,2'si kadar geri çekilme. Geri çekilme yetmezse kurulum oluşmaz (örnek: CRWV 24.12.2026, 50,90 → 56,39, geri çekilme %21).
3. **Giriş = P1.** Tetik, üstünde bar kapanışı. Kapanış girişi kaydırmaz; fitil P1'i değiştirmez. Stop, geri çekilmenin dibi.
4. **Aynı dip:** kırılım başarısız olur (ilk stop altında kapanış) ama dip kırılmazsa, dipten sonraki en yüksek tepe yeni giriş, ondan sonraki en düşük dip yeni stop olur.
5. **1.00** = dip + (P1 − dip) / 0,382 → 1 porsiyon sat.
6. **Hassas stop** (düşüş ≥ 1,25 ATR ve yükselişin ≥ 1/3'ü) altında kapanış → 1 porsiyon, bir kez.
7. **Normal stop** (net yükselen dip: düşüş ≥ %38,2 ve ≥ 2 ATR, kapanış düşüşün yarısını geri almış) altında kapanış → kalanların hepsi. Önceki tepenin aşılması aranmaz.
8. Her periyot kendi iki stopunu kullanır. 1.00'den sonra günlükte haftalık, haftalıkta aylık dip. ÇIK, dönemin son barının kapanışında gelir; tatille kısalan haftada sonraki barda. 1.00 haberi fiyat değdiği an gelir, öteki bütün haberler bar kapanışında.
9. 1.618 geçilince yalnız sıradaki Fibonacci çizilir: 2.618, 3.618, son 4.236. Satış kuralı değildir.
10. Açık plan sürerken yeni kurulum noktalı, biraz soluk çizilir; kırılınca kesik çizgi, 0.618 ve 0.786 da eklenir (v17). Açık planı değiştirmez, alarm vermez.

**Rıdvan'ın istemedikleri:** "ilk yükseliş en az 4 ATR" ya da "düşüş en az 2 ATR" giriş şartı · stop için "önceki tepe aşılsın" şartı · bütün periyotlara tek genel stop · göstergede elle stop seçimi.

## Dürüst sonuç
- **Giriş sinyalinin rastgele girişten iyi olduğu hiçbir periyotta kanıtlanmadı.** 1 saatte masraf sonrası ortalama sıfır, 4 saatte sıfıra yakın. Haftalık ve günlük kazancın çoğu yükselen piyasa ve uzun taşımadan.
- En çok katkı, 1.00 sonrası üst periyot stopundan; rastgele girişleri de aynı ölçüde iyileştiriyor.
- Rıdvan bunu bilerek gösterge ve taramanın yine de kurulmasına karar verdi.

| Aşama | Sonuç | Dosya |
|---|---|---|
| 1. Dip tanımı | Seçildi (geri çekilme sonradan %38,2 oldu) | `README.md` |
| 2. 10 hissede sistem | Rastgeleyi geçemedi | `SISTEM.md` |
| 3. BIST100 + S&P 500 | Geçemedi | `GENIS.md` |
| v2 (2011–2018) | Geçiş şartı sağlanmadı | `V2.md` |
| v3 gösterge ve tarama | Kuruldu | `TARAMA.md`, `PLAN5.md` |

**Dokunma:** sınav hisseleri (BIST100 dışı ve S&P 400) hiç açılmadı; yalnız tek seferlik son sınav için.
**Ders:** girişten önceki barları içeren rastgele taban (±250 bar) dip sistemlerini haksız yere iyi gösterir; tabanı önce avantajsız yapay fiyatta sına.

## Çalışma notları
- Rıdvan grafiği **24 saat** görünümünde izler. ABD hissesini TradingView aracıyla kontrol ederken `session: "24h"`. Python verisi (Yahoo) gece barı içermez; seviyeler farklı çıkabilir.
- İki Pine dosyası yalnız dip penceresi, dipteki 2 ATR şartı, ad, seviye rengi ve tablo yerinde ayrılır (`test_tarama.py` denetler). Kural değişince ikisi, `tarama.py` ve `TARAMA.md` birlikte güncellenir; kısa addaki sürüm (v18) artırılır.
- `dip_test.py` içindeki `bul` bütün eski araştırmanın temeli; davranışını değiştirme.
- Yeni sürümden sonra Rıdvan göstergeyi kaldırıp yeniden ekler ve adındaki sürüme bakar; telefon eski sürümde kalabiliyor (nedeni bulunamadı, bilgisayar tarayıcısı denenecek yol). Kural değiştiyse Casper alarmı yeniden kurulur.
- Kural denetimi birkaç bin girişle yapılır (Rıdvan'ın isteği). Küçük görünüm değişiklikleri biriktirilip tek yüklemede gönderilir.
- Yanıt: Türkçe, kısa, en önemli nokta önce; her adımın sonunda küçük tablo ve onay.

```bash
python3 -m pytest -q casper                                  # testler
python3 casper/tarama.py <klasör>                            # veriyi indirir, taramayı yazar
python3 casper/arastirma/denet.py <aynı klasör> 25           # kural denetimi, birkaç bin giriş
```
`arastirma/` altındaki öteki betikler 23.12.2026 stop, kademe, 20 bar ve aynı dip denemeleridir. Kayıt için saklandı; ara veri dosyaları ve yolları bu repoda yoktur, düzenlemeden çalışmaz.

## Açık kalanlar
- **TradingView'e yüklenmeyi bekleyen v18** (Rıdvan, 30.12.2026: sonraki büyük ya da toplu güncellemeyle; TradingView v17): açık bar dibe değdiği an dip etiketi ve tablo turuncu "Dip kırıldı, kurulum bar kapanınca iptal" yazar. Açık plan sürerken yazı yalnız yeni kurulumdan söz eder. Hesap ve al/sat kuralları kapanmış barla, değişmedi.
- **v17 (29.12.2026'da Rıdvan'ın isteğiyle TradingView'e yüklendi; `main`'de v16):** açık plan sürerken kırılan yeni kurulumda 0.618 ve 0.786 da çizilir · normal Casper'ın seviyeleri açık pembe (`#FF80D5`; Rıdvan grafiğinde kullanmadığı bir renk istedi), Casper Yakın turkuaz kalır. Al/sat kuralları değişmez.
- **v16 (Rıdvan'ın onayı, 28.12.2026):** "Geçmiş işaretler" kapalıyken eski çizgiler de gizlenir · ÇIK haftanın/ayın son kapanışında · 1.00 haberi değdiği an · 1.00 sonrası stop adında "(haftalık kapanış)" ya da "(aylık kapanış)" · 40 haftadan kısa geçmişte haftalık yön "bilinmiyor" · Telegram özeti ve rapor grafikte açık kalan eski planı yazar (`tarama.py` › `acik_plan`).
- **Uygulanmayacak (Rıdvan, 28.12.2026):** 1.00 sonrası stopu girişe çekmek ya da günlük kapanışla çalıştırmak.
- Renkler: bütün stoplar ve "1 porsiyon sat (hassas)" etiketi iki göstergede de kırmızı; öteki seviyeler `SEVIYE` rengiyle çizilir.
- Casper alarmı yok (28.12.2026'da bakıldı); ÇIK ve 1.00 haberi ancak grafikte "Any alert() function call" alarmı kurulursa gelir.
- Aynı dip kuralı ve 20 bar gece barlarıyla test edilmedi. 15 dakika hiç test edilmedi.
