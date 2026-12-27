---
name: haftalik-analiz
description: Haftalık ya da ara teknik analiz akışı ve kuralları (oturum kartı, yöntem v2.4). "haftalık analiz", "ara güncelleme", hisse listesiyle "güncelle" dendiğinde; ayrıca seviye, porsiyon, stop merdiveni, alarm, Pine, artifact pano ya da `teknik/` altındaki bir iş/soru geldiğinde önce bunu aç. Hisseler: RKLB, CRWV, SGML, WYFI, UAMY · BIENY, SASA, SMRTG, MIATK, THYAO.
---

# Haftalık analiz — oturum kartı (yöntem v2.4)

Normal bir analiz için bu belge yeter; kod yalnız bir şey ters giderse açılır. Tam kural metni (Proje `claude/haftalik-teknik-analiz-yontemi.md`, `claude/salinim_stratejisi.md`) yalnız aşağıdaki özetin cevaplamadığı bir kural sorusunda açılır. Kural dondurma 27.12.2026'da kullanıcı kararıyla kaldırıldı; aşağıdaki kurallar yenisi onaylanana kadar geçerlidir. **Stop merdiveni** 17.12.2026'dan beri bağlayıcı (aşağıda B).

## A. Akış (komutlar)

```bash
git clone https://github.com/ridvanylmz-code/portfolio-midas.git && cd portfolio-midas     # tek kurulum
```
0. **Pozisyon önce:** `python3 teknik/haftalik.py pozisyon --pazar abd --since <son analiz>` (tüm iş akışı günlükleri, önbellek `teknik/is/loglar/`; kesirli adet dahil → `teknik/is/pozisyon_<pazar>.json`) · porsiyon boyları: `db_get data/porsiyon/<pazar>` as_file (pano)
1. **Veri (MCP'siz, 14.12.2026'dan):** mumlar `teknik-data` dalından (`teknik-veri.yml` her gece İst. 01:17 çeker; eskiyse Actions'tan elle çalıştır: `gh api -X POST repos/ridvanylmz-code/portfolio-midas/actions/workflows/teknik-veri.yml/dispatches -f ref=main`, ~2 dk) → `git fetch --depth=1 origin teknik-data && mkdir -p teknik/is/ham && git archive FETCH_HEAD | tar -x -C teknik/is/ham && cat teknik/is/ham/guncelleme.txt` → `python3 teknik/haftalik.py veri --klasor teknik/is/ham` (seans açıksa yarım barı kırpar; `--yarim-tut`). **`get-ohlcv` çağrılmaz**; yalnız dalda eksik sembol varsa o sembol için MCP yedeği. MCP'de genelde 1 batch (close, change, high, low, ATR, pre/postmarket, earnings) + sert hareket ya da bilanço varsa news yeter. Bütçe: günde en fazla 40 çağrı (Premium kotası 50, sıfırlanma saati belgelenmemiş); kota dolarsa Pine `pine-facade/save/next`, alarmlar `pricealerts` API ile Chrome sayfasından.
2. **Karne:** `python3 teknik/haftalik.py puan --pazar abd` (son analiz + birikimli → `teknik/veri/karne_abd.txt`)
3. **Analiz:** önceki `teknik/cfg/<pazar>_*.py` kopyala, yalnız yeni pivotları Edit ile düzelt → `python3 teknik/haftalik.py analiz --pazar abd --cfg teknik/cfg/abd_<YYYYMMDD>.py --tarih <YYYY-MM-DD> [--porsiyon <db_get dosyası>]` → kısa özet; emir adetleri pozisyon + porsiyondan otomatik dolar (fazla adet ilk dirençte "Fazla porsiyonu sat", yarım porsiyondan küçük artık ilk satışa eklenir) + `teknik/is/plan_<pazar>_<tarih>.json` · v2.5 gölge: `analiz` her hisseye `denge` (SAT/AL kapanış eşiği, çapa `teknik/veri/denge_capa_<pazar>.json`) ekler, defterde "Denge (gölge)" tablosu; bilgi amaçlı
4. **Plan düzeltme (küçük Python düzenlemesi, dosya baştan yazılmaz; sonunda `python3 teknik/haftalik.py kontrol --plan <plan> --duzelt`: gevşeyen stopu eskisine çeker, risk-off'ta alım emrini kaldırır, kalan hataları listeler):** `rejim` sonucu + `rejim_kod` (`risk-on`/`nötr`/`risk-off`; analiz EMA'dan önerir, ABD'de VIX, BIST'te ADX/−DI ile düzelt → nakit hedefi bundan, CLAUDE.md › Portföy kuralları); hisse başına `gercek_kosul`, `bilanco`, `notlar` (`gercek` ve `adet` otomatik; gerekirse düzelt; canlı fiyat `canli` yazılırsa geçilmiş alarmlar ona göre elenir); istisnalar (S2 ertelemesi, S3 taşıma, fazla porsiyon); `onceki_sonuclar` (geçen haftanın B/A seviyeleri: `{"<tarih>-<HİSSE>": ["sonuç", "isabet"]}`).
5. **Yayınla:** `python3 teknik/haftalik.py yayinla --plan teknik/is/plan_<pazar>_<tarih>.json` (önce `kontrol` çalışır; hata varsa hiçbir dosya yazılmaz, `KONTROL: TEMİZ` görmeden commit yok) → `python3 -m pytest -q` → `git add teknik docs/teknik && git commit -m "teknik: <PAZAR> haftalık <tarih>" && git pull --rebase origin main && git push origin HEAD:main` (doğrudan `main`; sormadan)
6. **Dış sistemler:**

| İş | Nasıl |
|---|---|
| Pine merdiven | "Claude Stop Merdiveni" (`USER;f2d72a4c9cba4925a7038803c91279a0`), kaynak `python3 teknik/kod/merdiven.py pine` → `teknik/is/merdiven.pine`. Yalnız `merdiven.py` SECIM değişirse: md5 `teknik/veri/merdiven_pine.md5` ile karşılaştır → farklıysa `update-pine-script` + md5 commit. Alarm: hisse başına **tek** alarm, koşul "Any alert() function call" (4 periyodun hepsi; ≤5 sınırına 1 sayılır) |
| Pine | Kaynak repoda üretilir (`yayinla` → `teknik/is/bolgeler.pine`); **`get-pine-script-source` çağrılmaz**. `python3 teknik/haftalik.py pine-kontrol` → DEĞİŞMEDİ ise atla (0 çağrı); DEĞİŞTİ ise `update-pine-script` (`USER;1a93bd48668a4240a5176742bd31f615`, 1 çağrı) → `pine-kontrol --kaydet` → `teknik/veri/pine_son.sha` commit. Grafik eski sürümde kalırsa göstergeyi yeniden ekle |
| Alarmlar (yalnız fark) | `list-alerts` (1 çağrı, dosyaya düşer) → `python3 teknik/haftalik.py alarm-fark --liste <dosya> --pazar abd` → `is/alarm_sil_<pazar>.json` boş değilse **tek** `delete-alert` → yalnız `is/alarm_kur_<pazar>.json`'dakiler için `create-alert` (`resolution 120`, `auto_deactivate true`). Aynı kalan (sembol + yön + fiyat + emir metni) aktif alarma dokunulmaz; çalmış, süresi 8 günden az kalmış ve artık planda olmayan silinir. Kullanıcının kendi alarmlarına (adında `(v2.x` yok) dokunulmaz. BIST: Chrome, `currency-id TRY`; aynı fark listeleri kullanılır |
| Artifact pano + defter (tek akış) | `python3 teknik/haftalik.py pano --plan <plan>` dosya listesini basar → **1 `upload_asset`** (6 dosya: adetli `is/pano_salinim.json`, seviyeler, tahminler, fiyat_yedek, izleme listesi, defter) + **1 `db_list datasets` as_file** → `haftalik.py pano --plan <plan> --yukleme <upload sonucu JSON> --surumler <db_list dosyası> [--porsiyon-surum N]` → `teknik/is/pano_ops.json` → **1 `db_write`** (datasets güncelle + defter + `data/defter_dizin` + `data/porsiyon/<pazar>`). Elle JSON yazılmaz. `fiyat_yedek`: canlı TradingView fiyatı gelmezse pano son analiz fiyatına geçer (yenileme ayarı `dash/settings.updates = day`: pano günde en fazla 1 fiyat çağrısı + grafik başına 1). Projede JSON kopyası tutulmaz |
| Proje (yalnız claude.ai oturumunda, `project_write local_path`) | `teknik/is/defter_<pazar>_<tarih>.md` → `claude/defter/<tarih>_<pazar>.md` · `tahmin_defteri.md` → `claude/tahmin_defteri.md` · `izleme_listesi.md` → `claude/izleme_listesi.md`. Claude Code'da proje yazılamaz → aşağıdaki pano defteri kullanılır |

7. **Kullanıcıya:** karne 3–5 satır · **nakit satırı** (hedef % · mevcut · ilk kademe sonrası · tümü sonrası; `yayinla` basar) · **birlikte hareket** satırı (korelasyon, bilgi; `yayinla` basar) · seviye haritası (B önce) · salınım emirleri · yapılanlar · riskler · kalite kuralları tek satır.

**Yapılmaz:** defteri ya da var olan betiği elle yeniden yazmak · Chrome ile çizim (yalnız eski Claude çizimi temizliği) · hisse başına 5'ten fazla alarm. (Fiyatın zaten ötesindeki alarmları `yayinla` kendisi eler.) `kontrol` hatası susturulmaz: plan düzeltilir; kapının kendisi yanlışsa düzeltmesi testle birlikte ayrı commit olur ve raporda yazılır.

## B. Kural özeti (v2.4)

**Rejim (önce):** ABD risk-on = SPY > EMA89 > EMA233 ve VIX < 20 · risk-off = SPY < EMA89 < EMA233 veya VIX > 25 · diğer nötr. BIST: XU100 aynı EMA kuralı; risk-off'a ek olarak ADX > 40 ve −DI baskın.
**Hisse modu:** Trend = kapanış > EMA21 > 34 > 89, ADX > 25, +DI baskın · Savunma = tersi (−DI baskın) · diğer Bant. **Göreli güç:** güçlü = RS > EMA21(RS) ve 63g RS > 0; zayıf = ikisi de ters.
**Rejim düzeltmesi:** Savunma veya risk-off → destekler bir kademe düşer (KRİTİK→ÖNEMLİ→izleme). Trend + risk-on → dirençler düşer.
**Kesişim puanı (kodda):** Fib düzeltme 1 · uzatma 1,5 · kanal/yelpaze 1 (geometri tavanı 3) · EMA 1 · yapı (tepe/dip, Darvas, boşluk) 1 · hacim/ÇVWAP 1. ÖNEMLİ ≥ 3 ve ≥ 1 bağımsız aile; KRİTİK ≥ 4 ve ≥ 2 bağımsız. Kümeleme 0,3 ATR / %1,5, genişlik ≤ 0,4 ATR. Elliott, Gann, zaman penceresi **yok**. En yakın 5 bölge ana tablo.
**Senaryo yazımı:** olasılık yazılmaz. B (aşağı) önce: tetik = son 3 günün dibi altında kapanış; A: son 3 günün tepesi üstünde kapanış; hedefler bölgelerden. B hedef 1'e her zaman alarm.
**Puanlama (`puan.py`):** dokunma 7 bar; dokunduktan sonra 4 barda 1 ATR beklenen tepki ✓, 0,15 ATR öte kapanış ✗, ikisi yok ½; şans 500 tekrar. Elle ✓/½ yok.

**Salınım (porsiyon dili; tam yemek = 4 porsiyon: 2 çekirdek + 2 ticaret, kenarda 1 nakit):**
- **Sat:** en yakın direnç bölgesi alt = "1 porsiyon sat", ortası = "1 porsiyon daha". Teyit: bölgede 1s RSI 70 / CCI +100 aşağı; 4s çift tepe ikinci porsiyon. Trend modunda hedefte satılmaz, 4s Supertrend(10,2) iz süren stop.
- **Geri al:** limit yok; destek bölgesinde 1s RSI 30 üstüne → yarım, 4s çift dip / EMA34 yukarı / ST yeşil → kalan yarım. Savunmada yalnız KRİTİK destekte ve yarım; yoksa "Yok". Teyit gelmeden bölge altı − 0,15 ATR kapanış → bir alt desteğe taşınır.
- **Sigorta:** satılan bölge üstü + 0,15 ATR kapanış → satılanların yarısını geri al; 1,5 ATR içinde KRİTİK direnç varsa sigorta onun üstüne taşınır.
- **Çekirdek stop:** son KRİTİK destek alt − 0,15 ATR altında kapanış → 1 porsiyon çekirdek sat. **S2:** o gün RSI ≤ 25 veya z ≤ −2,5 ise bir kez ertelenir, ilk direnç altına limit; 5 işlem günü son sınır. Bilanço boşluğunda erteleme yok.
- **S1** satış yalnız dirençte · **S3** kaçırılan emir kovalanmaz, sonraki bölgeye taşınır · **S5** plan gerçek pozisyondan kurulur; plan dışı alım yalnız kaydedilir, fazla porsiyon için dirençte satış önerilir.
- **Filtreler:** R/Ö ≥ 2; bir sonraki dirence 1,5 ATR'den yakın kırılım tetiği yok; bilançodan 2 işlem günü önce 1 ticaret porsiyonu nakde; porsiyon riski ≤ portföyün %1'i; açılışın ilk 15–30 dk kovalama yok; 15 dk sinyal üretmez.
- **Kenardaki porsiyon:** bir alt KRİTİK destekte (ÖNEMLİ ise yarım); Savunma ve risk-off'ta kullanılmaz.

**Stop merdiveni (v2.7, 17.12.2026'dan BAĞLAYICI; kod `teknik/kod/merdiven.py`, araştırma `v27_stop_test.py`):** hisse başına 4 çizgi (yöntem `SECIM`), tetik = o periyodun bar **kapanışı** çizgi altında (fitil sayılmaz).
- 15 dk → yalnız uyarı (satış yok) · 1 s → elde en fazla 2 porsiyon · 4 s → en fazla 1 porsiyon · haftalık (cuma kapanışı; cuma tatilse o haftanın son işlem günü, takvim `merdiven.py` TATIL) → tamamen çık. Satışlar birikimli, her kademe bir kez.
- **Yürürlük:** 4 s ve haftalık stopta yalnız 17.12.2026 ve sonrasında kapanışla oluşan kırılım geçerli; daha önce kırılıp hâlâ altında olan hissede emirler düşmez ("eski kırılım" satırı). Fiyat çizgi üstüne kapanıp yeniden altına kapanırsa normal tetik (4 s: ≤1 porsiyon, haftalık: TAMAMEN ÇIK).
- 4 s ve haftalık tetikte `analiz`/`yayinla` hissenin ve defterin **en üstüne** "⛔ <HİSSE>: SAT …" yazar; kullanıcıya çıktıda da ilk satır budur. Haftalık tetikte o hissenin tüm alım/satış emirleri düşer; geri giriş yalnız haftalık kapanış çizgi üstüne dönünce. 4 s tetikte geri alım 4 s kapanış çizgi üstüne dönmeden yok.
- Çekirdek stop (KRİTİK destek) ayrıca geçerli; hangisi önce gelirse. Merdiven nakit bandından bağımsız uygulanır. "Altta başka destek var" diye ertelenmez.

**Öncelik:** haftalık plan bağlayıcı; repo günlük analizi ve 15 dk Pine alarmı bilgi amaçlı (çelişki tek satırla yazılır).
**Tarz:** Türkçe, kısa, tablolar, porsiyon dili; "yatırım tavsiyesi değildir" satırı yok; riskler metnin içinde.
