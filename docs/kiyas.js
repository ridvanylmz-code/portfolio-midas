/* "Sektörüne göre" (Analiz › Temel). Veri: data/kiyas.json (scripts/kiyas.py). Çubuk: şirket benzerlerinin yüzde kaçından iyi. ES5. */
(function(){
  "use strict";
  var OLCU=[["fk","F/K",0,"ucuz","pahalı"],["fs","Fiyat / satış",0,"ucuz","pahalı"],["pd","Fiyat / defter değeri",0,"ucuz","pahalı"],["buyume","Satış büyümesi",1,"hızlı","yavaş"],["marj","Faaliyet marjı",1,"yüksek","düşük"],["borc","Borç / özsermaye",0,"az borçlu","çok borçlu"]];
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function f(v,yz){var a=Math.abs(v), t=a.toLocaleString("tr-TR",{minimumFractionDigits:a<10?1:0,maximumFractionDigits:a<10?1:0}); return (v<0?"−":"")+(yz?"%":"")+t}
  function hukum(y,o){return y===null?["–",""]:y>=67?[o[3],"up"]:y<=33?[o[4],"dn"]:["ortalarda","warn"]}
  function css(){
    if(document.getElementById("kys-css"))return; var s=document.createElement("style"); s.id="kys-css";
    s.textContent=".kys{padding:9px 0;border-bottom:1px solid var(--line)}.kys-u{display:flex;justify-content:space-between;gap:10px;font-size:14px}.kys-u b{font-weight:600}.kys-c{position:relative;height:6px;border-radius:3px;background:#1a2030;margin:7px 0 5px}"+
      ".kys-c i{position:absolute;left:50%;top:-2px;width:1px;height:10px;background:#55607a}.kys-c span{position:absolute;top:-3px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:#5aa9ff;box-shadow:0 0 0 2px #11151f}.kys-a{font-size:12.5px;color:var(--mut);font-variant-numeric:tabular-nums}";
    document.head.appendChild(s);
  }
  function render(box,t,D,TR){
    var k=D&&D.symbols&&D.symbols[t]; css();
    if(!k){var y=D&&D.yok&&D.yok[t]; if(!y)return false; box.appendChild(el("div","big","Sektörüne göre")); box.appendChild(el("div","sub","Kıyaslanmadı: "+y+".")); return true}
    var w=el("div"), iyi=0, kotu=0, n=0, L=[]; w.style.marginBottom="16px";
    OLCU.forEach(function(o){var x=k.olcu[o[0]]; if(!x||x[1]===null)return; if(x[2]!==null){n++;if(x[2]>=67)iyi++;if(x[2]<=33)kotu++} L.push([o,x])});
    w.appendChild(el("div","big","Sektörüne göre")); w.appendChild(el("div","sub",k.grup+" · "+k.n+" benzer şirket"));
    w.appendChild(el("div","sub",n+" ölçünün "+iyi+" tanesinde önde, "+kotu+" tanesinde geride."));
    L.forEach(function(p){var o=p[0],x=p[1],h=hukum(x[2],o),r=el("div","kys"),u=el("div","kys-u");
      u.appendChild(el("b","",o[1])); u.appendChild(el("span",h[1],h[0])); r.appendChild(u);
      if(x[2]!==null){var c=el("div","kys-c"), m=el("span"); c.appendChild(el("i")); m.style.left=Math.max(2,Math.min(98,x[2]))+"%"; c.appendChild(m); c.setAttribute("role","img"); c.setAttribute("aria-label","Benzerlerin yüzde "+x[2]+" kadarından iyi"); r.appendChild(c)}
      r.appendChild(el("div","kys-a",(x[0]===null?(o[0]==="fk"?"Zarar ettiği için F/K yok":"Şirkette veri yok"):"Şirket "+f(x[0],o[2])+((k.bizden||[]).indexOf(o[0])>=0?" (bilançodan)":""))+" · sektör ortancası "+f(x[1],o[2]))); w.appendChild(r)});
    w.appendChild(el("div","sub","Çubukta sağ taraf iyi, ortadaki çizgi sektörün ortası. Kaynak TradingView; "+(TR?"büyüme enflasyondan arındırılmadı. ":"")+"“Bilançodan” yazan rakam TradingView’de hatalı göründüğü için SEC / KAP verisinden alındı.")).style.marginTop="8px";
    box.appendChild(w); return true;
  }
  window.KiyasView={render:render,hukum:hukum};
})();
