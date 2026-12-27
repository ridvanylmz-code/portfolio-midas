/* ⓘ açıklamaları: metrik etiketinin yanına küçük bir düğme ekler; dokununca altında kısa açıklama açılır/kapanır.
   Metinler tek yerde (T). Bir giriş metin ya da function(v) olabilir: v, o anki değerlerle "senin durumun" cümlesini kurar.
   ES5; tüm metin textContent ile yazılır. Kullanım: Info.tip(etiketDüğümü, "anahtar", {değerler}, açıklamanınEkleneceğiKutu). */
(function () {
  "use strict";
  function f(x, d) { return (+x).toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d }) }
  var T = {
    karar: "Stop kuralı bir satış istediğinde (kapanış çizginin altında) kayıt açılır ve işlem kaydınla eşlenir. 'Beklemek −%5' = sinyal fiyatından bu yana fiyat %5 düştü, beklemek o kadar kaybettirdi; artı ise beklemek kazandırdı. Aynı gün çizgi üstüne dönen sinyaller sayılmaz. Bütün hesapların işlem kaydına bakılır; hesap yalnız bu telefonda yapılır.",
    bessoru: "Beş soru resmî bilançodan kodla cevaplanır (ABD: SEC, BIST: İş Yatırım). BIST’te büyüme enflasyondan arındırılır ve ucuzluk sektör medyanıyla kıyaslanır. İyi / orta / zayıf eşikleri bilgi amaçlıdır, al-sat kuralı değildir. Verisi olmayan soru boş kalır, tahmin edilmez. 'Ucuz' tek başına alım nedeni değildir: trend zayıfsa ucuz hisse ucuzlamaya devam edebilir.",
    piotroski: "Dokuz evet/hayır koşulu: kârlılık, nakit, borç ve verimlilik bir yıl öncesine göre iyileşti mi. 7–9 güçlü, 0–3 zayıf. İkinci sayı ölçülebilen koşul sayısıdır. Zarar eden büyüme şirketlerinde doğal olarak düşük çıkar.",
    altman: "İflas riski ölçüsü (Z'' sürümü, piyasa değerini kullanmaz). 2,6 üstü güvenli, 1,1 altı riskli, arası gri. Yıllarca zarar etmiş genç şirketlerde kasası dolu olsa da düşük çıkabilir.",
    beneish: "Kâr rakamlarının makyajlanmış olma ihtimalini arar. −1,78'den büyükse (ör. −1,2) kâr kalitesine bakmak gerekir. Çok hızlı büyüyen şirketlerde yanlış alarm sıktır; suçlama değildir.",
    donem: "Seçilen dönemin başından bugüne değişim. Kazanç: para yatırma/çekme hariç kâr-zarar. Getiri: zaman ağırlıklı yüzde (para giriş/çıkışı getiriyi bozmaz). " +
      "Nakit oranı: dönem başı → bugün. '*' = kayıt bu dönemden daha kısa; değer kayıt başlangıcından hesaplanır (bu yüzden 3 ay, yılbaşından ve başlangıçtan aynı çıkabilir).",
    mdd: function (v) { return "Kayıt boyunca portföyün bir zirveden sonraki en derin düşüşü. Riskin 'en kötü ne yaşandı' ölçüsü. " +
      "Kabaca: %10'a kadar sakin, %10–20 dikkat, %20 üstü sert." + (v.mdd != null ? " Senin değerin %" + f(Math.abs(v.mdd), 1) + "." : "") },
    dd: function (v) { return "Bugünkü değerin, ulaşılan en yüksek değere uzaklığı. 0 ise yeni zirvedesin." +
      (v.dd != null && v.start != null && Math.abs(v.dd - v.start) < 0.01 && v.dd < 0 ? " Senin değerin başlangıçtan getiriyle aynı: zirve kaydın ilk günü, portföy başlangıç değerini henüz geçmedi." : "") },
    acik: "Elindeki hisselerin bugünkü değeri − alış maliyeti (satılmamış, kâğıt üstündeki kâr/zarar). Alış maliyetine göre hesaplandığı için kayıt başlangıcından önceki kayıpları da içerir; " +
      "bu yüzden 'Başlangıçtan' kazancıyla doğrudan karşılaştırılmaz.",
    gercek: "Satılıp kapanmış işlemlerin toplam kâr/zararı. İşlemler sekmesindeki aylık 'Gerçekleşen' sütununun toplamıdır.",
    hedef: "Bu ayki kazancın, portföy ayarındaki aylık hedefe oranı.",
    nakit: "Toplam değerin ne kadarının hissede, ne kadarının nakitte olduğu. Önerilen nakit bandı Sektör & Rejim kartında (rejime göre değişir).",
    aylik: "Her ayın kazancı ve zaman ağırlıklı getirisi. Hedef: aylık hedefe ulaşma yüzdesi. '*' = ay kayıt başlangıcıyla yarım başlıyor.",
    islem: "Satılarak kapanan pozisyon sayısı. Kısmi satışlar da ayrı işlem sayılır.",
    oran: function (v) {
      var s = "Kapanan işlemlerin yüzde kaçı kârla bitti. Tek başına iyi/kötü değildir: trend takipçilerinde %35–45 normaldir, yeter ki kazançlar kayıplardan büyük olsun.";
      if (v.avgW > 0 && v.avgL < 0) s += " Senin ortalama kazanç/kayıp oranınla başa baş için gereken isabet: %" + f(-v.avgL / (v.avgW - v.avgL) * 100, 0) + ".";
      return s;
    },
    ort: function (v) {
      var s = "Kârlı işlemlerin ortalama kazancı / zararlı işlemlerin ortalama kaybı. İdeali kazancın kayıptan en az 1,5–2 kat büyük olması.";
      if (v.avgW > 0 && v.avgL < 0) {
        var r = v.avgW / -v.avgL;
        s += r >= 1 ? " Senin oranın: ortalama kazanç, ortalama kaybın " + f(r, 1) + " katı." : " Senin oranın: 1 ortalama kayıp ≈ " + f(1 / r, 1) + " ortalama kazancı siliyor (kâr erken alınıp zarar uzun taşınıyor olabilir).";
      }
      return s;
    },
    pf: function (v) {
      var s = "Toplam kazanç ÷ toplam kayıp. 1'in altı zarar, 1–1,5 zayıf, 1,5–2 iyi, 2 üstü çok iyi.";
      if (v.pf != null) s += " Senin değerin " + f(v.pf, 2) + ": kaybedilen her 100 birime karşı " + f(v.pf * 100, 0) + " birim kazanılmış.";
      return s;
    },
    best: "En çok kazandıran kapanmış işlem.",
    worst: function (v) { return "En çok kaybettiren kapanmış işlem." + (v.share != null ? " Toplam kayıpların %" + f(v.share, 0) + "'i bu tek işlemden." : "") },
    pozdag: "Elindeki pozisyonlardan kaçı alış maliyetinin üstünde (kârda), kaçı altında (zararda). Çok sayıda zararda pozisyon ve az sayıda kapanmış kazanç, kazananların erken satılıp kaybedenlerin tutulduğuna işaret edebilir.",
    rejim: "Rejim ve nakit hedefi tek kuraldan gelir: endeks 89 ve 233 günlük ortalamaların üstünde mi, VIX (ABD) ya da ADX (BIST) ne diyor. Değişiklik 3 kapanış üst üste görülünce geçerli olur. Bot puanı 7 koşulluk ayrı bir bilgidir, nakit hedefini belirlemez. " +
      "Genişlik: taranan hisselerin yüzde kaçı 50 günlük ortalamasının üstünde; %50 üstü sağlıklı.",
    nband: "Portföyündeki nakit oranı (beyaz çizgi) ve rejime göre önerilen nakit bandı (mavi alan). Çizgi bandın solundaysa nakit az, sağındaysa fazla.",
    isi: function (v) {
      var s = "Tüm pozisyonlar stoplarına kadar düşse toplam kaybın portföye oranı. Öneri: toplam ≤ %6. Stop: senin girdiğin seviye, yoksa ATR önerisi (kapanış − 2×ATR). " +
        "Fiyatı zaten stopun altında olan pozisyonlar bu hesaba 0 girer.";
      if (v.below) s += " Şu an " + v.below + " pozisyon stopunun altında; ısının düşük görünmesi riskin az olduğu anlamına gelmez.";
      return s;
    },
    yorum: "Günlük güncellemede yazılan piyasa yorumu. Başlığın yanındaki tarih yorumun yazıldığı gündür; rejim tablosu daha yeni veriyle hesaplanmış olabilir, o durumda sayılar birbirini tutmayabilir."
  };

  function css() {
    if (document.getElementById("info-css")) return;
    var s = document.createElement("style"); s.id = "info-css";
    s.textContent =
      ".ii-b{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;margin-left:5px;padding:0;border-radius:50%;" +
      "border:1px solid #3a4560;background:transparent;color:#8fa0bd;font:600 11px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;" +
      "vertical-align:1px;cursor:pointer;-webkit-tap-highlight-color:transparent}" +
      ".ii-b.on{background:#5aa9ff;border-color:#5aa9ff;color:#0a0d14}" +
      ".ii-p{display:none;margin-top:6px;padding:8px 10px;border-radius:8px;background:rgba(90,169,255,.08);border-left:2px solid #5aa9ff;" +
      "color:#c9d4e5;font-size:12.5px;line-height:1.45;font-weight:400;text-align:left;white-space:normal}" +
      ".ii-p.on{display:block}";
    document.head.appendChild(s);
  }

  /* lbl: düğmenin ekleneceği düğüm; key: T anahtarı; v: değerler; host: açıklamanın ekleneceği kutu (yoksa lbl). */
  function tip(lbl, key, v, host) {
    if (!lbl || !T[key]) return null;
    css();
    var txt = typeof T[key] === "function" ? T[key](v || {}) : T[key];
    var b = document.createElement("button"); b.type = "button"; b.className = "ii-b"; b.textContent = "i";
    b.setAttribute("aria-label", "Açıklama"); b.setAttribute("aria-expanded", "false");
    var p = document.createElement("div"); p.className = "ii-p"; p.textContent = txt;
    b.onclick = function (e) {
      e.stopPropagation(); e.preventDefault();
      var on = !p.classList.contains("on"); p.classList.toggle("on", on); b.classList.toggle("on", on); b.setAttribute("aria-expanded", on ? "true" : "false");
    };
    p.onclick = function (e) { e.stopPropagation() };
    lbl.appendChild(b); (host || lbl).appendChild(p);
    return b;
  }

  window.Info = { tip: tip, text: T };
})();
