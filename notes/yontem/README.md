# Yöntem metinleri (denetim için kopya)

Kopyalanma tarihi: 13.11.2026. Asıl kaynak Claude hesabındaki skill'lerdir.

**13.11.2026 denetim güncellemesi:** `portfoy-guncelle/SKILL.md` ve `takip-listesi-tarama/SKILL.md` denetim bulgularına (B5, B14, B19, B28, B30, B35, B37) göre güncellendi. Bu depodaki sürüm artık hesaptakinden **yenidir**: hesaptaki skill'lerin bu iki dosyayla değiştirilmesi gerekir (Claude → Ayarlar → Skills → ilgili skill → dosyayı yükle). Değişikliklerin özeti: `notes/DENETIM-SKILL-ONERILERI.md`.

| Klasör | Görev |
|---|---|
| `portfoy-guncelle/` | Günlük ABD güncellemesi: rejim/nakit bandı, sektör notları, pozisyon momentum kontrolü |
| `bist-guncelle/` | BIST tam güncellemesi (Bist_Takip): rejim/nakit, başlıklı sektör notları, analiz, teknik plan ATR, pozisyon kontrolü |
| `takip-listesi-tarama/` | market.json picks → 5 hisselik takip listesi, dilüsyon kontrolü, değiştirme kuralı |

## Denetçiye notlar

- Haftalık teknik analiz skill'i (yöntem v2.3) 09.12.2026'da kaldırıldı. Güncel akış ve kural özeti (v2.4): `teknik/OTURUM.md`; betikler `teknik/haftalik.py` ve `teknik/kod/`. Hesaptaki `haftalik-teknik-analiz` skill'i de silinmeli (Claude → Ayarlar → Skills).
- Kural dondurma: 13.11.2026 – 08.01.2027 arası haftalık yöntem kuralları değiştirilmez.
