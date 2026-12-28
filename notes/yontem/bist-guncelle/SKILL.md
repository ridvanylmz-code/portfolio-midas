---
name: "bist-guncelle"
description: "BIST tam güncellemesi: Bist_Takip projesinde \"güncelle\", \"güncelle bizi\" ya da \"tam güncelleme\" dendiğinde kullan. ABD için değil; ABD'de portfoy-guncelle kullanılır."
---

> **Kaynak:** Asıl metin bu dosyadır (`main`). Hesaptaki skill yalnız buraya yönlendirir (`notes/yontem/paket/bist-guncelle.skill`).

# BIST Tam Güncelleme

Önce proje kontrolü: oturum Portföy_Midas projesindeyse ya da kullanıcı açıkça "ABD" dediyse bu skill'i kullanma; `portfoy-guncelle` kullan.

Dil: Türkçe, kısa, uygulanabilir. Basit tablolar. Sade Türkçe terimler.

**Hedef:** Rıdvan piyasanın durumunu, tetiklenen seviyeleri ve ne yapacağını bir dakikada görsün; mini uygulama aynı günün verisini göstersin. Aşağıdaki kısıtlar, dosya biçimleri ve komutlar sabittir; gerisinde karar senin.
**Bitti:** testler geçti, commit `main`'de doğrulandı, her yorumun tarihi güncel.

## Kapsam
- Yalnız BIST. ABD dosyalarına (`docs/data/*`, `market-data` dalı) yazma.
- Tam güncelleme = piyasa analizi + sektör analizi + mini uygulama (Telegram) + trend tarama ve dashboard verisi + teknik plan verisi; haber, temel ve teknik dahil.
- **Portföye göre planla (Rıdvan 28.12.2026):** başta `python3 teknik/haftalik.py hesaplar --pazar bist` çalıştır (iki hesabın adet ve nakdi; anahtar yoksa CLAUDE.md'deki gibi özel panodan al). Öneriyi eldeki porsiyona ve nakit oranına göre, iki hesabı ayrı göstererek ver; adetler sohbette yazılabilir. Komut çalışmazsa nedenini yaz, genel plan yazıp geçme.
- Herkese açık dosyaya ve commit'e adet, maliyet, nakit **yazılmaz**; orada yalnız semboller (`holdings.json`) ve porsiyon dili kullanılır. Semboller `docs/bist/data/holdings.json`'da da vardır; dosya yoksa ya da 7 günden eskiyse veri eksikliği olarak yaz.
- Kesin kısıtlar: yalnız spot (T+2); short, kaldıraç, opsiyon yok; banka hisseleri (AKBNK, GARAN, YKBNK, ISCTR, HALKB, VAKBN, TSKB, SKBNK, ALBRK, QNBTR…) ve alkol üreticisi (AEFES…) önerilmez.
- Takip listesi (`docs/bist/data/symbols.json`) kullanıcı onayı olmadan değiştirilmez. Aday hisseler yalnız "izle" diye yazılır. "Çıkar" gibi belirsiz isteklerde önce teyit al.

## Terimler (zorunlu)
- Trend başlıkları yalnız şu adlarla yazılır: **4S Trend**, **15dk Trend**, **15dk Tamam yada Devam** (yukarı = Devam, aşağı = Tamam), **Elliott**. Açıklamalarda EMA/Supertrend adı geçmez.
- Al-sat önerileri **porsiyon dilinde**: tam pozisyon = 4 porsiyon. "1 porsiyon al/sat", "sattığını geri al", "1 porsiyon çekirdek sat", "kenardaki porsiyonu al". Herkese açık dosyalara adet ve tutar yazılmaz. "Yatırım tavsiyesi değildir" satırı eklenmez.
- Stop: ATR tabanlı (`stop_atr = günlük kapanış − 2×ATR`); takip eden stop yalnız günlük kapanışla ve yalnız yukarı taşınır. Teknik planda (haftalık analiz) yazılı stop varsa o bağlayıcıdır.

## 0. Repo bağlantısı
1. `add_repo` ile `ridvanylmz-code/portfolio-midas` (`access: push`) ve çalışma dizinine shallow clone; repo zaten oturumdaysa atla.
2. Bu proje için push izni kalıcıdır; ayrıca sorma. Push reddedilirse raporun ilk satırına "repo güncellenmedi: push izni yok" yaz.
3. Bot main'e sık veri commit'i atar: push öncesi daima `git fetch --depth=50 origin main && git rebase origin/main`.

## 1. Veri
1. Piyasa tablosu: `git fetch --depth=1 origin market-bist-data && git show FETCH_HEAD:market-bist.json` → rejim, genişlik, gruplar, picks, hisse göstergeleri, ATR.
2. Trend verisi: `git fetch --depth=1 origin trend-bist-data && git show FETCH_HEAD:trend-bist.json` → 4S Trend / 15dk Trend / 15dk Tamam yada Devam / Elliott.
3. İki dosyanın `updated` alanını oku. Hafta içi seans günü ve 24 saatten eskiyse ilk satırda yaz; eski veriyle "al" önerme. Hafta sonu/tatilde son kapanış gününü açıkça belirt.
4. TradingView connector: `mcp-tv-get-symbol-data-batch` ile `symbols.json`'daki **tüm** hisseler (`BIST:SEMBOL`), tek çağrı. Sütunlar: close change change_abs open high low RSI ADX CCI20 MACD.macd MACD.signal Stoch.K Recommend.All EMA20 SMA50 SMA200. TradingView yalnız fiyat ve teknik içindir; `source` metnine temel veriyle ilgili not yazma.
5. **Temel veri (TradingView'dan değil):** `bist/fundamentals.json` (İş Yatırım, borsapy; `fundamentals.yml` hafta içi 19:07'de yeniler). `updated` 3 günden eskiyse `gh api -X POST repos/ridvanylmz-code/portfolio-midas/actions/workflows/fundamentals.yml/dispatches -f ref=main -f 'inputs[market]=bist'` ile tetikle, bitince `git pull`. Hâlâ yoksa ya da bir hissede `stale: true` ise raporun veri satırında yaz. `build_analysis.py` bu dosyayı kendisi birleştirir.
6. Haber: `mcp-tv-get-news` (`lang: tr`) önce pozisyonlar, sonra günün sert hareket eden takip hisseleri, ayrıca `BIST:XU100`. Makro için WebSearch: endeks kapanışı, TCMB/PPK, enflasyon, kur, haftanın veri takvimi. Her tarih ve sayı kaynaktan; emin olmadığın takvim maddesini yazma.
   **Şirket olayları (aynı çağrılar, ek kota yok):** elde olan hisselerde `limit: 40`, `_save_result_to_file: true` ile çağır, sonra `python3 scripts/olaylar.py bist --haber SASA=<dosya> MIATK=<dosya> …` → `docs/bist/data/olaylar.json` (başlık metni saklanmaz). Kritik ya da önemli yeni olay varsa raporda tek satır; metni kaynağından doğrula.

## 2. Hisse analizi (mini uygulama Momentum/Teknik/Temel/Haber)
1. `bist/tv_snapshot.json`: `symbols[T]` teknik alanlarını güncelle, `asof` (YYYY-AA-GG), `asof_label` ("27 Kas kapanışı"), `source`; yeni haberleri `news[T]`'ye ekle (en yeni 5).
2. `python3 scripts/build_analysis.py --trend <trend-bist.json yolu>` → `docs/bist/data/analysis.json` (`symbols.json`'daki bütün hisseler, kendi tarihini taşır).
3. Sermaye artırımı notları `bist/research.json`'da; yeni bedelli haberi varsa KAP'tan doğrulayıp ekle.

## 3. Piyasa ve sektör yorumu
`docs/bist/data/sector_notes.json`. Genel yorum **başlıklı bölümlerle** yazılır (`sections` + `sections_date`; `summary` yazılmaz, varsa sil): biçim `notes/yontem/RAPOR-SABLONU.md`.
- Bölümler: veri, piyasa, teknik, rejim, makro, sektor, takip, pozisyon, takvim. Her satır tek bilgi, en fazla 1–2 kısa cümle, madde işareti yok.
- `updated` ve `sections_date` aynı gün (güncellemenin yapıldığı gün). Fiyatların tarihi ve seansı `piyasa` ya da `veri` satırında yazılı olsun.
- Rejim, nakit hedefi, puan ve genişlik **aynı çalışmadaki** market-bist.json'dan: `regime.kural` (`ad`, `hedef`, `alt`, `ust`) olduğu gibi yazılır, yeniden hesaplanmaz; haftalık planla aynı koddur. Bot puanı ayrı bilgi. Direktif: "nakit hedef %X (bant %Y–Z)". Risk-off'ta yeni alım yok. Mevcut nakit oranı herkese açık dosyaya yazılmaz.
- `groups`: yalnız **haber gerekçesi** olan en fazla 6 grup, tarihli tek cümle; sıra, RS ve getiri yazılmaz (ekranda var).
- `stocks` boş kalır (`{}`): hisse notunu `build_analysis.py` kodla üretir, ekran oradan okur.
- Push öncesi: `python -m pytest tests/test_sector_notes.py -q` geçmeli.

## 4. Teknik plan
- `docs/teknik/data/meta.json`: BIST hisselerinin `atr` değerini market-bist.json'dan, `atr_tarih` = kapanış günü; `guncelleme` zamanı.
- `salinim.json` emirleri ve seviyeleri **haftalık analizin** işidir; burada değiştirilmez. Yalnız kapanışı emir seviyeleriyle karşılaştır ve `pozisyon` bölümüne yaz (görülen satış/sigorta/B tetiği/stop).

## 5. Trend tarama ve dashboard
- `trend-bist.yml`, `market-bist.yml`, `monitor-bist.yml` GitHub Actions'ta zamanlı çalışır; normalde elle çalıştırılmaz. Veri 24 saatten eskiyse (seans günü) REST dispatch ile tetikle: `gh api -X POST repos/ridvanylmz-code/portfolio-midas/actions/workflows/<dosya>/dispatches -f ref=main`. "Pozisyon Güncelle" iş akışını asla çalıştırma.
- `docs/bist/index.html` ve `docs/bist/tg.html` bu dosyalardan okur; arayüz kodu değişmedikçe dokunma.

## 6. Kaydet
1. `python -m pytest -q` (tüm testler) geçmeli.
2. Commit: Türkçe, kısa; mesajda hisse adı, alım ya da satım yazma (depo herkese açık). Oturumun Co-Authored-By / Claude-Session satırlarını ekle.
3. Rebase + push; `git ls-remote origin main` ile doğrula. Başarısızsa raporun başında yaz.

## Çıktı
Kısa rapor; bir dakikada okunsun. Tetiklenen çıkış (SAT / stop) varsa en üstte. Sonra:
1. Veri tazeliği ve eksikler (hangi günün kapanışı)
2. Piyasa ve rejim: endeks, seviyeler, nakit bandı, dönüş şartı
3. Lider / zayıf sektörler
4. Pozisyonlar: basit tablo (hisse · kapanış · teknik plana göre durum), porsiyon dili
5. Takip listesi ve liste dışı adaylar (izle)
6. Haftanın takvimi

Sonda: Kaynaklar, uyuşmayan kaynaklar ve kontrol edilemeyenler (varsa).

## Yasak
- Pozisyon, adet, tutar uydurmak; şifreli dosyayı açmaya çalışmak
- Veri eskiyken ya da Risk-off'ta "al" önermek
- Banka/alkol hissesi önermek
- Onaysız takip listesi değişikliği
- Teknik plan emirlerini bu skill içinde değiştirmek
- Tarihsiz not ya da `summary` alanı bırakmak
- ABD dosyalarına yazmak
