# Casper taraması ve göstergesi (v3)

İzleme amaçlıdır. 8 Ocak 2027'ye kadar mevcut kurallar, plan ve alarmlar değişmez.

## Durum
| Parça | Nerede |
|---|---|
| Tarama | `casper/tarama/son.md` (özet), `casper/tarama/son.csv` (tamamı) |
| Gösterge | TradingView › Göstergeler › My scripts › **Casper** (kaynak: `casper/casper.pine`) |

```bash
python3 casper/tarama.py <çalışma klasörü>
```

## TradingView'de tarama (Pine tarayıcısı)
Normal hisse tarayıcısı (`/screener`) kişisel gösterge çalıştırmaz; `tradingview.com/pine-screener` çalıştırır.
1. Grafikte Göstergeler › My scripts › **Casper** yanındaki yıldıza bas.
2. Ürünler › Tarayıcılar › **Pine** sayfasını aç.
3. Kaynak: S&P 500 için endeks sekmesinden **S&P 500**; BIST için izleme listesi **Casper BIST100** (90 hisse) ya da **Casper BIST Tümü** (608 hisse). Gösterge: **Casper**. Periyot: 1 hafta, 1 gün, 4 saat ya da 1 saat.
4. Filtre: **"Yeni giriş veya yakın"** = doğru, sonra **Scan**. (Ayrı görmek için "Yeni giriş" ya da "Kırılıma yakın".)

Banka ve alkol üreticileri bu filtrelere takılmaz (gösterge eler). Sütunlar: durum, giriş, güncel stop, 1.00, girişe uzaklık, risk, kazanç/risk, haftalık yön (40 haftadan kısa geçmişte "bilinmiyor"). Rapor ve Telegram özeti, göstergenin hâlâ izlediği eski planı "açık eski plan" diye yazar.
BIST listeleri 22.12.2026 tarihlidir, kendiliğinden güncellenmez (kaynak: `casper/listeler/`). SAHOL, TradingView'de banka sınıfında olduğu için elenir.
Tarayıcı yaklaşık son 500 barı hesaplar; çok eski açık planlar grafiktekinden farklı görünebilir.

## Kurallar
1. **Dip:** son 50 barın dibi, ardından en az 2 ATR yükseliş ve en az %38,2 geri çekilme (23.12.2026'ya kadar %23,6; Rıdvan'ın kararı).
2. **Giriş:** ilk tepe (P1); tetik, onun üstünde kapanış. Giriş çizgisi hep P1'de kalır, kırılım barının kapanışı onu kaydırmaz (alarm kapanışı ayrıca yazar; geçmiş testler kapanış fiyatından alımla ölçüldü). Stop, geri çekilmenin dibi.
   **Aynı dip yeniden kullanılır** (Rıdvan'ın kararı, 23.12.2026): kırılım başarısız olur (ilk stop altında kapanış) ama dip kırılmazsa, dipten sonraki en yüksek tepe yeni giriş, o tepeden sonraki en düşük dip yeni stop olur. Tekrar girişlerin ortalama R'si (ilk giriş / tekrar, 50 bar): haftalık 1,68 / 1,41 · günlük 0,73 / 0,69 · 4 saat 0,15 / 0,11 · 1 saat 0,02 / 0,10. Belirgin üstünlük yok; sinyali %2–8 artırır. Test gece barları olmadan yapıldı.
3. **1.00:** 1 porsiyon sat.
   1.618 geçilince gösterge yalnız sıradaki seviyeyi çizer: 2.618, sonra 3.618, en son 4.236. Bunlar bilgi amaçlı; satış kuralı yok, çıkışı stop belirler (24.12.2026).
4. **Kalan porsiyonlar:** net yükselen dip stopu, kapanışla. Önceki tepenin aşılması aranmaz (Rıdvan'ın kararı, 23.12.2026).
   Net dip: düşüş, son stoptan tepeye yükselişin en az %38,2'si ve en az 2 ATR; kapanış düşüşün yarısını geri almış; dip mevcut stopun üstünde.
   **İki kademeli stop, bütün periyotlarda** (Rıdvan'ın kararı, 23.12.2026): hassas stop altında kapanışta 1 porsiyon (bir kez), normal stop altında kapanışta kalanların hepsi. Hassas dip: düşüş en az 1,25 ATR ve yükselişin üçte biri. İki stop da girilen periyodun kendi grafiğinden okunur; başka periyodun stopu kullanılmaz. 15 dk test edilmedi. Kademe ortalama kazancı yaklaşık onda bir düşürür, kazanan işlemi 1–3 puan artırır.
   Denenip seçilmeyen: her girişe tek genel stop (1 porsiyon 1 saat, kalan 4 saat stopunda). Kademesiz / kendi iki stopu / genel, R, 2024 sonrası: 1 saat 0,02 / 0,02 / 0,07 (piyasadan ayrışmıyor, 1,5R üstü kayıp %9 → %15) · 4 saat 0,17 / 0,15 / 0,15 · günlük 0,31 / 0,29 / 0,21.

   | R · kazanan işlem | Normal | Kademeli | Hepsi hassas |
   |---|---|---|---|
   | Haftalık | 1,88 · %46 | 1,68 · %48 | 1,09 · %45 |
   | Günlük | 0,81 · %37 | 0,73 · %40 | 0,47 · %40 |
   | 4 saat | 0,16 · %37 | 0,14 · %38 | 0,09 · %37 |
   | 1 saat | 0,02 · %34 | 0,02 · %35 | −0,01 · %36 |
   1.00'den sonra günlükte haftalık, haftalıkta aylık dip kullanılır. 4 saat ve 1 saatte kendi periyodu.

## Test: ne eklendi, ne çıkarıldı (PLAN5.md, önceden yazıldı)
| Öğe | Geliştirme | Görülmemiş dönem | Karar |
|---|---|---|---|
| Haftalıkta aylık stop | +2,66R (t 3,5) | +1,20R (t 3,2) | **Eklendi** |
| Günlükte haftalık stop | +0,37R (t 4,2) | +0,51R (t 4,4) | **Eklendi** |
| 4 saatte günlük stop | +0,10R (t 1,4) | −0,03R (t −2,4) | Yok |
| 1 saatte günlük stop | +0,09R (t 1,8) | −0,01R (t −0,1) | Yok |
| Haftalık puan: zirveye yakın + güçlü yükseliş | +1,54R (t 3,4) | +0,39R (t 1,8) | Puan olarak eklendi, zayıf kanıt |
| Günlük puan: derin geri çekilme + 1.00 yakın + güçlü kapanış | +0,30R (t 3,7) | +0,14R (t 1,6) | Puan olarak eklendi, zayıf kanıt |
| 1 saat: sığ geri çekilme | +0,11R (t 2,5) | +0,02R (t 0,3) | Plana göre puana girecekti; tutmadığı için çıkarıldı |
| Piyasa filtresi, hacim, 12 ve 3 aylık güç, haftalık yön, hız, uzama | t < 2 | | Puanda yok; güç sırası ve haftalık yön yalnız bilgi |

Üst periyot stopu rastgele girişleri de aynı ölçüde iyileştiriyor. Kazancı birkaç büyük işlem taşır; tipik (medyan) işlemi biraz kötüleştirir. BIST'te R'ler enflasyonla şişkindir.

## Stop kuralı değişikliği (23.12.2026, `stop_net.py`, `stop_net.csv`)
| Periyot | Eski (tepe aşılınca) R | Yeni (net dip) R | Fark, ilk / son yarı | t | Kazanan işlem | Ortalama taşıma (bar) |
|---|---|---|---|---|---|---|
| Haftalık | 1,32 | 1,94 | +0,91 / +0,31 | 5,4 | %46 → %44 | 65 → 99 |
| Günlük | 0,56 | 0,82 | +0,35 / +0,16 | 5,6 | %40 → %35 | 74 → 123 |
| 4 saat | 0,07 | 0,11 | +0,08 / +0,01 | 1,4 | %37 → %35 | 42 → 52 |
| 1 saat | 0,02 | 0,03 | +0,01 / +0,02 | 0,6 | %35 → %33 | 53 → 65 |

R'ler 20'de kesildi. Artış daha seyrek yükselen, yani daha geniş stoptan ve uzun taşımadan geliyor; giriş sinyalinin avantajını kanıtlamaz. Eşikler 33 birleşimin en iyisi değil, bütün periyotlarda tek kural olsun diye seçildi; veri daha önce görülmüştü.
Aşağıdaki ve yukarıdaki diğer testler eski stopla ve %23,6 geri çekilmeyle yapıldı.

Girişte en az geri çekilme, yeni stopla (R · kazanan işlem):
| Periyot | %23,6 | %38,2 (seçilen) | %50 |
|---|---|---|---|
| Haftalık | 1,94 · %44 | 1,88 · %46 | 1,96 · %48 |
| Günlük | 0,82 · %35 | 0,81 · %37 | 0,82 · %38 |
| 4 saat | 0,11 · %35 | 0,16 · %37 | 0,18 · %38 |
| 1 saat | 0,03 · %33 | 0,02 · %34 | 0,01 · %34 |

## Yakın dönem göstergesi (23.12.2026)
TradingView › My scripts › **Casper - Yakın Dönem** (kaynak: `casper/casper_yakin.pine`). Tek kural farkı: dip son 50 yerine **son 20 barın** dibi. Tablosu sağ altta. Python taraması 50 barda kalır.

| Periyot | 50 bar: sinyal · ort. R · kazanan | 20 bar: sinyal · ort. R · kazanan |
|---|---|---|
| Haftalık | 2.842 · 1,68 · %48 | 5.266 · 1,77 · %46 |
| Günlük | 16.417 · 0,73 · %40 | 27.218 · 0,69 · %39 |
| 4 saat | 6.706 · 0,15 · %38 | 10.240 · 0,11 · %37 |
| 1 saat | 22.940 · 0,02 · %35 | 34.408 · 0,00 · %35 |

Kademeli stopla, asıl göstergedeki hesapla (`sn.kademe`), işlem başına +20R'de kırpılmış, piyasa payı ayrılmamış. Sinyal %50–85 artıyor, haftalık dışında işlem başına sonuç düşüyor.

**Açık plan sürerken yeni kurulum (23.12.2026):** iki gösterge de yeni dibi, girişi, stopu ve 1.00'i noktalı, biraz soluk çizgiyle ve tabloda gösterir (açık planın çizgileri kesik ve tam renk; yeni giriş kırılınca onunkiler de kesik olur); kırılımda soluk "yeni giriş" etiketi çıkar. Açık planın stopu ve satışları değişmez, yeni kurulum ayrıca takip edilmez ve alarm vermez. Yeni stop altında kapanınca biten seviyeler kalkar; dip kırılmadıysa yerine aynı dibin yeni seviyeleri gelir. Göstergeler grafikte açık olan bütün barları sayar (24 saat görünümünde gece barları dahil).

## Sinyalin gücü (görülmemiş dönem, masraf dahil)
| Periyot | Sinyal | Casper R | Aynı anda rastgele hisse R | Fark | t | Kazanan işlem |
|---|---|---|---|---|---|---|
| Haftalık | 1.947 | 2,15 | 2,19 | −0,04 | −0,2 | %46 |
| Günlük | 10.390 | 0,97 | 1,11 | −0,15 | −2,4 | %41 |
| 4 saat | 3.188 | 0,11 | 0,07 | +0,04 | 0,6 | %36 |
| 1 saat | 10.990 | 0,00 | −0,02 | +0,02 | 0,9 | %34 |

**Hiçbir periyotta giriş sinyali rastgele hisseden kanıtlanır biçimde iyi değil.** 1 saatte masraf sonrası kazanç sıfır. Haftalık ve günlük R'lerin çoğu yükselen piyasa ve taşıma süresinden geliyor. Güncel endeks üyeleri kullanıldığı için sayılar iyimser.

## Gösterge denetimi
`pine_denet.py`: TradingView çıktısıyla Python 14 planın 12'sinde aynı bar, stop ve çıkışı verdi (RKLB 1D, THYAO 1h, CRWV 4h, BIENY 1W). Kalan 2'si CRWV 4 saatte bir bar farklı; Yahoo'nun saatlik kapanışları TradingView'den sapıyor. Uyuşmazlıkta gösterge esas alınır. Denetim sütunları (`k_…`) tarayıcıyı kalabalıklaştırdığı için kaldırıldı; `pine_denet.py` göstergenin 1.0 sürümünün çıktısını ve eski stopu denetler. Yeni stop (sürüm 4.0) RKLB günlükte 7 stop seviyesinin 7'sinde `stop_net.py` ile aynı çıktı.

## Sınırlar
- 4 saat ve 1 saat testi yalnız son iki yıl; testte BIST barları Yahoo saatiyle (09:30 başlangıç), taramada TradingView saatiyle.
- Üst periyot stopu tetiklenince ÇIK, haftanın (haftalıkta ayın) son barının kapanışında çıkar; hafta tatille erken biterse sonraki barda.
- Haftalık puandaki 52 hafta zirvesi göstergede haftalık, taramada günlük bardan hesaplanır; sınırda 1 puan oynayabilir.
- Tarama bilanço tarihini bilmez.

**Yaz saati düzeltmesi (23.12.2026):** `genis_veri.py` ABD saatlik zamanlarına tek ofset ekliyordu; yazın barlar bir saat erken görünüyor, 4 saatlik barlar TradingView'den farklı bölünüyordu. İndirme artık borsanın saat dilimini kullanıyor. Eski 4 saat testleri kaymış veriyle yapıldı; yeni stopun ortalaması düzeltilmiş veride 0,16 yerine 0,17R.
