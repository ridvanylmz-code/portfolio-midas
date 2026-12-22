# Casper 3. adım: son sınav planı

Veri indirilmeden önce yazılıp commit edildi. Bu test **bir kez** yapılır; sonuca bakıp kural değiştirilmez.

## Sabit sistem
2. adımdaki T0, aynen: dip N=50, 2 ATR, %23,6 · P1 üstünde kapanışla giriş · stop kapanışla, yükselen dibe taşınır · 1.00'de 1 porsiyon, 3 porsiyon stopla · filtre yok · masraf %0,2. Günlük periyot.
"Stop değince" seçeneği yalnız yan bilgi olarak raporlanır, kararı etkilemez.

## Hisseler ve veri
- Güncel BIST100 ve S&P 500 üyeleri. Banka ve alkol üreticileri çıkarılır. Daha önce kullanılan 10 hisse çıkarılır ki örnek bağımsız olsun.
- Yahoo Finance günlük, 2010-01-01'den son tamamlanmış güne, bölünmeye göre düzeltilmiş.
- Boş satır ve hacmi sıfır tek fiyatlı bar atılır. Günlük kapanış değişimi BIST'te %22'yi, ABD'de 3 katı (ya da üçte biri) aşarsa düzeltme hatası sayılır ve seri orada ikiye bölünür. 300 bardan kısa parça atılır.

## Taban
Aynı hissede girişten önceki ve sonraki 250 bar içinden rastgele 200 giriş; aynı ATR geometrisi, aynı çıkış kuralları. (2. adımda bütün yarı dönem kullanılmıştı. Uzun geçmişte piyasa rejimini karıştırmamak için pencere daraltıldı.) Eski taban yan bilgi olarak verilir.

## Karar
**Geçti** denmesi için hepsi birden:
1. İki pazar birlikte R farkı (Casper − rastgele) > 0 ve t ≥ 2 (takvim çeyreği kümeli).
2. Fark BIST'te ve ABD'de ayrı ayrı > 0.
3. Fark 2019 öncesinde ve sonrasında ayrı ayrı > 0.
4. Tek işlem kazancı +10R ile sınırlanınca da fark > 0.
5. Casper'ın ortalama R'si masraf sonrası > 0.

Biri bile sağlanmazsa **geçmedi** ve tarama kurulmaz.

## Yan bilgiler (kararı değiştirmez)
1.00'e L1'den önce ulaşma oranı, medyan, en iyi %1 hariç ortalama, al-tut karşılaştırması, S&P'de yalnız endekse giriş tarihinden sonraki işlemler, saptanabilir en küçük fark.

## Bilinen eğilim
Bugünkü üyeler geçmişte ayakta kalıp büyümüş hisselerdir. Bu, hem Casper'ı hem rastgele girişi iyi gösterir; fark daha az etkilenir ama tümüyle temizlenmez.
