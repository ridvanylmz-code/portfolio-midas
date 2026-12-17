# CLAUDE.md — portfolio-midas

Bu repo Rıdvan'ın ABD + BIST portföy botu (`scripts/`, `docs/` web/Telegram) ve haftalık teknik analiz düzenidir (`teknik/`). Bu dosya Claude Code'un her oturumda okuduğu talimattır.

## Genel

- Yanıtlar **Türkçe**, kısa, uygulanabilir; takip için basit tablolar. Önce en önemli nokta, detay istenirse sonra.
- Bilmiyorsan uydurma; önce kendin öğrenmeye çalış, olmazsa açıkça söyle ve yol öner.
- "Yatırım tavsiyesi değildir" satırı **ekleme**; riskleri analizin içinde yaz.
- Repo herkese açık olabilir: **adet, pozisyon, ortalama maliyet, nakit** gibi kişisel veriler `teknik/is/` (gitignore) dışında hiçbir dosyaya ve commit'e girmez.
- Bot dosyalarına (`scripts/`, `docs/data/`, `state.json`) teknik analiz işi sırasında dokunma; bot kendi commit'lerini atar (`data: ...`). Push'tan önce `git pull --rebase`.
- Commit/push için kullanıcının izni var (GitHub ve TradingView işleri peşinen onaylı). **Teknik analiz çıktıları doğrudan `main`'e gönderilir** (kullanıcının kalıcı izni; Claude Code bulut oturumunda oturum dalına ek olarak `git push origin HEAD:main`). Ayrıca sorma.

## Haftalık / ara teknik analiz

Tetik: "haftalık analiz", "ara güncelleme", hisse listesiyle "güncelle". Hisseler: ABD NASDAQ:RKLB, CRWV, SGML, WYFI, NYSE:UAMY · BIST BIENY, SASA, SMRTG, MIATK, THYAO.

Akış ve kural özeti (yöntem v2.4, kural dondurma 08.01.2027'ye kadar) aşağıdaki oturum kartındadır; her analizde **yalnız onu** oku, kodu baştan okuma/yeniden yazma:

@teknik/OTURUM.md

### Bilgisayarda (Claude Code) çalışırken farklar

| İş | Nasıl |
|---|---|
| Veri | `teknik-data` dalı (oturum kartı › 1). `get-ohlcv` yalnız dalda eksik sembol için yedek. Seans açıkken yarım barı betik kendisi kırpar |
| Pozisyon | Analizden **önce** `python3 teknik/haftalik.py pozisyon --pazar <abd\|bist> --since <son analiz>` — tüm günlüklerden gerçek adetler (kesirli dahil); `analiz` emir adetlerini bundan ve panodaki porsiyon boylarından doldurur |
| Repo | `git add teknik docs/teknik && git commit && git pull --rebase origin main && git push origin HEAD:main` (oturum dalı varsa ona da push; GitHub web yükleme gerekmez) |
| Pine | Önce `haftalik.py pine-kontrol` (değişmediyse atla); kaynak TradingView'den okunmaz. MCP `update-pine-script` (`USER;1a93bd48668a4240a5176742bd31f615`, yalnız `VERI`/`ANALIZ` satırları değişir). Kota dolarsa Chrome eklentisi + pine-facade `save/next`. Grafik eski sürümde kalırsa: Claude göstergesini kaldır → layout kaydet → sayfayı yenile → Göstergeler › My scripts › "Claude Kesişim Bölgeleri" (iki grafiğe) → kaydet |
| Alarmlar | Yalnız fark: `haftalik.py alarm-fark` (oturum kartı › 6). Aynı kalan Claude alarmı silinip yeniden kurulmaz; değişenler `is/alarm_sil_<pazar>.json` (tek delete) ve `is/alarm_kur_<pazar>.json` ile kurulur (`resolution 120`, `auto_deactivate`, 30 gün; BIST `currency-id TRY`). Fiyatın zaten ötesindeki alarmı kurma. Hisse başına ≤5 alarm |
| Proje + pano | claude.ai Projesine Claude Code'dan yazılamaz; **defterin yeri artık artifact panodur** (slug `5a31454e-0a09-4261-a2f4-20a40799b522`, yalnız sahibine açık, adetli tam defter burada durur). Kullanıcıdan elle yükleme beklenmez. `haftalik.py pano` ile 1 upload + 1 db_write (oturum kartı › Artifact pano) |

### Değişmez kurallar

- TradingView layout **Günlük_2**; kullanıcının kendi çizimlerine ve göstergelerine dokunma, grafiğin sembolünü değiştirdiysen geri al.
- Stoplar gevşetilmez (kural daha aşağı derse eski stop korunur ve not düşülür).
- **Stop merdiveni bağlayıcı (17.12.2026, kullanıcı kararı):** 15 dk uyarı · 1 s ≤2 porsiyon · 4 s ≤1 porsiyon · haftalık tamamen çık (kapanışla). 4 s / haftalık tetikte hissenin en üstünde net "SAT" (oturum kartı › B). 4 s ve haftalıkta yalnız 17.12.2026 sonrası yeni kırılım geçerli.
- Önce geçen analizin tahminleri puanlanır (`puan` + `onceki_sonuclar`), sonra yeni plan.
- Kullanıcıya çıktı: karne 3–5 satır · seviye/emir tablosu (porsiyon dili, adetli) · yapılanlar · riskler metin içinde.

## Portföy kuralları (kullanıcının)

- **Nakit oranı rejime bağlı (12.12.2026'dan itibaren; eski "en fazla %40 nakit" kuralının yerine):**

| Rejim | Hedef nakit | Bant |
|---|---|---|
| risk-on | %10 | %0–20 |
| nötr | %30 | %20–40 |
| risk-off | %50 | %40–70 |

  - Her güncellemede kullanıcıya **tek satır**: hedef oran · mevcut oran · ilk kademe satışlar sonrası · tüm satışlar sonrası (`haftalik.py` `nakit_metin` üretir; plana `rejim_kod` yazılır).
  - Bandın altında: yeni alım yok, satışlar sırayla (önce fazla porsiyon ve kaçırılmış stop, sonra ilk kademe). Üst sınırı aşacak ikinci kademe ticaret satışları rejim kötüleşmedikçe yapılmaz.
  - Bandın üstünde: ticaret satışı yok; geri alım/kenardaki porsiyon yalnız kendi destek kurallarıyla (risk-off'ta yok).
  - Çekirdek stoplar, stop merdiveni ve plan dışı fazla porsiyon satışı banttan bağımsız, her zaman uygulanır.
  - Oranlar yalnız sohbette ve özel panoda/defterde; tutar ve mevcut oran herkese açık dosyaya girmez.
