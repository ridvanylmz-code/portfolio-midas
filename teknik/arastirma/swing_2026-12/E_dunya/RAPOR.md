# Dünyada swing trade: masraf sonrası ne gerçekten çalışıyor?
27.12.2026 · bağımsız tarama · yatırımcı: bireysel, yalnız spot alış, ABD oynak küçük/orta hisse + Borsa İstanbul

## Doğrulama sınırı (önce oku)
Kaynak sayfalarının **hiçbiri açılamadı**: denenen 11 site ağ politikasıyla kapalıydı. Aşağıdaki her şey **arama özetlerine** dayanır, tam metinler okunmadı.
İşaretler: **[Ö]** özet/abstract düzeyinde görüldü · **[İ]** yalnız ikincil kaynak (blog, derleme) · **[H]** benim hesabım · **[?]** çelişkili ya da kesinleşmedi.
Not: A güçlü (hakemli + bağımsız destek) · B iyi ama eksik · C zayıf/tek kaynak · D pazarlama. Not, etkinin *varlığını* ölçer; uygunluk ayrıca yazılıdır.

## Sonuç
1. **"Kesin kazandıran" swing yöntemi bulunamadı.** 204 bilinen etkide yayın sonrası ve maliyet sonrası ortalama getiri ayda ~4 baz puan; en güçlüler en çok ~10 bp ([Chen-Velikov, JFQA 2023](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/zeroing-in-on-the-expected-returns-of-anomalies/945133D5A3ECEEAF466AEE91551FD225)) [Ö].
2. Yalnız alışta elde kalan üç aday: **yükseliş trendindeki hissede 1–5 günlük geri çekilme alımı**, **zirve + geniş iz süren stop** ve **yüksek devirli kazananlarda 1 aylık momentum**. Üçü de bu yatırımcının küçük, oynak evreninde kanıtlanmış değil.
3. **En sağlam kullanılabilir bilgi bir "yapma" kuralı:** son bir ayda aşırı tek gün sıçraması yapan hisseyi almamak (MAX etkisi). ABD'de ve BIST'te hakemli kanıt var; BIST'te etki bireyselin sevdiği hisselerde daha güçlü.
4. Fibonacci seviyelerinin rastgele seviyelerden üstünlüğü görülmedi. Yatay destek "dönüş" tahmininde bir miktar bilgi taşıyor ama al-tut'u geçmiyor.
5. Swing yatırımcılarının kaçta kaçının kazandığını ölçen güvenilir çalışma bulunamadı; eldeki oranlar gün içi işlemcilere ait.

## Yöntem tablosu
| Yöntem | Kural (kaynaktaki) | Bildirilen sonuç / örneklem | Maliyet | Bağımsız doğrulama | Not | Uygunluk |
|---|---|---|---|---|---|---|
| Haftalık geri dönüş | Son dönem kaybedenleri al, kazananları sat; büyük hisse, portföy devri düşük tutulur | Haftada net 30–50 bp ([de Groot vd. 2012](https://repub.eur.nl/pub/25718)) [Ö] | Dahil | Karşı: kâr maliyetten küçük ([Avramov vd. 2006](https://users.nber.org/~confer/2004/mmsu04/goyal.pdf)) | B | Düşük-orta: uzun-kısa sonuç; küçük hissede maliyet yiyor |
| RSI(2) geri çekilme | Kapanış > SMA200, RSI2 < 10; çıkış kapanış > SMA5; stop yok | Nasdaq-100, 20 yıl, 4 pozisyon: %64 isabet, yıllık %17,84, düşüş %29 ([blog](https://backtest.substack.com/p/the-2-period-rsi-a-simple-system)) [İ] | Görülmedi | Endekste <5 eşiğiyle yalnız %2,4/yıl ([Backtrex](https://backtrex.com/en/backtests/connors-rsi-2-nasdaq-100)) [İ] | C+ | Orta: büyük hissede sınanmış |
| IBS | (K−D)/(Y−D) < 0,10 kapanışta al, ertesi kapanışta sat | 15 ülke/endeks ETF'i, 2013–2026 örneklem dışı: Sharpe 1,11'e karşı 0,54 ([Quantpedia](https://quantpedia.com/buy-the-panic-skip-the-euphoria-the-internal-bar-strength-effect-thirteen-years-later-2013-2026/)) [Ö] | **Hariç** | [arXiv 2306.12434](https://arxiv.org/abs/2306.12434v1) destekliyor, maliyet uyarısı var | B (ETF) / C (hisse) | Orta: günlük devir çok yüksek |
| Tüm zamanlar zirvesi + 10 ATR | Zirve kapanışı → ertesi açılış al; geniş iz süren stop | 66 bin işlem, 1950–2024: isabet %43,9; kazanan +1,90R, kaybeden −0,70R; brüt YBBO %15,2 ([SSRN 5084316](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5084316)) [Ö/İ] | Kısmen | 2005 sonrası örneklem dışı; ekip kısmen aynı | B | Orta: swing'den uzun; geniş sepet ister |
| 52 hafta zirvesine yakınlık | Zirveye en yakın dilimi al, ay(lar) tut | Yüksek devirli kazananlarda zirveye yakın +%1,51, uzak −%0,95/ay, brüt, 1963–2020 ([Chen-Stivers-Sun, CXO özeti](https://www.cxoadvisory.com/?p=43013)) [İ] | Hariç | Karşı: kârın %80'i ayların üçte birinden azında, ayı/yüksek oynaklık sonrası prim yok ([Barroso-Wang](https://acfr.aut.ac.nz/__data/assets/pdf_file/0005/576995/Haoxu-Wang-paper_NZFM.pdf)) | B | Orta; yalnız sakin/yükselen piyasada |
| Kısa vadeli momentum | Geçen ayın kazananı + en yüksek devir dilimi, 1 ay tut | Uzun-kısa %1,37/ay (t=4,74), 1963–2018, 22 ülke daha ([Medhat-Schmeling, RFS 2022](https://openaccess.city.ac.uk/id/eprint/31278/)) [Ö/İ] | Maliyetten sağ çıktığı bildiriliyor | Hakemli; uluslararası testler aynı makalede | A− | Orta: en güçlü **büyük/likit** hissede |
| VCP / Minervini / Qullamaggie | Kısmen görsel; tek kesin kural yok | Bir yürüyen testte VCP 7 pencerenin 0'ında pozitif ([blog](https://moeasymmetry.netlify.app/articles/charts-are-risk-maps)) [İ] | Belirsiz | Denetlenmiş, sağ kalma yanlılığı olmayan çalışma bulunamadı | C−/D | Kanıt yok; kişisel rekor yöntem kanıtı değildir |
| Bilanço sonrası sürüklenme | Olumlu sürprizi al, haftalar tut | Mikro dışı hisselerde 2006'da bitmiş ([Martineau 2022](https://ideas.repec.org/a/now/jnlcfr/104.00000122.html)); 2001–2024: mikro dahil t=2,18, hariç 1,43 ([UCLA özeti](https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again)) [Ö/İ] | Net kanıt yok | Tartışmalı: 2025'te "hâlâ önemli" diyen de var | B− (zayıflamış) | Düşük; bilanço tarihi verisi de gerekir |
| Hacim şoku | Anormal hacimli günden/haftadan sonra al | ABD'de pozitif ([Gervais vd. 2001](https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:877-919)); gelişen piyasada zayıf, Kore 2020–24'te ters [Ö/İ] | Net kanıt yok | Karışık | B− | Tek başına düşük |
| Destek/direnç | Önceden belirlenen yatay seviye | Dövizde gün içi duraklamayı öngörüyor ([Osler 2000](https://www.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.html)); NYSE/NASDAQ'ta destek > direnç, fakat al-tut geçilmedi ([Zapranis-Tsinaslanidis 2012](https://ideas.repec.org/a/taf/apfiec/v22y2012i19p1571-1585.html)) [Ö] | – | İki ayrı ekip | B (tahmin) / D (kâr) | Emir yeri seçmek için; tek başına sinyal değil |
| Fibonacci | Geri çekilme bölgeleri | Fib ve Fib dışı bölgeler istatistiksel olarak ayrışmıyor; bölge genişledikçe "dönüş" artıyor ([Tsinaslanidis vd. 2022](https://riunet.upv.es/handle/10251/195083?show=full)) [Ö] | – | Olumlu yayınlar rastgele seviye kontrolü kullanmıyor [İ] | A− (etkisizlik) | Kullanma ya da rastgele seviyeyle kıyasla |
| Ichimoku | Bulut / Chikou kesişimleri | Endeks ve Vietnam'da olumlu ([Deng vd. 2021](https://ideas.repec.org/a/wly/ijfiec/v26y2021i4p5321-5336.html), [Vietnam 2022](https://link.springer.com/article/10.1007/s10614-022-10319-6)) [Ö] | Net sonuç görülmedi | Zayıf | C | Öncelik değil |
| Hareketli ortalama kuralları | Kesişim, fiyat > ortalama | 41 piyasa, 6.406 kural: 20 bp maliyette yalnız 5/23 gelişmiş, 4/18 gelişen piyasa anlamlı ([2023](https://link.springer.com/10.1007/s11408-023-00433-2)) [Ö] | Dahil | [Bajgrowicz-Scaillet 2012](https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:473-491) aynı yönde: en iyi kural önceden seçilemiyor | A (etkisizlik) | Yalnız rejim filtresi |
| Endüstri momentumu | Geçen ayın güçlü sektörü, 1 ay | 1 ayda en güçlü ([Moskowitz-Grinblatt özeti](https://typeset.io/pdf/do-industries-explain-momentum-191hzflc9e.pdf)) [Ö] | Güncel net sonuç yok | Çok sayıda brüt çalışma | B− | Eleme ölçütü olabilir |
| Gece/gün içi ayrımı | Kapanışta al, açılışta sat | Etkilerin çoğu ya gece ya gün içi oluşuyor ([Lou-Polk-Skouras 2019](https://econpapers.repec.org/RePEc:eee:jfinec:v:134:y:2019:i:1:p:192-213)) [Ö] | Yazarlar maliyetin kârı ciddi azalttığını söylüyor | Güçlü (olgu) | A olgu / D strateji | Uygulanamaz |
| Ay dönümü | Ayın son günü + ilk 3 gün | 1926–2005 güçlü; 2025 çalışması 2001 sonrası yok diyor ([FRL 2025](https://ideas.repec.org/a/eee/finlet/v71y2025ics1544612324014909.html)), başka çalışma 1975–2024 kararlı diyor [Ö] | Belirsiz | **Çelişkili** | C+ | En çok zamanlama ayrıntısı |

## Geri dönüş hakkında ek
- Getirisi piyasa korkuluyken artıyor: VIX, geri dönüş kârını öngörüyor ([Nagel 2012](https://www.nber.org/papers/w17653)) [Ö]. 2020 sonrası için ayrı doğrulama bulunamadı.
- Yüksek oynaklıkta geri dönüş **daha erken ve başta daha güçlü**; düşük devirde daha uzun sürüyor ([Dai vd., FAJ 2024](https://rpc.cfainstitute.org/research/financial-analysts-journal/2024/reversals-and-the-returns-to-liquidity-provision)) [Ö]. Çıkarım: oynak hissede birkaç günlük tutma, haftalarca beklemekten daha savunulabilir.
- Yüksek devirli hissede ise geri dönüş yerine **devam** görülüyor (Medhat-Schmeling). Haber/hacimle düşeni almak ile sessiz düşeni almak aynı işlem değildir.
- **Limit emir:** Nasdaq-100'ün oynak yarısında zayıflık alımı, 2016–2026, 1.668 işlem: %64 isabet, +%3,16 / −%3,25, ~3 gün ([blog](https://backtest.substack.com/p/buying-weakness-on-the-nasdaq-100)) [İ]. İşlem başı ~+%0,86 [H]; giriş kuralı ve maliyet görülmedi. Limit emirler en çok sert satışta dolar: ters seçim, testte mutlaka modellenmeli.

## Stop, çıkış, pozisyon boyu
- **Stop yalnız fiyat seri bağımlıysa (trend) getiri ekler**; öngörülemez fiyatta beklenen getiriyi düşürür ([Kaminski-Lo](https://dspace.mit.edu/handle/1721.1/114876)) [Ö].
- 25.997 ABD hissesi, 1926–2016: iz süren stop ortalama getiriyi düşürüyor, aşağı yön riskini azaltıyor. **Maliyet sonrası %10'dan dar stopların risk yararı kayboluyor; %10–20 bandında kalıyor** ([Dai vd. 2021](https://ideas.repec.org/a/bla/irvfin/v21y2021i4p1334-1352.html)) [Ö]. Not A−.
- Momentumda %10 stop en kötü ayı −%49,8'den −%11,4'e indirdi (uzun-kısa, eşit ağırlık, 1926–2013; [Han vd. özeti](https://alphaarchitect.com/taming-the-momentum-roller-coaster-fact-or-fiction/)) [İ]; birkaç çöküşe uydurma eleştirisi var.
- Connors testlerinde stop, geri dönüş sistemine zarar verdi ([StockCharts](https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2)) [İ]; bağımsız doğrulanmamış. Stopsuz sistemde riski **küçük pozisyon** sınırlar.
- Oynaklık hedefleme gerçek zamanda çoğu faktörde çalışmıyor; momentum istisna ([Cederburg vd.](https://www.lehigh.edu/~xuy219/research/COWY.pdf)) [Ö]. Hisse başı oynaklığa ters boy risk eşitler, getiri kaynağı sayılmamalı.

## Borsa İstanbul
| Konu | Bulgu | Not |
|---|---|---|
| Geri dönüş | Kaybeden alımı yılda ~%15 anormal getiri, ama ekstra risk karşılığı olabilir ([Bildik-Gülay 2007](https://ideas.repec.org/a/bla/irvfin/v7y2007i1-2p61-87.html)); etki piyasa durumuna bağlı, düşüşte **kaliteli/ucuz** hissede yoğun ([Demirer vd. 2017](https://ideas.repec.org/a/eee/riibaf/v42y2017icp1445-1454.html)) [Ö] | B; swing vadesinde maliyet sonrası test yok |
| Momentum | Çelişkili: 3–12 ayda %8–18 ([2017](https://dergipark.org.tr/tr/download/article-file/329115)); 2008–2020 faktör momentumu ek getiri vermedi ([Ünal](https://dergipark.org.tr/en/pub/gjeb/article/986837)) [Ö] | C+ |
| 52 hafta zirvesi | 2007–2016: pozitif, **istatistiksel olarak anlamsız** ([Özkan 2021](https://dergipark.org.tr/en/pub/makuiibf/article/790900)) [Ö] | C |
| Aşırı sıçrama (MAX) | Yüksek MAX hisseler sonra geride; bireyselin sevdiği hissede daha güçlü ([Alkan-Güner 2018](https://eresearch.ozyegin.edu.tr/handle/10679/6123)). Karşı bulgu: Haykir 2018 etki bulmadı [İ] | B+ |
| Fiyat limiti | Mıknatıs etkisi ve gecikmeli fiyat bulma destekleniyor (BIST-50, küresel kriz; [Aktaş vd.](https://ideas.repec.org/a/eme/imefmp/imefm-04-2020-0151.html)). "Tavan sonrası devam" için ölçüm **bulunamadı** [Ö] | B / boşluk |
| Yabancı akışı | Alım-satım anında fiyatı oynatıyor, sonraki çeyrekte anormal getiri yok (2015–2019); nedensellik yönü çalışmalar arasında çelişkili ([2004–2023](https://ideas.repec.org/a/ahs/journl/v9y2024i3p503-519.html)) [Ö] | C: öncü sinyal değil |
| Teknik kurallar | 223 kuraldan maliyet sonrası azı, küçük farkla geçiyor [İ]; endekste SMA22 kârlıydı ([2009](https://ideas.repec.org/a/bor/iserev/v11y2009i41p25-44.html)) [Ö], güncel değil | C |

**Enflasyon/TL:** swing getirisini enflasyona göre inceleyen çalışma bulunamadı. Mantıksal sonuç: yüksek enflasyonda nominal "zirve" sıradanlaşır, her alış kuralı iyi görünür. Test, aynı günlerde **BIST-100'e göre** ve ayrıca USD ile puanlanmalı.
**Maliyet:** taranan 2026 tarifelerinde binde 2–3 komisyon var, sıfır komisyon sunan da var [İ]. Binde 2 ile gidiş-dönüş %0,4 + fiyat farkı; 1–3 günlük kuralların getirisini yiyebilir. Hisse stopajının güncel oranı doğrulanamadı.

## Bireysel yatırımcı gerçekte ne kazanıyor?
- Tayvan 1992–2006: ~450 bin gün içi işlemcinin yılda **1.000–4.000'i (%1'den azı)** öngörülebilir biçimde net kazanıyor; bir yılda net kârda olan ~%20 ([Barber vd.](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf)) [Ö].
- Brezilya: 300+ gün devam edenlerin %97'si zararda (endeks vadeli) [İ]. Hindistan SEBI: gün içi nakit hisse işlemcilerinde ~%71 zarar [İ].
- ABD 1991–96: ortalama hane brüt %17,7, **net %15,3**; endeks %17,1 ([Barber-Odean](https://ideas.repec.org/a/bla/jfinan/v55y2000i2p773-806.html)) [Ö]. Farkı seçim değil maliyet ve sık işlem açıyor.
- BIST: bireysel getirisi endeksin altında (Erdem vd., [MPRA/Bilgi kayıtları](https://mpra.ub.uni-muenchen.de/46804/1/MPRA_paper_46804.pdf)) [İ, kayıt eşleşmesi doğrulanmadı]; 283.913 yatırımcıda kârı erken satıp zararı tutma yaygın ([Kahya-Ekinci 2022](https://ideas.repec.org/a/eee/beexfi/v35y2022ics2214635022000351.html)) [Ö].

## Hemen sınanabilir 5 kural (günlük OHLCV)
Ortak düzen: sinyal kapanışta, işlem **ertesi açılışta** (Kural 2 hariç); maliyet iki yönde düşülür; aynı evrende aynı süre tutulan rastgele alımla ve endeksle kıyaslanır. Evren geniş ve kottan çıkanları içermeli; bugünün 10 hissesiyle sınamak yanlı ve yetersizdir. İşlem zamanı kaynakta açık değilse **[varsayım]** yazdım.

**K1 · RSI(2) geri çekilme** (C+): Kapanış > SMA200 ve RSI(2, Wilder) < 10 → ertesi açılış al [varsayım]. Kapanış > SMA5 → ertesi açılış sat [varsayım]. Stop yok. Aynı gün çok sinyalde en düşük RSI2, en çok 4 eşit pozisyon.
**K2 · IBS** (ETF'te B, hissede C): IBS = (Kapanış−Düşük)/(Yüksek−Düşük) < 0,10 → o kapanışta al, ertesi kapanışta sat. Yüksek=Düşük günü atla [varsayım] (BIST tavan/taban kilidi). Kapanışta işlem iyimserdir; ertesi açılış girişi ayrıca raporlansın. Hissede sınanması yeni bir hipotezdir.
**K3 · Zirve + 10 ATR** (B): Kapanış ≥ o güne kadarki en yüksek kapanış → ertesi açılış al. Stop = max(önceki stop, zirve − 10×ATR42). Kapanış < stop → ertesi açılış sat. 10 katsayısı 2005 çalışmasının [özetinden](https://harbourfrontquant.substack.com/p/does-trend-following-work-on-single), 42 gün 2025 çalışmasının [özetinden](https://cxoadvisory.com/momentum-investing/all-time-high-trend-following); ikisinin aynı sürümde birlikte kullanıldığı **doğrulanmadı [?]**. Kârın neredeyse tümü işlemlerin %7'sinden geliyor; az hisseyle sonuç şanstır.
**K4 · Yüksek devirli kazanan** (A−, uzun-kısa): Ay sonunda evreni son 1 ay getirisine ve devre (hacim/dolaşımdaki pay) göre ondalıklara ayır; en yüksek getiri ∩ en yüksek devir → al, 1 ay tut, yenile. Yalnız alış bacağının net getirisi kaynak özetinde yok. Pay sayısı OHLCV'de bulunmaz, ek veri gerekir.
**K5 · Sıçrama yasağı, MAX filtresi** (ABD A−, BIST B+): Her hisse için son 1 aydaki en yüksek **tek günlük** getiri; evrenin en yüksek %10'undaysa sonraki ay yeni alış yok. Tek başına ve K1–K4 üstüne filtre olarak ölç. BIST'te ±%10 limit eşitlik yaratır; limitli piyasalar için düzeltilmiş MAX önerisi var ([Hung-Yang 2018](https://business.oregonstate.edu/faculty-and-research/research/publications-list/max-effect-lottery-stocks-price-limits-and-limits)).

**Sınama önceliği:** K5 → K1 → K3 → K2 → K4. K5 en ucuz ve BIST'e özgü kanıtı olan; K1 swing vadesine en uygun; K3 en geniş örneklemli ama uzun tutmalı.

## Bu taramanın zayıf yanları
- Tam metin okunmadı; işlem ayrıntıları ve maliyet varsayımları kodlamadan önce asıl kaynaktan teyit edilmeli.
- Kanıtın çoğu uzun-kısa ve büyük hisse; yalnız alış + küçük oynak hisse için doğrudan net sonuç neredeyse yok.
- Bulunamayanlar: denetlenmiş swing sicili, BIST tavan sonrası getiri, BIST'te haftalık vadede maliyet sonrası test, 2020 sonrası geri dönüşün net getirisi.
