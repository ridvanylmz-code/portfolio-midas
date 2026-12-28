/* Şirket olayları (Analiz → Temel). Veri: data/olaylar.json (scripts/olaylar.py): ABD SEC, BIST TradingView haberleri. ES5; metin textContent ile yazılır. */
(function(){
  "use strict";
  var GUN=180, ILK=5;
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}
  function tr(d){return d.slice(8,10)+"."+d.slice(5,7)+"."+d.slice(0,4)}
  function fark(a,b){return Math.round((Date.parse(b+"T12:00:00Z")-Date.parse(a+"T12:00:00Z"))/864e5)}
  /* Son `gun` gündeki olaylar; onem verilirse yalnız onlar */
  function son(O,t,bugun,gun,onem){var h=O&&O.hisseler&&O.hisseler[t]; return ((h&&h.olaylar)||[]).filter(function(o){var g=fark(o.tarih,bugun); return g>=0&&g<=gun&&(!onem||onem.indexOf(o.onem)>=0)})}
  function satir(o){
    var r=el("div","kv"), a=el(/^https:\/\//.test(o.url||"")?"a":"span","",tr(o.tarih)); if(a.tagName==="A"){a.href=o.url;a.target="_blank";a.rel="noopener"}
    var m=el("span",o.onem==="kritik"?"dn":o.onem==="onemli"?"warn":"",o.metin); m.style.fontWeight=o.onem==="bilgi"?"400":"600"; m.style.maxWidth="72%"; r.appendChild(a); r.appendChild(m); return r;
  }
  function render(box,t,O,bugun){
    if(!O||!O.hisseler||!O.hisseler[t])return false;
    var L=son(O,t,bugun,GUN), w=el("div"), onde=L.filter(function(o){return o.onem!=="bilgi"}), ilk=onde.slice(0,ILK), kalan=L.filter(function(o){return ilk.indexOf(o)<0});
    w.appendChild(el("div","big","Şirket olayları"));
    if(!ilk.length)w.appendChild(el("div","sub","Son 6 ayda önemli olay görünmüyor."));
    ilk.forEach(function(o){w.appendChild(satir(o))});
    if(kalan.length){var d=document.createElement("details"); d.className="tx-d"; d.appendChild(el("summary","","Diğer olaylar ("+kalan.length+")")); kalan.forEach(function(o){d.appendChild(satir(o))}); w.appendChild(d)}
    var b=O.hisseler[t].bakildi||String(O.updated||"").slice(0,10); w.appendChild(el("div","sub","Kaynak: "+O.kaynak+(b?" · son bakış "+tr(b):"")+(O.hisseler[t].eski?" · bugün okunamadı, eski kayıt":""))); w.style.marginBottom="14px"; box.appendChild(w); return true;
  }
  window.OlayView={render:render,son:son};
})();
