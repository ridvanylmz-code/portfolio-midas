---
name: "portfoy-guncelle"
description: "ABD hisse güncellemesi: yalnız Portföy_Midas projesinde ya da açıkça \"ABD güncelle\" dendiğinde kullan. Bist_Takip projesinde \"güncelle\" BIST demektir; orada bist-guncelle kullanılır."
---

> **Kaynak:** Asıl metin bu dosyadır (`main`). Hesaptaki skill yalnız buraya yönlendirir (`notes/yontem/paket/portfoy-guncelle.skill`).

# ABD Analiz Güncellemesi

Önce proje kontrolü: oturum Bist_Takip projesine bağlıysa ve kullanıcı açıkça "ABD" demediyse bu beceriyi kullanma; `bist-guncelle` kullan.

Dil: Türkçe, kısa, uygulanabilir. Basit tablolar. Sade Türkçe terimler ("yükselen hisse oranı", "taranan hisseler").

**Hedef:** Rıdvan piyasanın durumunu, tetiklenen seviyeleri ve ne yapacağını bir dakikada görsün; mini uygulama aynı günün verisini göstersin. Aşağıdaki kısıtlar, dosya biçimleri ve komutlar sabittir; gerisinde karar senin.
**Bitti:** testler geçti, commit `main`'de doğrulandı, her yorumun tarihi güncel.

## Kapsam
- Yalnızca ABD piyasası. BIST bu skill'in kapsamında değil.
- **Portföye göre planla (Rıdvan 28.12.2026):** adet ve nakit Claude'a açıktır; "portföye erişemedim" deyip genel plan yazma. Başta `python3 teknik/haftalik.py pozisyon --pazar abd --since <son güncelleme>` çalıştır (Midas hesabı; sonuç `teknik/is/pozisyon_abd.json`). Öneriyi eldeki porsiyona ve nakit oranına göre ver; adetler sohbette yazılabilir. IBKR hesabını bağlayıcıdan oku (`get_account_positions`, `get_account_balances`; yalnız okuma, emir araçları kullanılmaz) ve iki hesabı ayrı göster; bağlayıcı oturumda yoksa tek satırda belirt. Komut çalışmazsa nedenini yaz.
- Herkese açık dosyaya ve commit'e adet, maliyet, nakit **yazılmaz**; orada yalnız semboller (`holdings.json`) ve porsiyon dili kullanılır. K/Z mini uygulamada hesaplanır.
- Eldeki pozisyonların sembolleri `docs/data/holdings.json` dosyasında da vardır (`{"updated", "holdings": [...]}`). Dosyayı her izleme çalışması üretir. Dosya yoksa veya 7 günden eskiyse pozisyon hatırlatmasını atla ve bunu raporun ilk maddesinde veri eksikliği olarak yaz. Pozisyon uydurma.
- Stop tanımı (takip listesi ve haftalık planda olmayan hisseler): `stop_atr = günlük kapanış − 2×ATR`. Haftalık planda olan hissede (`docs/teknik/data/salinim.json`) stop ve emirler o plandan gelir. Takip eden stop yalnız günlük kapanışla ve yalnız yukarı taşınır. Başka bir stop formülü yazma.
- Kesin kısıtlar: yalnız spot; short, kaldıraç, opsiyon yok; banka hisseleri ve alkol üreticisi şirketler yok.

## Dil (zorunlu, haftalık teknik analizle ortak: .claude/skills/haftalik-analiz/SKILL.md)
Kullanıcıyla ortak gibi doğrudan konuş; kaçamak ifade ve "yatırım tavsiyesi değildir" satırı kullanma. Al-sat önerileri **porsiyon dilinde** yazılır: tam pozisyon = 4 porsiyon, 1 porsiyon = 1/4. Kalıplar: "1 porsiyon al", "1 porsiyon sat", "1 porsiyon daha sat", "sattığını geri al", "1 porsiyon çekirdek sat", "kenardaki porsiyonu al", "yarım porsiyon". Herkese açık dosyalara adet ve tutar yazılmaz; porsiyon göreli bir birimdir.

## 0. Repo bağlantısı
1. Oturumda repo yoksa `add_repo` ile `ridvanylmz-code/portfolio-midas` ekle (`access: push`). Ardından çalışma dizinine clone et.
2. Push izni reddedilirse okuma için herkese açık clone yeterlidir. Bu durumda yazma adımlarını yapma; değişiklikleri yalnız değişen kısım olarak ver ve raporun ilk satırına "repo güncellenmedi: push izni yok" yaz.

## Veri kaynağı
1. `git fetch origin market-data` ve `git show FETCH_HEAD:market.json`. Rejim, sektör puanları ve picks buradan gelir.
2. market.json'un `updated` alanını oku. 24 saatten eskiyse raporun ilk satırında açıkça yaz; eski veriyle "al" önerme.
3. Haber ve momentum yorumu için TradingView connector'ı tek toplu çağrıyla kullan. Her fiyatın tarihini ve seansını yaz.
   **TradingView bütçesi: günde en fazla 40 çağrı (kota 50), haftalık teknik analizle ortak.** Genelde 1 `get-symbol-data-batch` (pozisyonlar + takip + adaylar + SPY/VIX), 1 `get-economic-calendar` ve birkaç `get-news` (SPY, listeye giren/çıkan ya da sert hareket eden hisseler) yeter; takip taramasının dilüsyon kontrolü ek çağrı isterse yap. **`get-ohlcv` çağırma:** fiyat geçmişi, kapanışlar ve haftalık değişim market.json'da (`stocks`, `picks`, `benchmarks`); stop ihlali kapanışı oradan okunur. Sembolleri baştan tek listede topla.
4. **Temel veri TradingView'dan alınmaz:** `docs/data/fundamentals.json` (SEC EDGAR + FMP; `fundamentals.yml` hafta içi 19:07 İstanbul) `analysis.json`'daki `fundamental.metrics`, `target_price`, `earn_date` alanlarını kendisi yazar. Bu alanları elle yeniden yazma; yalnız `fair_value` metnine haber notu eklenebilir. `updated` 3 günden eskiyse `gh api -X POST repos/ridvanylmz-code/portfolio-midas/actions/workflows/fundamentals.yml/dispatches -f ref=main -f 'inputs[market]=us'` ile tetikle, bitince `git pull`.

5. **Short ve içeriden işlem:** `docs/data/finviz.json` (`finviz.yml`, hafta içi 08:00 ET). Her güncellemede tetikle: `gh api -X POST repos/ridvanylmz-code/portfolio-midas/actions/workflows/finviz.yml/dispatches -f ref=main`, bitince `git pull`. Dosyayı elle yazma; mini uygulama (Portföy › "Short ve içeriden işlem", Analiz › Temel) buradan okur. Çalışma başarısızsa eski veriyle devam et ve raporun veri satırında yaz.

## İşin parçaları (sırası ve yöntemi sende)
1. Rejim ve nakit: `market.json` → `regime.kural` (`ad`, `hedef`, `alt`, `ust`, `kapanis`, `ema89`, `ema233`, `vix`) olduğu gibi yazılır; yeniden hesaplanmaz. Bot puanı ayrı bilgi. Direktif: "nakit hedef %X (bant %Y–Z)". Mevcut nakit oranı herkese açık dosyaya yazılmaz.
2. Sektör yorumu: `docs/data/sector_notes.json`. Genel yorum **başlıklı bölümlerle** yazılır (`sections` + `sections_date`; `summary` yazılmaz, varsa sil): biçim `notes/yontem/RAPOR-SABLONU.md`.
   - Bölümler: veri, piyasa, teknik, rejim, makro, sektor, takip, takvim (ABD'de `pozisyon` bölümüne sembol dışında bilgi yazma). Her satır tek bilgi, en fazla 1–2 kısa cümle, madde işareti yok.
   - `updated` ve `sections_date` aynı gün (güncellemenin yapıldığı gün). Fiyatların tarihi ve seansı `piyasa` ya da `veri` satırında.
   - Rejim, nakit hedefi, puan ve genişlik **aynı çalışmadaki** market.json'dan.
   - `groups`: yalnız **haber gerekçesi** olan en fazla 6 grup, tarihli tek cümle. Sıra, RS, trend ve getiri yazılmaz (ekranda var). `stocks` boş kalır (`{}`); hisse notu yalnız `analysis.json`'da.
   - Push öncesi: `python -m pytest tests/test_sector_notes.py -q` geçmeli.
3. Aday seçimi ve takip listesi: `takip-listesi-tarama` skill'ini Skill aracıyla yükle ve uygula.
4. Hisse yorumu: `docs/data/analysis.json` içinde `docs/data/symbols.json`'daki **her** hisse için adil değer, teknik yorum ve `dilution` alanını yaz. Kurallar:
   - `momentum.text` hissenin tek notudur (Sektör › Hisseler ekranı da bunu gösterir). Teknik planda olan hissede plan seviyesini metne kopyalama (eskir); "seviyeler Teknik Plan'da" yaz.
   - Her blok kendi tarihini taşır: `technical_date` ve `momentum_date` (YYYY-AA-GG). Teknik bloğu yenileyemediysen eski metni bırakma, bloğu sil.
   - Sayılar ayrı alanda durur: `fundamental.target_price` (analist ortalama hedefi, sayı) ve `fundamental.earn_date` (YYYY-AA-GG). Metne "hedefe %X" yazma; yüzdeyi ekran canlı fiyattan hesaplar.
   - `symbols.json`'da olmayan hissenin kaydını `analysis.json`'dan sil.
5. **Yer değiştirme satırı:** grubu "Geride / Dip arıyor / Zayıflayan" ve kendi trendi ≤2/7 olan pozisyon varsa en zayıfını, takip listesinin en güçlü adayıyla yan yana tek satır yaz ("SGML: grup ve hisse zayıf; en güçlü aday S, 32–33'e çekilirse"). Karar Rıdvan'ındır; plan emrini değiştirmez.
6. Pozisyon kontrolü (`holdings.json` içindeki her sembol):
   - **Haftalık planda varsa** (`docs/teknik/data/salinim.json`): bağlayıcı olan plandır. Kapanışı planın satış, sigorta, stop ve merdiven seviyeleriyle karşılaştır; görülen emri yaz. EMA kırılması tek başına satış emri değildir, yalnız bilgi satırıdır; planla çelişirse çelişkiyi yaz. Plan emirleri burada değiştirilmez.
   - **Planda yoksa:** günlük kapanışı EMA20/EMA50 ve picks/technicals içindeki stop ile karşılaştır; momentumu kırılanı porsiyon diliyle tek satırda yaz (örn. "XYZ: kapanış EMA50 altında, 1 porsiyon sat; 9,10 üstüne dönerse sattığını geri al").
7. Değişiklikleri commit edip push et. Commit mesajı Türkçe ve kısa; mesajda hisse adı, alım ya da satım yazma (depo herkese açık).
8. Yazma başarısızsa bunu raporun başında yaz ve kalan yazma adımlarını atla.

## Çıktı
Kısa rapor; bir dakikada okunsun. Tetiklenen çıkış (SAT / stop) varsa en üstte. Sonra:
1. Veri tazeliği ve eksikler
2. Rejim ve nakit bandı
3. Öne çıkan ve zayıf sektörler
4. Takip listesinin son hali ve bu güncellemede değişen hisseler (gerekçesiyle)
5. Momentumu kırılan pozisyonlar, porsiyon diliyle (yoksa "yok")
6. Short ve içeriden işlem: `finviz.json` › `olaylar` içinden önceki güncellemeden beri gelenler, önce pozisyonlar, en fazla 3 satır (yoksa "yok"). Bilgidir; tek başına al/sat gerekçesi yazılmaz.

Sonda: Kaynaklar, uyuşmayan kaynaklar ve kontrol edilemeyenler (varsa).

## Yasak
- Pozisyon, adet, tutar uydurmak
- Veri eskiyken "al" önermek
- Porsiyon dili dışında belirsiz al-sat ifadesi ("düşünülebilir", "değerlendirilebilir")
- Tarihsiz analiz bloğu bırakmak; eski fiyattan hesaplanmış yüzdeyi metinde tutmak
- `sector_notes.json`'da `summary` alanı bırakmak ya da `sections_date`'i güncellemeden yorumu değiştirmek