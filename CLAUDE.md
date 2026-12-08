# CLAUDE.md — portfolio-midas

Bu repo Rıdvan'ın ABD + BIST portföy botu (`scripts/`, `docs/` web/Telegram) ve haftalık teknik analiz düzenidir (`teknik/`). Bu dosya Claude Code'un her oturumda okuduğu talimattır.

## Genel

- Yanıtlar **Türkçe**, kısa, uygulanabilir; takip için basit tablolar. Önce en önemli nokta, detay istenirse sonra.
- Bilmiyorsan uydurma; önce kendin öğrenmeye çalış, olmazsa açıkça söyle ve yol öner.
- "Yatırım tavsiyesi değildir" satırı **ekleme**; riskleri analizin içinde yaz.
- Repo herkese açık olabilir: **adet, pozisyon, ortalama maliyet, nakit** gibi kişisel veriler `teknik/is/` (gitignore) dışında hiçbir dosyaya ve commit'e girmez.
- Bot dosyalarına (`scripts/`, `docs/data/`, `state.json`) teknik analiz işi sırasında dokunma; bot kendi commit'lerini atar (`data: ...`). Push'tan önce `git pull --rebase`.
- Commit/push için kullanıcının izni var (GitHub ve TradingView işleri peşinen onaylı).

## Haftalık / ara teknik analiz

Tetik: "haftalık analiz", "ara güncelleme", hisse listesiyle "güncelle". Hisseler: ABD NASDAQ:RKLB, CRWV, SGML, WYFI, NYSE:UAMY · BIST BIENY, SASA, SMRTG, MIATK, THYAO.

Akış ve kural özeti (yöntem v2.4, kural dondurma 08.01.2027'ye kadar) aşağıdaki oturum kartındadır; her analizde **yalnız onu** oku, kodu baştan okuma/yeniden yazma:

@teknik/OTURUM.md

### Bilgisayarda (Claude Code) çalışırken farklar

| İş | Nasıl |
|---|---|
| Veri | TradingView MCP `get-ohlcv` (büyük sonuç dosyaya düşer) → `python3 teknik/haftalik.py veri` (klasörü bulamazsa `--klasor <tool-results klasörü>`). Seans açıkken bugünün yarım barını `teknik/is/data` içinden kırp |
| Pozisyon | `python3 teknik/haftalik.py pozisyon --pazar <abd\|bist> --since <son analiz>` — gerçek işlemleri ve adetleri buradan al; "yapıldıysa / yapılmadıysa" yazma ihtiyacı kalmaz |
| Repo | `git add teknik docs/teknik && git commit && git pull --rebase && git push` (GitHub web yükleme gerekmez) |
| Pine | MCP `update-pine-script` (`USER;1a93bd48668a4240a5176742bd31f615`, yalnız `VERI`/`ANALIZ` satırları değişir). Kota dolarsa Chrome eklentisi + pine-facade `save/next`. Grafik eski sürümde kalırsa: Claude göstergesini kaldır → layout kaydet → sayfayı yenile → Göstergeler › My scripts › "Claude Kesişim Bölgeleri" (iki grafiğe) → kaydet |
| Alarmlar | Eski Claude alarmları: adı `(v2.x GG.AA)` ile biten ve ilgili hisselerle başlayanlar silinir; `teknik/is/alarmlar_<pazar>.json` ile kurulur (`resolution 120`, `auto_deactivate`, 30 gün; BIST `currency-id TRY`). Fiyatın zaten ötesindeki alarmı kurma. Hisse başına ≤5 alarm |
| Proje + pano | claude.ai Projesi ("Haftalık Teknik Analiz - Detaylı") ve artifact pano Claude Code'dan yazılamıyorsa: analiz sonunda `teknik/is/defter_<pazar>_<tarih>.md`, `tahmin_defteri.md`, `izleme_listesi.md` dosyalarını kullanıcıya bildir; proje/pano güncellemesi claude.ai oturumunda yapılır |

### Değişmez kurallar

- TradingView layout **Günlük_2**; kullanıcının kendi çizimlerine ve göstergelerine dokunma, grafiğin sembolünü değiştirdiysen geri al.
- Stoplar gevşetilmez (kural daha aşağı derse eski stop korunur ve not düşülür).
- Önce geçen analizin tahminleri puanlanır (`puan` + `onceki_sonuclar`), sonra yeni plan.
- Kullanıcıya çıktı: karne 3–5 satır · seviye/emir tablosu (porsiyon dili, adetli) · yapılanlar · riskler metin içinde.
