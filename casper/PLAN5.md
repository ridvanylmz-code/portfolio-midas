# Casper v3: tarama ve gösterge için iyileştirme planı (sonuçlardan önce yazıldı)

Rıdvan'ın kararı: tarama ve gösterge her durumda kurulacak (haftalık, 4 saat, 1 saat; günlük de ana sinyal olarak kalır). Bu yüzden soru "geçti mi" değil, "hangi sinyal daha iyi, hangi stop daha iyi".

## Sabit kalan (Rıdvan'ın yapısı)
Dip (50 bar, 2 ATR, %23,6), P1 üstünde kapanış, L1 stop, yükselen dip, 1.00'de 1 porsiyon.

## Stop seçeneği
1.00'den sonra stop kendi periyodunda mı, bir üst periyodun yükselen dibinde mi (1h→1D, 4h→1D, 1D→1W, 1W→1M)?
Geliştirme döneminde eşli R farkı t ≥ 2 ise üst periyot.

## Puan: girişte bilinen 12 özellik
mom (12 ay−1 ay getiri sırası) · mom3 (3 aylık getiri sırası) · hafta (haftalık kapanış 40 haftalık ortalama üstünde) · piyasa (endeks 200 gün üstünde) · zirve (52 haftalık zirveye yakınlık) · sig (P1'den geri çekilmenin sığlığı) · ralli (P1−D, ATR) · ko (1.00'e kazanç/risk) · hacim (giriş barı / 20 bar ortalaması) · guc (giriş barının kapanış yeri) · hiz (D'den girişe bar sayısının azlığı) · uzama (kapanışın P1'i az aşması)

Her özellik geliştirme döneminde ikiye ayrılır (medyan; ikili olanlarda var/yok). Ölçü: R − aynı barda rastgele hisse R'si, üst yarı − alt yarı. **|t| ≥ 2 olanlar puana girer** (yönü veri belirler), her biri 1 puan. Hiçbiri geçmezse puan yok, yalnız bilgi sütunu olur.
12 özellik × 4 periyot = 48 deneme; şansla yaklaşık 2 tanesi geçer.

## Dönemler
| Periyot | Geliştirme | Doğrulama (bir kez) |
|---|---|---|
| 1W, 1D | 2011-2018 | 2019-2026 |
| 4h, 1h | verinin ilk %60'ı | son %40'ı |

Doğrulamada raporlanan: puanı yüksek ve düşük sinyallerin R'si, rastgele hisseye göre farkı. Sonuç ne olursa olsun olduğu gibi yazılır; doğrulamaya bakıp puan değiştirilmez.
