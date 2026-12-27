# Piyasa yorumu şablonu (sector_notes.json)

ABD (`docs/data/sector_notes.json`, skill: portfoy-guncelle) ve BIST (`docs/bist/data/sector_notes.json`, skill: bist-guncelle) için aynıdır.
Mini uygulama (`docs/sector.js`) başlıkları ve sırayı kendisi koyar; dosyaya yalnız satırlar yazılır.

```json
{
 "updated": "YYYY-AA-GG",
 "sections_date": "YYYY-AA-GG",
 "sections": {
  "veri":     ["tatil, yarım gün, eski veri, eksik kaynak (yoksa alanı yazma)"],
  "piyasa":   ["endeks kapanışı: tarih + seans + değer + günlük değişim", "dönem getirileri"],
  "teknik":   ["kırılan/korunan seviye", "ortalamalar", "RSI", "destek · direnç"],
  "rejim":    ["etiket + puan + genişlik", "nakit bandı ve aksiyon", "dönüş şartı"],
  "makro":    ["veri / haber / kur, her biri bir satır"],
  "sektor":   ["Lider: ...", "Zayıf: ...", "Ayrışanlar: ..."],
  "takip":    ["takip listesi ve değişiklikler"],
  "pozisyon": ["pozisyon başına bir satır (BIST); ABD'de sembol, tutar yok"],
  "takvim":   ["GG Ay: olay", "..."]
 },
 "groups": {}, "stocks": {}
}
```

Kurallar:
- `summary` alanını **yazma, varsa sil**. `sections_date` her zaman `updated` ile aynı gün olmalı (farklıysa uygulama bölümleri eski sayar).
- Her satır tek bir bilgi; 1–2 kısa cümleyi geçmesin. Satır başında madde işareti yazma (uygulama koyar).
- Boş bölümü yazma. Bilinmeyen anahtar ekleme; yukarıdaki dokuz anahtar dışındakiler sonda ham adla görünür.
- `stocks` boş (`{}`), `groups` yalnız haber gerekçesi olan en fazla 6 grup (27.12.2026; test denetler).
- Rejim, genişlik ve puan gibi sayıları **aynı çalışmadaki market.json'dan** al. Yorum ile rejim tablosu farklı günün verisiyse uygulama uyarı gösterir.
- Her fiyatın tarihi ve seansı `piyasa` ya da `veri` satırında yazılı olsun.
- Doğrulama: `python -m pytest tests/test_sector_notes.py -q`
