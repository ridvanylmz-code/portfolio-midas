---
name: "portfoy-guncelle"
description: "ABD hisse güncellemesi: yalnız Portföy_Midas projesinde ya da açıkça \"ABD güncelle\" dendiğinde kullan. Bist_Takip projesinde \"güncelle\" BIST demektir; orada bist-guncelle kullanılır."
---

> **Güncel sürüm kuralı:** Bu skill'in asıl metni repoda durur: `notes/yontem/portfoy-guncelle/SKILL.md` (dal: main). Repo bağlandıktan sonra o dosyayı oku; buradaki metinden farklıysa **repodaki sürümü** uygula.

# ABD Analiz Güncellemesi

Önce proje kontrolü: oturum Bist_Takip projesine bağlıysa ve kullanıcı açıkça "ABD" demediyse bu beceriyi kullanma; `bist-guncelle` kullan.

Dil: Türkçe, kısa, uygulanabilir. Basit tablolar. Sade Türkçe terimler ("yükselen hisse oranı", "taranan hisseler").

## Kapsam
- Yalnızca ABD piyasası. BIST bu skill'in kapsamında değil.
- Portföy tutarları (adet, maliyet, K/Z, nakit oranı) okunmaz ve hesaplanmaz. portfolio.json şifrelidir; K/Z ve nakit mini uygulamada kullanıcının kendi şifresiyle hesaplanır.
- Eldeki pozisyonların **yalnızca sembolleri** `docs/data/holdings.json` dosyasından okunur (`{"updated", "holdings": [...]}`). Dosyayı her izleme çalışması üretir. Dosya yoksa veya 7 günden eskiyse pozisyon hatırlatmasını atla ve bunu raporun ilk maddesinde veri eksikliği olarak yaz. Pozisyon uydurma.
- Stop tanımı: `stop_atr = günlük kapanış − 2×ATR`. Takip eden stop yalnız günlük kapanışla ve yalnız yukarı taşınır. Başka bir stop formülü yazma.
- Kesin kısıtlar: yalnız spot; short, kaldıraç, opsiyon yok; banka hisseleri ve alkol üreticisi şirketler yok.

## Dil (zorunlu, haftalık teknik analizle ortak: teknik/OTURUM.md)
Kullanıcıyla ortak gibi doğrudan konuş; kaçamak ifade ve "yatırım tavsiyesi değildir" satırı kullanma. Al-sat önerileri **porsiyon dilinde** yazılır: tam pozisyon = 4 porsiyon, 1 porsiyon = 1/4. Kalıplar: "1 porsiyon al", "1 porsiyon sat", "1 porsiyon daha sat", "sattığını geri al", "1 porsiyon çekirdek sat", "kenardaki porsiyonu al", "yarım porsiyon". Adet ve tutar yazılmaz; porsiyon göreli bir birimdir.

## 0. Repo bağlantısı
1. Oturumda repo yoksa `add_repo` ile `ridvanylmz-code/portfolio-midas` ekle (`access: push`). Ardından çalışma dizinine clone et.
2. Push izni reddedilirse okuma için herkese açık clone yeterlidir. Bu durumda yazma adımlarını yapma; değişiklikleri yalnız değişen kısım olarak ver ve raporun ilk satırına "repo güncellenmedi: push izni yok" yaz.

## Veri kaynağı
1. `git fetch origin market-data` ve `git show FETCH_HEAD:market.json`. Rejim, sektör puanları ve picks buradan gelir.
2. market.json'un `updated` alanını oku. 24 saatten eskiyse raporun ilk satırında açıkça yaz; eski veriyle "al" önerme.
3. Haber ve momentum yorumu için TradingView connector'ı tek toplu çağrıyla kullan. Her fiyatın tarihini ve seansını yaz.
   **TradingView kota bütçesi (Premium günde 50, haftalık teknik analizle paylaşılır): en fazla 6 çağrı.** 1 `get-symbol-data-batch` (pozisyonlar + takip + adaylar + SPY/VIX, tek çağrı) · 1 `get-economic-calendar` · en fazla 4 `get-news` (SPY + yalnız listeye giren/çıkan ya da sert hareket eden hisseler). **`get-ohlcv` çağırma:** fiyat geçmişi, kapanışlar ve haftalık değişim market.json'da (`stocks`, `picks`, `benchmarks`); stop ihlali kapanışı oradan okunur. İkinci batch çağrısı yapma; sembolleri baştan tek listede topla.
4. **Temel veri TradingView'dan alınmaz:** `docs/data/fundamentals.json` (SEC EDGAR + FMP; `fundamentals.yml` hafta içi 19:07 İstanbul) `analysis.json`'daki `fundamental.metrics`, `target_price`, `earn_date` alanlarını kendisi yazar. Bu alanları elle yeniden yazma; yalnız `fair_value` metnine haber notu eklenebilir. `updated` 3 günden eskiyse `gh api -X POST repos/ridvanylmz-code/portfolio-midas/actions/workflows/fundamentals.yml/dispatches -f ref=main -f 'inputs[market]=us'` ile tetikle, bitince `git pull`.

## Adımlar
1. Rejim ve nakit: rejim etiketini ve puanı yaz. Nakit bandı CLAUDE.md › Portföy kurallarındaki rejim tablosundan: risk-on hedef %10 (bant %0–20) · nötr %30 (%20–40) · risk-off %50 (%40–70). Direktifi "nakit hedef %X (bant %Y–Z)" biçiminde ver. Mevcut nakit oranı herkese açık dosyaya yazılmaz.
2. Sektör yorumu: `docs/data/sector_notes.json`. Genel yorum **başlıklı bölümlerle** yazılır (`sections` + `sections_date`; `summary` yazılmaz, varsa sil): biçim `notes/yontem/RAPOR-SABLONU.md`.
   - Bölümler: veri, piyasa, teknik, rejim, makro, sektor, takip, takvim (ABD'de `pozisyon` bölümüne sembol dışında bilgi yazma). Her satır tek bilgi, en fazla 1–2 kısa cümle, madde işareti yok.
   - `updated` ve `sections_date` aynı gün (güncellemenin yapıldığı gün). Fiyatların tarihi ve seansı `piyasa` ya da `veri` satırında.
   - Rejim, puan ve genişlik **aynı çalışmadaki** market.json'dan; nakit bandı market.json'dan değil, CLAUDE.md rejim tablosundan.
   - `groups` ve `stocks` notları: lider ve zayıf sektörler haber ve momentum gerekçesiyle, her not tarihli.
   - Push öncesi: `python -m pytest tests/test_sector_notes.py -q` geçmeli.
3. Aday seçimi ve takip listesi: `takip-listesi-tarama` skill'ini Skill aracıyla yükle ve uygula.
4. Hisse yorumu: `docs/data/analysis.json` içinde `docs/data/symbols.json`'daki **her** hisse için adil değer, teknik yorum ve `dilution` alanını yaz. Kurallar:
   - Her blok kendi tarihini taşır: `technical_date` ve `momentum_date` (YYYY-AA-GG). Teknik bloğu yenileyemediysen eski metni bırakma, bloğu sil.
   - Sayılar ayrı alanda durur: `fundamental.target_price` (analist ortalama hedefi, sayı) ve `fundamental.earn_date` (YYYY-AA-GG). Metne "hedefe %X" yazma; yüzdeyi ekran canlı fiyattan hesaplar.
   - `symbols.json`'da olmayan hissenin kaydını `analysis.json`'dan sil.
5. Pozisyon kontrolü: `holdings.json` içindeki her sembol için günlük kapanışı EMA20/EMA50 ve picks/technicals içindeki stop ile karşılaştır. Momentumu kırılanı porsiyon diliyle tek satırda yaz (örn. "SGML: kapanış EMA50 altında, 1 porsiyon sat; 9,10 üstüne dönerse sattığını geri al").
6. Değişiklikleri commit edip push et. Commit mesajı Türkçe ve kısa; mesajda hisse adı, alım ya da satım yazma (depo herkese açık).
7. Yazma başarısızsa bunu raporun başında yaz ve kalan yazma adımlarını atla.

## Çıktı
En fazla 5 içerik maddesi:
1. Veri tazeliği ve eksikler
2. Rejim ve nakit bandı
3. Öne çıkan ve zayıf sektörler
4. Takip listesinin son hali ve bu güncellemede değişen hisseler (gerekçesiyle)
5. Momentumu kırılan pozisyonlar, porsiyon diliyle (yoksa "yok")

Madde sayısına girmeyen ek satırlar: Kaynaklar ve DEVAM.md için tek satır.

## Yasak
- Pozisyon, adet, tutar uydurmak
- Veri eskiyken "al" önermek
- Porsiyon dili dışında belirsiz al-sat ifadesi ("düşünülebilir", "değerlendirilebilir")
- Tarihsiz analiz bloğu bırakmak; eski fiyattan hesaplanmış yüzdeyi metinde tutmak
- `sector_notes.json`'da `summary` alanı bırakmak ya da `sections_date`'i güncellemeden yorumu değiştirmek