# Pozisyon Güncelle formu: yardım

> Telefondan en hızlı yol: Cockpit → Portföy → **✍️ İşlem Gir** (docs/islem/). Aynı iş akışını çalıştırır; ilk kullanımda
> yalnız bu repoda "Actions: Read and write" izinli bir fine-grained GitHub anahtarı ister (cihazda şifreli saklanır).

Formlar: **Portföy Güncelle** (ABD, $, ABD saati) ve **Pozisyon Güncelle BIST** (₺, TR saati). Alanlar aynı.

## Tek işlem

| İşlem (action) | symbol | quantity | price |
|---|---|---|---|
| buy / sell | hisse kodu | adet | işlem fiyatı |
| deposit / withdraw | boş | tutar | boş |
| dividend (temettü, net tutar; getiriye sayılır) | hisse kodu | tutar | boş |
| watch_add / watch_remove | hisse kodu | boş | boş |
| watch_set (yalnız ABD) | virgüllü liste, ör. `CRWD,NOW` | boş | boş |
| zone_below | hisse kodu | boş | bu fiyata **inince** alarm |
| zone_above | hisse kodu | boş | bu fiyatı **geçince** alarm |
| zone_clear | hisse kodu | boş | boş (bölge alarmlarını siler) |
| trail_off / trail_on | hisse kodu | boş | boş (takip eden stopu kapatır/açar) |
| stop_reset | boş = hepsi, ya da hisse kodu | boş | boş (yalnız kapanışla kırılmış stopları kapanış − 2×ATR'ye yeniler) |
| undo | boş | boş | boş (son işlemi geri alır) |

- **commission:** buy/sell komisyonu; boşsa 0.
- **date:** işlem tarihi `YYYY-AA-GG`; boşsa bugün.
- **confirm:** fiyat son fiyattan %15'ten fazla sapıyorsa kayıt yazım hatası sayılıp durdurulur; doğruysa kutuyu işaretle.

## Toplu giriş (batch)

Doluysa yukarıdaki tekil alanlar yok sayılır. İşlemler `;` ya da satır sonuyla ayrılır; biri hatalıysa **hiçbiri** kaydedilmez.

```
buy T adet fiyat [komisyon]
sell T adet fiyat [komisyon]
deposit tutar
withdraw tutar
dividend T tutar
watch_add T
watch_remove T
zone_below T fiyat
zone_above T fiyat
zone_clear T
trail_off T
trail_on T
```

İsteğe bağlı tarih: satırın herhangi bir yerine `@YYYY-AA-GG` (yoksa bugün).

Örnek: `buy AAPL 10 230.5; sell MSFT 5 410 1.5 @2026-11-27; deposit 1000`
Ondalık ayırıcı nokta (`230.5`).
