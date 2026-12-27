# Son sınav: ön kayıt (veri indirilmeden önce yazıldı, 27.12.2026)
Evren: ABD NASDAQ/NYSE, piyasa değeri >300 mn$, S&P 400/500 dışı, daha önce hiç kullanılmamış kalan bütün hisseler. Dönem 2016+. ATR>=%4,5, ciro>=2 mn$. Maliyet gidiş-dönüş %0,30. Tek çalıştırma, ayar değişmez.
- S1 Dip limiti (kapanış>SMA200, EMA50>SMA200, IBS<0,2, ertesi gün limit=kapanış-1ATR, ilk yükselen kapanışın ertesi açılışında sat, azami 10 gün): GEÇER: net>0 ve rastgele girişe fark t>=2,5.
- S1b aynı kural, ADX>=20 (Yükseliş) - ADX<20 (Duraklama) farkı: GEÇER: fark>0, t>=2.
- S2 S1 işlemlerinde limit, Fib uzatma çizgisine (1/1,272/1,618; 3 ATR zigzag) 0,15 ATR içinde ise daha iyi: GEÇER: fark t>=2.
- S3 Fib uzatma çizgisine limit alış, 0,35-1 ATR kaydırılmış çizgiden iyi: GEÇER: t>=2.
- S4 RSI2<10 geri çekilme, Toparlanma döneminde rastgeleden iyi: GEÇER: t>=2 ve net>0.
