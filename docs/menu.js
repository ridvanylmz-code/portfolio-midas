/* Menü tanımı (tek yer) ve "?" ekranı. Alt sekmeler, sayfa üstündeki düğmeler, başlık altındaki sorular (app.js) ve "Nerede ne var?" tablosu buradan okunur;
   bir sayfa eklenince ya da adı değişince yalnız TABS değişir. nav.js bu dosyayı dört sayfada da yükler. ES5; metin textContent ile yazılır. */
(function(){
  "use strict";
  if(window.Menu)return;
  var TABS=[
    {k:"portfoy",ad:"Portföy",soru:"Elimde ne var, ne kadar riskteyim?",alt:[["hisse","Hisseler"],["hesap","Hesaplar"],["risk","Risk"]]},
    {k:"firsat",ad:"Fırsat",soru:"Sırada ne alabilirim?",alt:[["takip","Takip"],["yeni","Yeni hisse"],["tarama","Tarama"],["bilanco","Bilanço"]]},
    {k:"analiz",ad:"Analiz",soru:"Bu hisse nasıl?",alt:[["momentum","Momentum"],["teknik","Teknik"],["temel","Temel"],["haber","Haber"]]},
    {k:"piyasa",ad:"Piyasa",soru:"Ortam alıma uygun mu?",alt:[["rejim","Rejim"],["sektor","Sektörler"],["sira","Hisse gücü"]]},
    {k:"kayit",ad:"Kayıt",soru:"Kurala uydum mu, ne kazandım?",alt:[["islem","İşlem gir"],["karar","Karar geçmişi"],["performans","Performans"]]}
  ];
  var ESKI={takip:"firsat/takip",sektor:"piyasa/sektor",poz:"portfoy/hesap"};   /* eski bağlantılar çalışmaya devam etsin */
  var ZAMAN=[["Her gün","Bugün",null],["Alım düşünürken","Fırsat, sonra Portföy › Risk","firsat/takip"],["Hafta sonu","Piyasa ve haftalık plan","piyasa/rejim"],["Yeni hisse ararken","Fırsat › Yeni hisse","firsat/yeni"],["Ay sonunda","Kayıt › Performans","kayit/performans"]];
  var RENK=[["dn","Kırmızı","satış ya da kural ihlali; önce buna bak"],["warn","Sarı","seviyeye yaklaştı ya da dikkat ister"],["up","Yeşil","sorun yok ya da kâr"]];
  var TERIM=[["Porsiyon","Bir hissedeki alım satım birimi. Varsayılan ABD'de 1.200 $, BIST'te yeni hissede 20.000 TL karşılığı adet, eski hisselerde 28 Aralık 2026'daki adedin dörtte biri; elle değiştirilebilir. Tam pozisyon 4 porsiyondur: 2 çekirdek, 2 ticaret."],
    ["Stop merdiveni","4 saatlik kapanış kırılırsa en fazla 1 porsiyon kalır, haftalık kapanış kırılırsa tamamen çıkılır. 15 dakikalık ve 1 saatlik çizgiler yalnız uyarıdır."],
    ["Nakit bandı","Piyasa durumuna göre tutulacak nakit aralığı. Altındaysan yeni alım yok."],
    ["Rejim","Piyasanın genel havası: risk-on, nötr ya da risk-off. Değişmesi için 3 kapanış üst üste gerekir."],
    ["Porsiyon riski","Stop çalışırsa o alımın portföye maliyeti. Sınır %1."]];
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function bul(k){for(var i=0;i<TABS.length;i++)if(TABS[i].k===k)return TABS[i];return null}
  /* "#firsat/tarama", "#sektor" → [sekme, düğme]; tanınmazsa null */
  function coz(h){
    h=String(h||"").replace(/^#/,""); h=ESKI[h]||h; var p=h.split("/"), t=bul(p[0]); if(!t)return null;
    return [t.k,t.alt.some(function(a){return a[0]===p[1]})?p[1]:null];
  }
  function css(){
    if(document.getElementById("menu-css"))return; var s=document.createElement("style"); s.id="menu-css";
    s.textContent=".yrd{position:fixed;inset:0;z-index:60;background:#0a0d14;overflow-y:auto;-webkit-overflow-scrolling:touch;color:#e8ecf4;font:15px/1.45 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;"+
      "padding:calc(14px + env(safe-area-inset-top)) 16px calc(40px + env(safe-area-inset-bottom))}html.tgfs .yrd{padding-top:calc(var(--tg-safe-area-inset-top,0px) + var(--tg-content-safe-area-inset-top,0px) + 8px)}"+
      ".yrd>div{max-width:560px;margin:0 auto}.yrd h2{font-size:22px;margin:0;font-weight:700}.yrd h3{font-size:17px;margin:26px 0 6px;font-weight:700}"+
      ".yrd-u{display:flex;justify-content:space-between;align-items:center;gap:10px}.yrd button.x{border:0;background:#1a2030;color:#e8ecf4;font:inherit;font-weight:600;padding:9px 15px;border-radius:999px;cursor:pointer}"+
      ".yrd-r{display:grid;grid-template-columns:84px 1fr;gap:4px 12px;padding:13px 0;border-bottom:1px solid #1d2330}.yrd-r>b{font-size:16px}.yrd-r .s{font-weight:600}.yrd-r .d{grid-column:2;display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}"+
      ".yrd a{color:#5aa9ff;text-decoration:none}.yrd .d a{background:#151b28;border:1px solid #2c3850;border-radius:999px;padding:7px 12px;font-size:13.5px;font-weight:600}"+
      ".yrd-z{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid #1d2330}.yrd-z span{color:#7d8798}.yrd-z>:last-child{text-align:right;font-weight:600}"+
      ".yrd-t{padding:9px 0;border-bottom:1px solid #1d2330;color:#b9c2d0}.yrd-t b{color:#e8ecf4}.yrd .dn{color:#ff5c6c}.yrd .warn{color:#f5b942}.yrd .up{color:#3ddc84}.yrd .m{color:#7d8798;font-size:13px;margin:4px 0 0}";
    document.head.appendChild(s);
  }
  /* o.sayfa: menü bağlantılarının açılacağı mini uygulama sayfası; o.bugun: Bugün adresi; o.ad: piyasa adı */
  function yardim(o){
    css(); var eski=document.querySelector(".yrd"); if(eski){eski.remove();return}
    var y=el("div","yrd"), k=el("div"), u=el("div","yrd-u"), x=el("button","x","Kapat"), on=document.body.style.overflow, odak=document.activeElement;
    y.setAttribute("role","dialog"); y.setAttribute("aria-modal","true"); y.setAttribute("aria-label","Nerede ne var?");
    function kapat(){y.remove();document.body.style.overflow=on;document.removeEventListener("keydown",tus);if(odak&&odak.focus)odak.focus()}
    function tus(e){if(e.key==="Escape")kapat()}
    function git(h,t){var a=el("a","",t); a.href=h; a.onclick=function(e){kapat(); if(window.__menuGit&&h.indexOf("#")>=0&&h.split("#")[0]===o.sayfa&&window.__menuGit(h.split("#")[1]))e.preventDefault()}; return a}
    x.type="button"; x.onclick=kapat; u.appendChild(el("h2","","Nerede ne var?")); u.appendChild(x); k.appendChild(u); k.appendChild(el("p","m","Dokunduğun sayfa açılır ("+o.ad+")."));
    TABS.forEach(function(t){var r=el("div","yrd-r"), d=el("div","d"); r.appendChild(el("b","",t.ad)); r.appendChild(el("div","s",t.soru));
      t.alt.forEach(function(a){d.appendChild(git(o.sayfa+"#"+t.k+"/"+a[0],a[1]))}); r.appendChild(d); k.appendChild(r)});
    k.appendChild(el("h3","","Ne zaman nereye bakayım?"));
    ZAMAN.forEach(function(z){var r=el("div","yrd-z"); r.appendChild(el("span","",z[0])); r.appendChild(git(z[2]?o.sayfa+"#"+z[2]:o.bugun,z[1])); k.appendChild(r)});
    k.appendChild(el("h3","","Renkler"));
    RENK.forEach(function(z){var r=el("div","yrd-t"); r.appendChild(el("b",z[0],z[1])); r.appendChild(document.createTextNode(": "+z[2])); k.appendChild(r)});
    k.appendChild(el("h3","","Terimler"));
    TERIM.forEach(function(z){var r=el("div","yrd-t"); r.appendChild(el("b","",z[0])); r.appendChild(document.createTextNode(": "+z[1])); k.appendChild(r)});
    y.appendChild(k); document.body.appendChild(y); document.body.style.overflow="hidden"; document.addEventListener("keydown",tus); x.focus();
  }
  window.Menu={TABS:TABS,bul:bul,coz:coz,yardim:yardim};
})();
