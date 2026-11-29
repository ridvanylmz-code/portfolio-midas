# Yöntem metinleri (denetim için kopya)

Kopyalanma tarihi: 13.11.2026. Asıl kaynak Claude hesabındaki skill'lerdir.

**13.11.2026 denetim güncellemesi:** `portfoy-guncelle/SKILL.md` ve `takip-listesi-tarama/SKILL.md` denetim bulgularına (B5, B14, B19, B28, B30, B35, B37) göre güncellendi. Bu depodaki sürüm artık hesaptakinden **yenidir**: hesaptaki skill'lerin bu iki dosyayla değiştirilmesi gerekir (Claude → Ayarlar → Skills → ilgili skill → dosyayı yükle). Değişikliklerin özeti: `notes/DENETIM-SKILL-ONERILERI.md`.

| Klasör | Görev |
|---|---|
| `portfoy-guncelle/` | Günlük ABD güncellemesi: rejim/nakit bandı, sektör notları, pozisyon momentum kontrolü |
| `bist-guncelle/` | BIST tam güncellemesi (Bist_Takip): rejim/nakit, başlıklı sektör notları, analiz, teknik plan ATR, pozisyon kontrolü |
| `takip-listesi-tarama/` | market.json picks → 5 hisselik takip listesi, dilüsyon kontrolü, değiştirme kuralı |
| `haftalik-teknik-analiz/` | Haftalık teknik analiz giriş noktası (yöntem v2.3) |

## Denetçiye notlar

- `haftalik-teknik-analiz/references/` altındaki 3 dosya **v1 dönemine aittir, geçersizdir**; yalnız tarihçe için duruyor.
- Haftalık analizin tam metni (bölüm 0–11) ve betikleri (`puan.py`, `eng.py`, `pine.py`, `v1t.py`) bu repoda **yok**; Claude Projesi dosyalarında (`claude/haftalik-teknik-analiz-yontemi.md`, `claude/kod/`). Denetim kapsamına girecekse ayrıca eklenmeli.
- Kural dondurma: 13.11.2026 – 08.01.2027 arası haftalık yöntem kuralları değiştirilmez.
