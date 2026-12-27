# F — Bağımsız denetim (27.12.2026)
**Hüküm: taslak bu haliyle sunulmamalı; 5 düzeltmeyle sunulabilir.** Dip limitinde küçük, gerçek görünen bir işlem kenarı var. Ama gün ağırlığında zayıf, masrafa çok duyarlı ve taslaktaki portföy getirisi uygulanabilir emir düzeninin üstünde. 10 hisse için tek başına kazanç yolu değil.

Sıra: kural önce taslak açılmadan kendi kodumla yazıldı (`veri.py`, `kural.py`), taslak sonra okundu. Diğer: `son2.py`, `port2.py`, `fib.py`, `fib2.py`, `ek.py`.

## 1. Kuralın kendi sayılarım (net, gidiş-dönüş %0,30; t hafta kümeli)
| ABD, ON hariç | n | işlem başı | t | GÜN ağırlıklı | t |
|---|---|---|---|---|---|
| son evren, ciro ≥2 mn$, 2016–21 | 1765 | +1,19 | 3,2 | +0,24 | 0,8 |
| son evren, ciro ≥2 mn$, 2022+ | 2643 | +0,56 | 2,3 | +0,40 | 1,5 |
| son evren, ciro ≥20 mn$, 2022+ | 1366 | +0,72 | 2,6 | +0,25 | 0,9 |
| bütün ABD, ciro ≥20 mn$, 2022+ | 3030 | +1,00 | 3,7 | +0,44 | 1,8 |

- **Kazanç kümeli:** 2022+ toplam kârın yarısı en iyi 10 günden (ciro ≥2 mn$). 30'dan çok dolum olan 13 günde ortalama +3,0; o günlerde 10–20 yer hepsini alamaz.
- **Piyasa hareketi değil:** aynı sürede IWM düşülünce 2022+ +0,69 (son evren).
- **Dolum hassas:** limitin %0,3 altına geçme şartıyla son evren 2022+ +0,29 (t 1,1).
- **Kenar limitten, IBS'ten değil:** aynı gün, aynı trend/oynaklık, IBS ≥0,20 hisselere fark +0,41 (t 1,2). Limit yerine açılıştan alışa fark +1,06 (t 3,8).
- Kötü %5 işlem yaklaşık −%13; en kötü −%75 (gece/haber boşluğu). Bilanço günleri veride yok, ayrılamadı.
- Hayatta kalma: bugün işlem gören hisseler; batan ve borsadan çıkanlar yok. Her 100 işlemde bir −%60'lık kayıp, ortalamadan 0,6 puan siler, yani kenarın çoğunu.

## 2. Portföy, 2022+, ciro ≥20 mn$ (6 tekrar medyanı; IWM: yılda %3,6, düşüş −%28)
"Hepsi" = bütün sinyallere emir, dolanlar yer kalana dek alınır (nakitten çok emir ister). "Emir" = yalnız boş yer kadar emir; nakit hesapta uygulanabilir olan budur.
| Evren | N | düzen | yıllık %0,30 | yıllık %0,60 | düşüş (%0,30) | yatırılan pay |
|---|---|---|---|---|---|---|
| rastgele (yeni+son) | 20 | hepsi | 12,3 | 6,0 | −16 | %22 |
| rastgele | 20 | **emir** | **6,5** | **2,3** | −12 | %16 |
| rastgele | 10 | emir | 4,9 | −0,3 | −22 | %20 |
| bütün ABD | 20 | emir | 8,8 | 3,7 | −17 | %19 |
| ON (ABD 5), ciro şartsız | 5 | emir | 4,1 | – | −5 | %2 |
Boştaki paranın faizi katılmadı. Bütün ABD listesinde elle seçilmiş oynak hisseler var; rastgele evren daha dürüst.

## 3. Madde kararları
| # | Karar | Gerekçe ve düzeltme |
|---|---|---|
| 1 | DOĞRULANDI (kısmen kendi verimle) | Fib düzeltme çizgisi − kaydırılmış çizgi farkı 6 grupta −0,019…+0,028 ATR, hepsi \|t\|<0,7. Kesişim puanını yeniden kodlamadım; A ve C raporlarına dayanır. "En az 1 ATR ara" sınanmadı, okunabilirlik tercihi diye yazılmalı |
| 2 | DEĞİŞTİRİLMELİ | İşlem başı kenar var; "t 4,4" rastgele girişe farktır, net getirinin t'si 3,5. Gün ağırlıklı +0,40 (t 1,5) ve sıkı dolum +0,29 (t 1,1) yanına yazılmalı. "Kanıtlı kural" değil "gölge adayı" |
| 3 | DEĞİŞTİRİLMELİ | Kendi zigzagımla son evren: +1,83 (n 221) / +0,76, fark +1,07, **t 1,7**; yeni evren t 2,1. Uzatma çizgisine doğrudan alış (S3): +0,012 ATR, t 0,4; kendi sınavlarında da t 1,0 ile KALDI. Öncelik değil: yer yetmezse eşitlik bozucu + gölge etiketi |
| 4 | DEĞİŞTİRİLMELİ | "SMA200 altında alış yok" kazançla gerekçelenemez: 2022+ son evrende alttakiler gün ağırlıklı +0,71 (t 3,1), üsttekiler +0,40. ON'da trend şartı dışındakiler +0,33 (t 0,3, n 88), kuralda +2,65. Risk tercihi olarak kalabilir. "Hisseye özel yöntem yok" bende sınanmadı |
| 5 | DEĞİŞTİRİLMELİ | Bu kuralda 1 ATR stop da zararlı: rastgele evren 2022+ stopsuz +0,65; 0,15 ATR −0,12; 1 ATR +0,25; 2 ATR +0,50; 3 ATR +0,62. Doğru sayı 3 ATR. Merdivenle çelişki için bkz. 4 |
| 6 | DEĞİŞTİRİLMELİ | Geniş liste gereği DOĞRU (ON 2022+ 57 işlem, yılda ~11). "~%12" yalnız "hepsi" düzeninde; uygulanabilir düzende ~%6,5, masraf %0,60 ise ~%2. N=10'da −%22…−%31 düşüş |
| 7 | DOĞRULANDI | Emir başı net %, sahte seviye farkı; gün ağırlıklı ortalama da eklenmeli (karneyi yeniden kodlamadım) |
| 8 | DEĞİŞTİRİLMELİ | 8 hafta kenarı ölçmez: işlem std'si %8,4; gerçek kenar +1,0 ise t=2 için ~280, +0,5 ise ~1.100 işlem gerekir. Bütün sinyaller alınsa 8 haftada ~90 dolum olur (kümelenme gereği artırır). 8 hafta yalnız dolum, kayma ve iş yükünü sınar; para büyütme ölçütü ayrı yazılmalı |

**Ön kayıt:** dosya saatleri tutarlı. SON_SINAV.md 14:26:01,227 → ilk `son/` verisi 14:26:02,8 → `son.py` 14:26:33,6 → çıktı 14:28:41. Dosya saati sonradan değişmediğini kanıtlamaz. Hisseler yeni, dönem yeni değil: 2016–2026 günleri kuralı bulurken kullanıldı.
**Taslak saklıyor:** 5 ön kayıtlı testin 2'si KALDI: S1b (yükseliş − duraklama, t 0,5) ve S3 (uzatma çizgisi, t 1,0). Sunumda yazılmalı.

## 4. Eksik ve amaca aykırı noktalar
1. **Merdiven çatışması:** yeni alışa 1 s / 4 s merdiven uygulanırsa sıkı stop gibi davranıp kenarı yiyebilir (merdivenin kendisi ölçülmedi). Ayrı "dip limiti" cebi ve 3 ATR stop gerekir; bağlayıcı kural değişikliği olduğundan yatırımcıya sorulmalı.
2. **Risk-off:** kendi kuralı alımı yasaklıyor; taslak bunu dip limitiyle birleştirmemiş.
3. **Gerçek masraf** yazılmamış. Masraf %0,30'dan %0,60'a çıkınca getirinin yarıdan çoğu gidiyor; ilk ölçülecek şey bu.
4. **BIST:** 2022+ işlem başı +2,09 ama gün ağırlıklı +0,22: kanıt yok, BIST'e parayla açılmamalı.
5. **Net fiyat isteği** tek çizgiyle karşılanır; bunun kazancı artırmadığı açık söylenmeli.

## 5. Ben ne önerirdim?
**10 hisse, bugün:** kurala uyan emir yok. 9'u SMA200 altında; THYAO üstte ama IBS 0,25 ve ATR %2,7. Emir uydurulmamalı.
1. Eldeki pozisyonlar: hisse başına bir alış, bir satış çizgisi; mevcut stop merdiveni aynen. Çizginin görevi emir netliği.
2. 10 hissede kural her akşam taranır; sinyal çıkarsa gölgeye yazılır (yılda ~11). Tek başına gelir kaynağı sayılmaz.
3. Asıl deneme geniş ABD listesinde: ciro ≥20 mn$, fiyat ≥2 $, 20 yer × %5, boş yer kadar emir, 3 ATR stop, bilanço öncesi emir yok (bu son şart sınanmadı).
4. 8 hafta gölge: gerçek dolum ve masraf ölçülür. Masraf %0,30'u aşarsa bırakılır. Sonra küçük para; büyütme yalnız en az ~300 işlem sonunda (gölge + gerçek) ve gün ağırlıklı ortalama artıdaysa.
5. Fib uzatma etiketi ayrı sütunda biriksin; seviye puanı almasın.

## Zayıf noktalarım
Günlük barla dolum varsayımı; delist verisi yok; bilanço günü yok; merdiven ve bölge puanı yeniden kodlanmadı; portföyde 6 tekrar. IBS'siz, trendsiz ve farklı derinlikli varyantlar denendi, hiçbiri kural olarak seçilmedi.
