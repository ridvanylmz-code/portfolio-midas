# GEMINI.md — portfolio-midas (Gemini CLI)

Bu dosya Gemini CLI'nin her oturumda okuduğu bağlamdır. Asıl kurallar Claude ile **ortaktır**; tek kaynak onlardır:

@./CLAUDE.md

Aşağıdakiler yalnız **Gemini'de farklı** olanlardır. Haftalık teknik analizde önce `.claude/skills/haftalik-analiz/SKILL.md` dosyasını oku (oturum kartı; `/haftalik` kendisi yükler). CLAUDE.md / oturum kartı "Claude" dediği yerde sen (Gemini) anlaşılır.

## Araç eşlemesi (Claude → Gemini)

| Claude'da | Gemini CLI'de |
|---|---|
| TradingView MCP (`mcp-tv-*`) | Aynı resmi sunucu: `.gemini/settings.json` › `tradingview` (ilk kullanımda `/mcp auth tradingview`) |
| Büyük `get-ohlcv` sonucu dosyaya düşer → `haftalik.py veri` | **MCP ile mum çekme.** `python3 teknik/veri_cek.py --pazar <bist\|abd>` → `python3 teknik/haftalik.py veri --klasor teknik/is/ham`. Betik bir sembolü alamazsa yalnız o sembolü MCP `get-ohlcv` (`format: columns`) ile çek, sonucu `teknik/is/ham/ohlcv_<BORSA>_<SEMBOL>_<aralık>.json` olarak yaz (`{symbol, interval, bars}`) |
| Skill (`bist-guncelle`, `portfoy-guncelle`, `takip-listesi-tarama`) | Aynı metin repoda: `notes/yontem/<ad>/SKILL.md`. Özel komutlar: `/haftalik`, `/bist-guncelle`, `/abd-guncelle`, `/takip-tarama` |
| WebSearch | `google_web_search` |
| `gh api`, git | Kullanıcının bilgisayarındaki `gh` ve `git` (kendi kimliğiyle; `gh auth login` yapılmış olmalı) |
| Artifact pano (`upload_asset`, `db_write`) | **Gemini'de yok.** `haftalik.py pano` adımını atla. Adetli defter `teknik/is/defter_<pazar>_<tarih>.md` ve `teknik/is/pano_salinim.json` yerelde kalır; kullanıcıya "pano güncellenmedi" yaz. Porsiyon boyları için `--porsiyon teknik/is/porsiyon_<pazar>.json` (`{hisse: adet}`) kullan; dosya yoksa adet/4 |
| claude.ai Projesi | Yok; repo + `teknik/is/` yeterli |
| Chrome eklentisi | Kullanılmaz. MCP kotası dolarsa kalan alarmları `teknik/is/alarmlar_<pazar>.json` listesinden kullanıcıya tablo olarak ver (elle kurar) |
| Commit sonu `Co-Authored-By: Claude…` | Ekleme. Commit mesajı Türkçe, kısa; hisse adı/alım-satım yazılmaz (güncelle skill'leri) |

## Gemini'ye özel dikkat

- Komutları **repo kökünden** çalıştır (`teknik/haftalik.py` yolları buna göre).
- MCP günlük kotası 50 çağrı, en fazla 40'ını kullan (Claude ile ortak): veriyi betikle çektiğin için kota yalnız batch/haber/Pine/alarm'a kalır. Alarm sırası: stop → B hedefi → sat → sigorta.
- `teknik/is/` gitignore'dadır ve kişisel veri (adet, nakit) yalnız orada durur. `git add` yalnız `teknik docs/teknik` (haftalık) ya da güncelle skill'lerinin dosyaları.
- Büyük dosyaları (`*.pkl`, `tool-results`, `pano_seviyeler.json`) bağlama okuma; betiklerin özet çıktısıyla çalış.
- Bilmediğin değeri uydurma; betik hata verirse çıktıyı göster ve dur.
