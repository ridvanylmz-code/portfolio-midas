# D dondurma (sınav verisi açılmadan önce yazıldı)
Seçilen 3 kural (geliştirme, 2025-01..2026-02, yaklaşık 85 varyant arasından):
- K1 Sahte kırılım teyidi: çizginin en az 0,1 ATR altına sarkan ve 4s kapanışı yeniden üstünde olan bar → sonraki açılışta al; 7 seviye birlikte; hedef 1,5, stop 1,0 ATR, 5 gün. Ölçü: aynı kural sahte çizgide (ATR farkı, HEPSİ). Geçme: fark>0, t>=2.
- K2 Fib %38,2 + 1s kapanış teyidi, aynı çıkış. Ölçü: sahte çizgiye fark, HEPSİ. Geçme: t>=2.
- K3 Çıkış: hedefsiz, stop 1,5 ATR + 3 ATR iz süren (tepeden), 10 gün; taban hedef 1,5/stop 1/5 gün ile AYNI girişlerde. Ölçü: ham fark ve piyasa akıntısı düşülmüş fark. Geçme: akıntısız fark t>=2.
Ayar aranmamış hazır kurallar (seçim yok, tek bağımsız sınav): v2.6 EMA20 çıkışlı ve Donchian 20/10; ölçü: aynı süreli rastgele giriş farkı.
Casper/Fib uzatma: geliştirmede aday çıkmadı, sınava sokulmaz.
Sınav >= 2026-03-01, tek çalıştırma: python3 sinav.py
