# Gemini 4 Hydrogen ile analiz — kurulum ve taşıma rehberi

Kapsam: 3 iş akışı → **Haftalık/ara teknik analiz** (`teknik/`), **BIST "güncelle bizi"** (Bist_Takip), **ABD "güncelle"** (Portföy_Midas).

## 1. Kısa cevap: nerede çalışacak?

| Yer | Uygun mu? | Neden |
|---|---|---|
| **Gemini CLI** (kendi bilgisayarında, terminal) | **Evet — önerilen** | Python betiklerini, `git`/`gh`'yi çalıştırır, TradingView MCP'ye bağlanır, `GEMINI.md` ve `/komut` dosyalarını okur |
| Gemini uygulaması / web (gemini.google.com) | Hayır | Repo klonlayıp Python çalıştıramaz, push edemez, TradingView MCP bağlayamaz |
| AI Studio | Hayır (yalnız deneme) | Sohbet; dosya sistemi ve git yok |

Akışların hepsi "betik çalıştır → çıktıyı oku → küçük düzeltme → commit/push → TradingView'e yaz" döngüsü. Bunu yalnız terminal ajanı yapabilir.

## 2. Gerekenler (bir kez)

| # | Ne | Komut / yer |
|---|---|---|
| 1 | Node.js 20+ | nodejs.org |
| 2 | Gemini CLI | `npm install -g @google/gemini-cli` |
| 3 | Gemini girişi | `gemini` → Google hesabıyla giriş (ya da AI Studio API anahtarı: `GEMINI_API_KEY`) |
| 4 | Model | `gemini -m gemini-4-hydrogen` (ya da oturumda `/model`). Hesabında görünmüyorsa planın Hydrogen'i kapsamıyor demektir |
| 5 | Python 3.11+ ve paketler | `pip install pandas numpy websocket-client requests cryptography pytest` |
| 6 | git + GitHub CLI | `gh auth login` (push ve `haftalik.py pozisyon` iş akışı günlüklerini okumak için) |
| 7 | Repo | `git clone https://github.com/ridvanylmz-code/portfolio-midas.git && cd portfolio-midas` |
| 8 | TradingView MCP yetkisi | Repo kökünde `gemini` → `/mcp auth tradingview` → tarayıcıda TradingView'e giriş (Essential ve üstü plan gerekir; şu an kullandığın plan yeterli) |
| 9 | Kontrol | `/mcp` → `tradingview` araçları listelenmeli · `/memory show` → GEMINI.md + CLAUDE.md + OTURUM.md yüklenmiş olmalı · `/help` → `/haftalik`, `/bist-guncelle`, `/abd-guncelle`, `/takip-tarama` görünmeli |
| 10 | Porsiyon boyları (isteğe bağlı) | `teknik/is/porsiyon_bist.json` = `{"BIENY": 1462, "SASA": 8750, ...}` (gitignore'da kalır). Yoksa adet/4 alınır |

## 3. Repoda hazırlananlar

| Dosya | Ne işe yarar |
|---|---|
| `GEMINI.md` | Gemini'nin her oturumda okuduğu bağlam; `CLAUDE.md`'yi (ve o da `teknik/OTURUM.md`'yi) içe aktarır, Claude → Gemini araç eşlemesini verir |
| `.gemini/settings.json` | TradingView resmi MCP sunucusu (`https://mcp.tradingview.com/mcp`, OAuth) |
| `.gemini/commands/haftalik.toml` | `/haftalik bist` · `/haftalik abd` |
| `.gemini/commands/bist-guncelle.toml` | `/bist-guncelle` ("güncelle bizi") |
| `.gemini/commands/abd-guncelle.toml` | `/abd-guncelle` |
| `.gemini/commands/takip-tarama.toml` | `/takip-tarama` |
| `teknik/veri_cek.py` | Mumları MCP'siz çeker (aşağıda neden) |

Kurallar **tek yerde** kalır (`CLAUDE.md`, `teknik/OTURUM.md`, `notes/yontem/*/SKILL.md`). Claude ve Gemini aynı dosyaları okur; birinde kural değişirse ikisi de görür.

## 4. Kullanım

```bash
cd portfolio-midas && git pull
gemini -m gemini-4-hydrogen
> /haftalik bist ara
> /bist-guncelle
> /abd-guncelle
```

## 5. Claude'dan farklar ve eksikler (dürüst liste)

| Konu | Durum |
|---|---|
| Mum verisi | Claude'da büyük MCP sonucu kendiliğinden dosyaya düşüyordu. Gemini'de düşmüyor; 11 çağrı ≈ 1M token bağlam yer. Bu yüzden `teknik/veri_cek.py` aynı veriyi TradingView websocket'inden (botun yedek yolu) çeker. **Bu ortamda denenemedi** (bulut ağı TradingView'e kapalı); ilk çalıştırmada çıktıyı kontrol et. Çalışmazsa tek tek MCP `get-ohlcv` + dosyaya yazma yedeği GEMINI.md'de yazılı |
| Artifact pano (adetli defter, porsiyonlar) | **Gemini yazamaz** (claude.ai'ye özel). Defter `teknik/is/defter_*.md` olarak yerelde kalır. Panoyu istersen ara sıra Claude'da `haftalik.py pano` ile güncelle |
| claude.ai Projeleri | Gemini'de karşılığı yok. Proje dosyalarındaki tam yöntem metinleri (`haftalik-teknik-analiz-yontemi.md`, `salinim_stratejisi.md`) repoda değil; gerekirse kişisel veri içermediklerini kontrol edip `notes/yontem/`'e koy (repo herkese açık olabilir) |
| Skill'ler | Gemini'de skill yok → `/komut` dosyaları aynı `SKILL.md` metnini yükler |
| Chrome eklentisi | Gerekmiyor; Pine ve alarmlar MCP ile. Kota (~25 çağrı/gün) dolarsa kalan alarmlar tablo olarak verilir, elle kurarsın |
| Commit imzası | Claude satırı eklenmez |
| Kalite | Kurallar aynı ama model farklı: ilk 2–3 haftayı Claude çıktısıyla karşılaştırarak çalıştır (özellikle pivot düzeltme ve "stop gevşetilmez" adımı) |

## 6. Önerilen geçiş

1. Kurulum (bölüm 2) → `/mcp` ve `/memory show` kontrolü.
2. İlk hafta: `python3 teknik/veri_cek.py --pazar bist` tek başına çalıştır; 11 dosya ve bar sayıları geliyorsa veri yolu tamam.
3. Bir ara güncellemeyi **Gemini'de push'suz** dene (komutta "push etme" de), aynı günün Claude planıyla karşılaştır.
4. Tutarlıysa Gemini'yi ana yol yap; pano gerekirse haftada bir Claude'da `haftalik.py pano`.
