# teknik/ — Haftalık teknik analiz kodu (yöntem v2.4)

Haftalık akış: [`haftalik-analiz` skill'i](../.claude/skills/haftalik-analiz/SKILL.md). Tek çalıştırıcı: `python3 teknik/haftalik.py {veri,puan,analiz,yayinla,alarm-sil}`. Emirler hisse başına tek SAT ve tek GERİ AL fiyatıdır (`kod/cizgi.py`), geçmişi `veri/emirler.csv`, karnesi `kod/karne_net.py`. Dip limitinin parasız izlemesi: `dip_golge.py`, sonuç `dip-golge` dalında `son.md`.

| Klasör | İçerik |
|---|---|
| `kod/` | Hesap modülleri (lib, eng, ind/indb, struct_, run/runb, v1t, veri, puan, pine, yayinla). 14.11.2026'da Projeden (`claude/kod/`) taşındı; değişiklikler artık burada |
| `cfg/` | Haftaların referans noktaları (`abd_YYYYMMDD.py`, `bist_YYYYMMDD.py`) |
| `veri/` | **Tek doğru kaynak** (adetsiz): `bolgeler.csv`, `pencereler.csv` (eski), `cizgiler.csv`, `pano_seviyeler.json`, `pano_tahminler.json`, `karne_<pazar>.txt`, `alarmlar.json`, `defter_dizin.json`. Repo panosu: `docs/teknik/data/` |
| `is/` | Çalışma klasörü (git dışı): veri, loglar, plan, Pine, alarm listesi, adetli salınım, defter bölümü |

**Gizlilik:** repo herkese açık. Adet, nakit ve "gerçek durum" yalnız `is/` içinde ve Projedeki haftalık defter dosyasında (`claude/defter/`). Artifact pano repodaki adetsiz dosyaları kullanır.

`bt.py` (2 yıllık test) Projede (`claude/kod/bt.py`) duruyor; haftalık akışta gerekmez.

## Değişiklik günlüğü

- 23.12.2026: `OTURUM.md` → `.claude/skills/haftalik-analiz/SKILL.md` (yalnız gerektiğinde yüklenir; kurallar değişmedi). `kod/gonder_kontrol.py`: push öncesi otomatik denetim + alarm silme koruması.
- 14.11.2026: Kod Projeden repoya taşındı; `haftalik.py` (veri / puan / analiz + otomatik salınım önerisi / yayinla / alarm-sil) eklendi. Hesap modülleri değişmedi; `haftalik.py` öneri kuralları yöntem bölüm 10 ile aynı (sigorta 1,5 ATR kaydırması, Savunmada yalnız KRİTİK geri alım, çekirdek stop = geri alım bölgesinin altındaki KRİTİK destek − 0,15 ATR). 14.11 ABD analiziyle karşılaştırıldı: bölgeler, karne, sigorta ve stoplar aynı; B hedefleri otomatik seçimde ilk destek bölgesi.
- 09.12.2026: `pozisyon` tüm günlükleri okur (önbellekli), kesirli adet ve kapanan pozisyon tanır. `veri` seans açıkken yarım barı kırpar. `analiz` adetleri pozisyon + porsiyondan doldurur (`gercek`, `pozisyon` alanları). `yayinla` geçilmiş alarmları eler, adetli `is/pano_salinim.json` ve `is/porsiyon_<pazar>.json` üretir. Yeni `pano` komutu: upload listesi → tek `db_write` ops. v2.3 skill kopyası kaldırıldı.
- 15.11.2026: Tek kaynak: Projedeki pano JSON kopyaları kaldırıldı, artifact pano repodaki dosyaları asset olarak alır. `puan` birikimli karneyi `veri/karne_<pazar>.txt`'ye yazar. `yayinla` kısa `tahmin_defteri.md` ve `izleme_listesi.md` üretir (Proje); `veri/alarmlar.json`, `veri/defter_dizin.json` eklendi. `pozisyon` alt komutu (gh ile iş akışı günlükleri). `OTURUM.md` kural özetiyle 2 sayfalık kart oldu.
- 15.11.2026 (BIST): `pozisyon` ayrıştırıcısı ₺ işaretini de tanıyor (önceden yalnız `$`; BIST günlüklerinden işlem okunmuyordu). `cfg/bist_20261115.py` eklendi.
- 14.12.2026: TradingView kota tasarrufu. `teknik-veri.yml` mumları her gece `teknik-data` dalına çeker (`get-ohlcv` yok). `alarm-fark`: yalnız değişen alarmlar silinir/kurulur (aynı kalan aktif alarma dokunulmaz). `pine-kontrol`: Pine değişmediyse `update-pine-script` atlanır; kaynak TradingView'den okunmaz.
- 23.11.2026: Uzun vadeli (aylık/çok yıllık) analizler için `veri/uzun_vade.csv` (analiz,hisse,alt,ust,tur); `pine.py` bunu haftalık verinin yanına ekler. Yeni türler: AT al tetiği, BT B tetiği, US uzun stop (aylık kapanış), ZO/ZU zaman penceresi (tarih aralığı; ~450 bar ilerisi çizilmez). İlk kayıt: SGO 23.11 (aylık ATR 10,1 ile ölçeklendi).
