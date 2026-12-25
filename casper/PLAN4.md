# Casper v2, 1. aşama: geliştirme planı (testten önce yazıldı)

**Veri:** 3. adımın 575 hissesi (BIST100 + S&P 500, banka/alkol hariç), yalnız **2010-2018**. 2019 sonrası bu aşamada hiç yüklenmez. İşlemler 2011'den başlar (12 aylık getiri için). Bu dönem v1'de toplu olarak görüldü; bu yüzden burası geliştirme, kanıt değil.

## Katmanlar (sırayla eklenir)
| Kod | Kural |
|---|---|
| K0 | v1: onaylı dip, P1 üstünde kapanış, L1 stop, yükselen dip, 1.00'de 1 porsiyon |
| K1 | + SPY / XU100 kapanışı 200 günlük ortalamanın üstünde |
| K2 | + 12 aylık getiri (son 21 gün hariç) o gün pazarının en güçlü %30'unda |
| K3 = v2 | + son tamamlanmış haftalık kapanış 40 haftalık ortalamanın üstünde |

## İyileştirmeler (v2'ye tek tek)
- **haftalik_stop:** 1.00'e ulaşınca günlük stop donar, stop haftalık yükselen dible taşınır, haftalık kapanışla çalışır.
- **hacim:** giriş barı hacmi ≥ önceki 20 günün ortalamasının 1,5 katı.
- **sig:** D ≥ 52 haftalık zirvenin %70'i.
- **bilanço:** geçmiş bilanço tarihleri elde yok; sınanamaz, 4. aşamada ileriye dönük uygulanabilir.

## Portföy
Pazar başına ayrı. İşlem riski özsermayenin %1'i, hisse ağırlığı en çok %20, en çok 10 hisse, kaldıraç yok, aynı gün çok sinyal varsa 12 aylık getirisi yüksek olan önce. Kısmi satış parası işlem kapanana kadar bekletilir. Nakit faizsiz. Masraf %0,2.

## Karşılaştırma
- **Al-tut:** aynı hisseler eşit ağırlık, aylık dengeleme.
- **Casper'ın katkısı:** her Casper girişine karşı, aynı gün aynı filtreleri geçen rastgele başka bir hisseye aynı ATR geometrisi ve aynı çıkışla giriş. Aynı gün olduğu için 3. adımdaki "önceki düşüş" yanlılığı yok. Önce yapay fiyatta sıfır verdiği doğrulanır. Portföy düzeyinde 200 rastgele tekrar.
- Yan bilgi: aynı hissede, filtrelerin geçtiği rastgele başka gün.

## Karar
- Katman: Sharpe'ın iki pazar ortalamasını düşürüyorsa çıkarılır.
- İyileştirme: v2'ye göre işlem başına fark (stop için eşli, filtre için geçen − elenen) t ≥ 2 ve iki pazarda artı ise eklenir.
- **2. aşamaya geçiş:** iki pazarda da Sharpe al-tuttan yüksek **ve** Casper'ın katkısı (işlem başına R farkı) iki pazarda artı. Yoksa durup bildiririm.
