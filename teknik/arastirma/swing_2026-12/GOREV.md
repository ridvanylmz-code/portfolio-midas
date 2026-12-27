# Ortak görev bilgisi (bütün ajanlar)
AMAÇ: Rıdvan (ABD + BIST, YALNIZ spot alış; açığa satış/kaldıraç yok) salınımlardan (birkaç gün–2 hafta) para kazanmak istiyor. Şikâyeti: haftalık analizdeki kesişim bölgeleri %4–6 geniş, "nereden alacağım/satacağım" belli değil. Dar, net seviyeler ve kazandıran kurallar istiyor.
VERİ/ÖLÇÜM: /home/user/ar/ortak.py (oku; değiştirme). Yapay fiyatta sıfır verdiği doğrulandı. Repo /home/user/portfolio-midas (yalnız OKU; commit, push, dosya değişikliği YOK). Yalnız kendi klasörüne yaz.
KURALLAR
1. Sınav dönemi kilitli: geliştirmede sinav=False. Kaç varyant denediğini say. Geliştirmede en fazla 3 kuralı seçip AYARLARINI dondurduktan sonra (dondurma.md'ye yaz) sinav=True ile BİR kez çalıştır; sonuca bakıp ayar değiştirme.
2. Geleceği görme yok: seviye/gösterge yalnız r kapanışına kadar; tepe/dip teyidi için geçen barları say. Kapanışta karar → sonraki açılışta işlem.
3. Kıyas zorunlu: şans/sahte seviye ya da aynı gün aynı hissede rastgele giriş; ayrıca yapay() fiyatta sıfır çıkmalı. Maliyet tek yön: ABD büyük %0,05, oynak/küçük %0,15, BIST %0,15 (0,10–0,30 duyarlılık).
4. t, takvim haftası blok bootstrap ile. Sonuç "yok" ise yok de; olumsuz bulgu da değerli. Hayatta kalma yanlılığını (bugünkü üyeler) belirt.
5. Gruplar: ON (10 hisse, son hedef ama az örnek), OYNAK (onlara benzer), BIST100, SP. S&P 400 ve BIST100 dışı AÇILMAZ (ayrılmış sınav).
6. Hız: betik ~1 dk; Pool(2) (makine 4 çekirdek, 4 ajan paylaşıyor); SP için gerekirse 100 hisselik sabit örnek. Birkaç bin örnek yeter. Toplam süre hedefi 20–25 dk. TradingView, IBKR ve başka dış hesap araçlarını KULLANMA. Alt ajan açma.
7. Çıktı: <klasör>/RAPOR.md (Türkçe, en önemli sonuç önce, ≤80 satır, tablolar) + çalıştırılabilir betikler. Son mesajın: ≤25 satır özet: bulgu, sayılar (n, fark, t, sınav), deneme sayısı, zayıf nokta.
