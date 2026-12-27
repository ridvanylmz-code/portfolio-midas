/* Şirket karnesi (Analiz → Temel): beş soru, puanlar, uyarılar, çeyrek grafikleri, karşılaştırma tablosu.
   Veri: data/karne.json (scripts/karne.py). ES5; tüm metin textContent ile yazılır. Kişisel veri kullanmaz. */
(function(){
  "use strict";
  var S={iyi:["✓","up","İyi"],orta:["~","warn","Orta"],zayif:["✕","dn","Zayıf"],yok:["–","","Veri yok"]};
  var KISA=["Kâr","Büyüme","Sağlam","İyileşme","Ucuz"], AY=["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"];
  var NS="http://www.w3.org/2000/svg";
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function n(x,d){return (+x).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d}).replace("-","−")}
  function gun(iso){return (+iso.slice(8,10))+" "+AY[+iso.slice(5,7)-1]+" "+iso.slice(0,4)}
  function ay(iso){return AY[+iso.slice(5,7)-1]+" "+iso.slice(2,4)}
  function css(){
    if(document.getElementById("krn-css"))return;
    var s=document.createElement("style"); s.id="krn-css";
    s.textContent=
      ".krn-h{display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:2px}.krn-h b{font-size:17px}"+
      ".krn-z{margin:8px 0 6px;padding:10px 12px;border-radius:12px;background:#151b28;font-size:13.5px}"+
      ".krn-q{display:flex;gap:11px;align-items:flex-start;padding:10px 0;border-bottom:1px solid var(--line)}"+
      ".krn-i{flex:0 0 26px;height:26px;line-height:26px;text-align:center;border-radius:8px;background:#1a2030;font-weight:700}"+
      ".krn-i.up{background:rgba(61,220,132,.14)}.krn-i.warn{background:rgba(245,185,66,.14)}.krn-i.dn{background:rgba(255,92,108,.14)}"+
      ".krn-q .t{flex:1;min-width:0}.krn-q .t b{display:block}.krn-q .s{font-size:12.5px;font-weight:700}"+
      ".krn-p{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}.krn-p>.k{background:#151b28;border-radius:12px;padding:9px 10px;font-size:12px;color:var(--mut)}"+
      ".krn-p .k b{display:block;font-size:17px;color:var(--txt);font-variant-numeric:tabular-nums}.krn-p .k b.up{color:var(--up)}.krn-p .k b.dn{color:var(--dn)}.krn-p .k b.warn{color:var(--warn)}.krn-p>.ii-p{grid-column:1/-1}"+
      ".krn-l{margin:4px 0;padding:0;list-style:none}.krn-l li{padding:5px 0 5px 22px;position:relative;font-size:13.5px}.krn-l li:before{position:absolute;left:2px;font-weight:700}"+
      ".krn-l.a li:before{content:'+';color:var(--up)}.krn-l.e li:before{content:'!';color:var(--dn);left:5px}"+
      ".krn-g{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}.krn-g>div{background:#151b28;border-radius:12px;padding:9px 10px;min-width:0}"+
      ".krn-g .c{font-size:12px;color:var(--mut)}.krn-g .v{font-weight:700;font-size:15px;font-variant-numeric:tabular-nums}.krn-g svg{width:100%;height:46px;display:block;margin-top:4px}"+
      ".krn-g .x{display:flex;justify-content:space-between;font-size:11px;color:var(--mut)}"+
      ".krn-t{width:100%;border-collapse:collapse;font-size:12.5px;table-layout:fixed}.krn-t th{color:var(--mut);font-weight:600;font-size:11px;padding:6px 1px}.krn-t td{text-align:center;padding:9px 1px;border-top:1px solid var(--line);font-weight:700}"+
      ".krn-t th:first-child,.krn-t td:first-child{text-align:left}.krn-t tr.r{cursor:pointer}.krn-t tr.on td{background:rgba(90,169,255,.1)}"+
      "details.tx-d{margin-top:10px;border-top:1px solid var(--line);padding-top:8px}details.tx-d summary{cursor:pointer;color:var(--acc);font-weight:600;font-size:13.5px;padding:4px 0}"+
      ".krn-s{font-weight:700;margin:14px 0 2px}";
    document.head.appendChild(s);
  }
  /* Çubuk grafik: sıfır çizgisi veriye göre; eksik çeyrek boş kalır. */
  function cubuk(d){
    var W=160,H=46,ok=d.filter(function(x){return x!==null}), hi=Math.max.apply(null,ok.concat([0])), lo=Math.min.apply(null,ok.concat([0])), r=(hi-lo)||1, w=W/d.length;
    var s=document.createElementNS(NS,"svg"); s.setAttribute("viewBox","0 0 "+W+" "+H); s.setAttribute("preserveAspectRatio","none"); s.setAttribute("aria-hidden","true");
    d.forEach(function(x,i){ if(x===null)return;
      var y0=hi/r*H, h=Math.max(1,Math.abs(x)/r*H), q=document.createElementNS(NS,"rect");
      q.setAttribute("x",(i*w+w*.14).toFixed(1)); q.setAttribute("width",(w*.72).toFixed(1));
      q.setAttribute("y",(x>=0?Math.max(0,y0-h):Math.min(H-1,y0)).toFixed(1)); q.setAttribute("height",h.toFixed(1)); q.setAttribute("rx","1");
      q.setAttribute("fill",x<0?"#ff5c6c":"#5aa9ff"); q.setAttribute("opacity",i===d.length-1?"1":".55"); s.appendChild(q)});
    return s;
  }
  function para(x,p){var a=Math.abs(x),b=p==="USD"?"$":p==="TRY"?"₺":"",e=b?"":" "+p; return (x<0?"−":"")+b+(a>=1000?n(a/1000,1)+" mlr":n(a,a<10?1:0)+" mn")+e}
  function sonu(d){for(var i=d.length-1;i>=0;i--)if(d[i]!==null)return d[i];return null}
  function kart(g,ad,d,f,don){
    if(d.filter(function(x){return x!==null}).length<4)return;
    var k=el("div"), v=sonu(d); k.appendChild(el("div","c",ad)); k.appendChild(el("div","v"+(v<0?" dn":""),f(v))); k.appendChild(cubuk(d));
    var x=el("div","x"); x.appendChild(el("span","",ay(don[0]))); x.appendChild(el("span","",ay(don[don.length-1]))); k.appendChild(x); g.appendChild(k);
  }
  function sayi(k,s){return k.sorular.filter(function(q){return q.sonuc===s}).length}
  /* Şirket ile zamanlama ayrı sorulardır: iyi şirket + zayıf trend = bekle. */
  function zaman(k,tr){
    if(!tr)return null;
    var iyi=sayi(k,"iyi"), kotu=sayi(k,"zayif"), p=tr.points, c="Şirket: "+iyi+" iyi, "+kotu+" zayıf · Trend "+p+"/7. ";
    if(p<=2)return [c+(iyi>=3?"Şirket iyi görünüyor ama fiyat düşüşte; zamanı değil.":kotu>=3?"Ne şirket ne fiyat güç veriyor.":"Şirket karışık, fiyat düşüşte."),"dn"];
    if(p>=5)return [c+(iyi>=3?"Şirket de fiyat da güçlü.":kotu>=3?"Fiyat güçlü, bilanço zayıf: yükselişi beklenti taşıyor.":"Fiyat güçlü, bilanço karışık."),iyi>=3?"up":"warn"];
    return [c+"Fiyat kararsız.","warn"];
  }
  function render(box,t,KD,o){
    css(); o=o||{};
    var k=KD&&KD.symbols&&KD.symbols[t]; if(!k)return false;
    var h=el("div","krn-h"); var b=el("b","","Şirket karnesi"), pop=el("div"); h.appendChild(b);
    h.appendChild(el("span","sub",gun(k.donem)+" · "+k.dayanak+(k.para==="TRY"?", enflasyondan arındırılmış":"")+(k.stale?" · ESKİ":""))); box.appendChild(h);
    if(window.Info)Info.tip(b,"bessoru",null,pop); box.appendChild(pop);
    var z=zaman(k,o.trend); if(z)box.appendChild(el("div","krn-z "+z[1],z[0]));
    k.sorular.forEach(function(q){var s=S[q.sonuc]||S.yok, r=el("div","krn-q"), x=el("div","t");
      r.appendChild(el("span","krn-i "+s[1],s[0])); x.appendChild(el("b","",q.soru)); x.appendChild(el("span","sub",q.metin)); r.appendChild(x);
      r.appendChild(el("span","s "+s[1],s[2])); box.appendChild(r)});
    var p=k.puan, g=el("div","krn-p");
    function pk(ad,key,v,c){var x=el("div","k"),l=el("span","",ad); x.appendChild(l); if(window.Info)Info.tip(l,key,null,g); x.appendChild(el("b",c||"",v)); g.insertBefore(x,g.querySelector(".ii-p"))}
    pk("Piotroski","piotroski",p.piotroski[0]+"/"+p.piotroski[1],p.piotroski[1]<7?"":p.piotroski[0]>=7?"up":p.piotroski[0]<=3?"dn":"warn");
    pk("Altman","altman",p.altman===null?"–":n(p.altman,1),p.altman===null?"":p.altman>2.6?"up":p.altman<1.1?"dn":"warn");
    pk("Beneish","beneish",p.beneish===null?"–":n(p.beneish,2),p.beneish===null?"":p.beneish>-1.78?"warn":"up");
    box.appendChild(g);
    [["arti","a","Güçlü yönler"],["eksi","e","Dikkat"]].forEach(function(y){
      if(!k[y[0]].length)return; box.appendChild(el("div","krn-s",y[2])); var u=el("ul","krn-l "+y[1]);
      k[y[0]].forEach(function(m){u.appendChild(el("li","",m))}); box.appendChild(u)});
    var s=k.seri; if(s){
      var gr=el("div","krn-g"), pf=function(v){return para(v,k.para)};
      kart(gr,"Çeyrek satışı",s.satis,pf,s.donem); kart(gr,"Faaliyet marjı",s.marj,function(v){return (v<0?"−":"")+"%"+n(Math.abs(v),0)},s.donem);
      kart(gr,"Serbest nakit akışı",s.sna,pf,s.donem); /* 4. çeyrek hisse sayısı ayrı yayımlanmaz: o çeyrekler atlanır */
      var hv=[],hd=[]; s.hisse.forEach(function(x,i){if(x!==null){hv.push(x);hd.push(s.donem[i])}});
      kart(gr,"Hisse sayısı",hv,function(v){return n(v,0)+" mn"},hd);
      if(gr.childNodes.length)box.appendChild(gr)}
    return true;
  }
  function tablo(KD,liste,cur,pick){
    css(); var L=(liste||[]).filter(function(t){return KD&&KD.symbols&&KD.symbols[t]}); if(L.length<2)return null;
    var w=el("div","body"); w.appendChild(el("div","big","Yan yana"));
    var tb=el("table","krn-t"), hr=el("tr"); hr.appendChild(el("th","","Hisse")); KISA.forEach(function(x){hr.appendChild(el("th","",x))}); tb.appendChild(hr);
    L.forEach(function(t){var r=el("tr","r"+(t===cur?" on":"")); r.appendChild(el("td","",t));
      KD.symbols[t].sorular.forEach(function(q){var s=S[q.sonuc]||S.yok, d=el("td",s[1],s[0]); d.setAttribute("aria-label",s[2]); r.appendChild(d)});
      r.addEventListener("click",function(){pick(t)}); tb.appendChild(r)});
    w.appendChild(tb); w.appendChild(el("div","sub","✓ iyi · ~ orta · ✕ zayıf · – veri yok")); return w;
  }
  window.KarneView={render:render,tablo:tablo,zaman:zaman};
})();
