# B — Salınımdan para kazandıran, yalnız alış kural

**Sonuç:** Rastgele girişten sınavda da ayrılan tek aile "yükselen trendde sert düşüş gününün ertesi günü, 1 ATR aşağıya tek fiyat limit alış; ilk yükselen kapanışta çık". Kenar yalnız oynak hissede (ATR ≥ %4,5) işe yarar büyüklükte. Büyük ABD hisselerinde maliyet sonrası yok. BIST'te gösterilemedi (2024'ten beri ~0). Kırılım alımı rastgele girişi geçmedi.
**Bugün (24–25.12.2026 kapanışı) 10 hissenin hiçbirinde emir yok:** 9'u trend şartını sağlamıyor; THYAO sağlıyor ama IBS 0,25 (<0,20 gerekir).

## Kural K1 (ana)
| | |
|---|---|
| Ön şart (kapanışta) | Kapanış > SMA200 ve EMA50 > SMA200; IBS = (kapanış−dip)/(tepe−dip) < 0,20 |
| Alış | Ertesi gün, tek günlük limit = **kapanış − 1 × ATR14**. Dolmazsa iptal, ertesi akşam yeniden hesapla |
| Satış | Önceki güne göre **yükselen ilk kapanış** (dolum günü dahil) → ertesi açılışta sat. Azami 10 gün |
| Stop | 3 ATR stop sonucu bozmadı (oynak ABD: %1,33 → %1,26). Stop merdiveni aynen geçerli; birlikte ölçülmedi |
| Uygulanmaz | Trend şartı yoksa; ATR < %4,5; 200 günlük geçmişi olmayan yeni hisse |

K2: RSI2 < 10, aynı limit, çıkış kapanış > EMA5. K3: K1'in 0,5 ATR'lik sık dolan hali.

## Sınav (2022+, net %, işlem başına)
"Fark" = aynı hisse, aynı yıl, aynı filtre ve çıkışla rastgele gün girişine göre.

| Grup | Kural | n | net | medyan | isabet | gün | fark | t fark | kötü %5 |
|---|---|---|---|---|---|---|---|---|---|
| Oynak ABD (81) | K1 | 691 | +1,33 | +1,63 | %60 | 3,9 | +1,36 | 2,7 | −13,2 |
| | K2 | 263 | +2,51 | +3,00 | %64 | 7,0 | +2,89 | 2,4 | −19,6 |
| | K3 | 2190 | +0,75 | +1,22 | %58 | 3,8 | +0,72 | 2,2 | −14,5 |
| BIST100 (86) | K1 | 1484 | +0,95 | +0,98 | %61 | 3,8 | +1,01 | 1,8 | −9,1 |
| | K2 | 546 | +1,43 | +2,37 | %66 | 6,7 | +1,61 | 2,8 | −11,8 |
| | K3 | 4458 | +0,51 | +0,75 | %60 | 3,7 | +0,50 | 1,6 | −7,7 |
| S&P (145) | K1 | 2226 | +0,09 | +0,42 | %57 | 3,8 | +0,19 | 1,5 | −5,9 |
| | K2 | 987 | +0,40 | +1,07 | %63 | 6,8 | +0,57 | 2,1 | −8,8 |
| | K3 | 5664 | +0,03 | +0,36 | %57 | 3,7 | +0,09 | 1,0 | −5,5 |
| ON (10) | K1 | 88 | +1,54 | +0,97 | %64 | 3,8 | +1,10 | 1,5 | −7,5 |

- Geliştirmede K1 farkı: oynak +2,19 (t 3,7), BIST +0,83 (2,4), S&P +0,30 (3,7). Sınavda oynak ve S&P'de kabaca üçte bir küçüldü.
- **Oynaklık (K1, sınav):** ABD ATR ≥ %4,5 fark +1,32 (t 2,9), altı +0,20 (1,6). BIST ≥ %4,5 fark +2,19 (1,8), altı +0,25 (1,1).
- **Yıllar (K1 farkı):** oynak ABD 2022 −0,46, sonra +0,73 / +1,62 / +1,70 / +1,48. BIST 2022–23 +1,11 / +2,26, sonra +0,05 / +0,31 / +0,33.
- **VIX:** tutarlı filtre çıkmadı (S&P'de 20–30 arası geliştirmede en iyi, sınavda eksi). Kullanma.
- **ON hisseleri (K1):** RKLB 12 işlem +5,9; SGML 12, +2,8; THYAO 27, +2,4; SASA 8, +2,3; MIATK 16, +0,4; SMRTG 6, −1,7; BIENY 5, −5,8 (en kötü −26,8); UAMY ve WYFI 1'er zarar; CRWV 0. Hisse bazında hüküm için çok az.

## Portföy (sınav, yıllık % / en büyük düşüş % / Sharpe / piyasada %)
| Grup | K1, 5 poz. | K1, 10 poz. | K2, 5 poz. | K3, 5 poz. | Al-tut |
|---|---|---|---|---|---|
| Oynak ABD | 20,0 / −28 / 0,91 / 23 | **15,5 / −16 / 1,03 / 15** | 10,9 / −29 / 0,59 / 19 | 17,6 / −61 / 0,64 / 47 | 8,9 / −61 / 0,42 |
| BIST100 | 1,7 / −34 / 0,18 / 34 | 3,1 / −23 / 0,26 / 24 | 8,8 / −22 / 0,55 / 27 | 14,1 / −35 / 0,67 / 59 | **46,6 / −35 / 1,51** |
| S&P | 7,2 / −18 / 0,54 / 46 | 4,0 / −16 / 0,42 / 36 | 7,7 / −19 / 0,55 / 46 | 1,9 / −30 / 0,19 / 61 | **11,7 / −21 / 0,74** |
| ON | 5,4 / −7 / 0,80 / 4 | 2,7 / −4 / 0,80 / 2 | 2,3 / −6 / 0,45 / 3 | 16,9 / −17 / 1,22 / 13 | 47,7 / −59 / 1,28 |

BIST ve S&P'de al-tut her kuralı geçti. Yalnız 10 hisseyle K1 yılda ~18 işlem verir; geniş oynak listede ~100–125. Nakit getirisi ve temettü sayılmadı.

## Boy önerisi
Ağırlık = **en küçük(%10; 0,5 / ATR%)**: ATR %5 → sermayenin %10'u, %7 → %7, %10 → %5. Oynak ABD'de en büyük düşüş −16'dan −12'ye indi, Sharpe aynı (1,02), yıllık getiri 15,5'ten 10,5'e indi. Yani boy riski azaltır, kenarı artırmaz.

## Dolum
- Emir günlerinin yalnız %4–15'inde limit doldu (ON, 2022+). Dolmayan emir normaldir.
- Geçme şartı 0 / 0,02 / 0,05 ATR (oynak K1): +1,51 / +1,33 / +1,03. Maliyet tek yön %0,30'da +1,03.
- Saatlik veri: oynakta dolumların %100'ü görüldü. Limit yerine dolum saatinin kapanışından alınsa net +1,70 → +1,04 (n 373). BIST'te %97; aynı dönemde K1 zaten −0,16 (n 464).

## Yöntem ve zayıf noktalar
- K1 sıralamanın birincisi; K2 (7.) ve K3 (11.) çeşitlilik için, elle seçildi.
- Yaklaşık 333 varyant × 3 grup denendi. Sınavda oynak K1 t'si 2,7; üç kural ve dört grup birlikte düşünülürse kesin kanıt değil, umut veren bulgu.
- İlk taramanın kıyası hatalıydı (yapay fiyatta t ~7 veriyordu); düzeltildi, tarama yenilendi. Gün içi de rastgele yürüyen fiyatta K1 farkı S&P −0,10, BIST −0,53, oynak −0,20 (artı yok).
- `yapay_g` (gün karıştırma) limit kurallarında sıfır vermez: gün içi dönüşü saklar. Kenarın bir kısmı dolum gününün kendi dönüşüdür.
- Sınav betiği ilk çalıştırmada S&P tablosundan sonra raporlama hatasıyla durdu; yalnız o düzeltildi, ayar değişmedi.
- **Hayatta kalma yanlılığı:** bugünkü üyeler. OYNAK listesi bugün bilinen adlardan elle seçilmiş; dipten alış batanları görmez, gerçek sonuç daha düşük olabilir.
- Aynı gün başka hisselerle kıyas yapılmadı; bilanço günü ayrılmadı; EMA/Kijun/düzeltme seviyeleri geliştirmede ilk sıralara girmedi, sınava alınmadı.

Betikler: `motor.py`, `tara.py`, `tani.py`, `derin.py`, `saat.py`, `dondurma.md`, `sinav.py` (kayıt `sinav.log`), `portfoy.py`, `bugun.py`.
