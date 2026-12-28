/* Sektör ısı tablosu (Piyasa › Sektörler): getiri ya da endekse göre fark, dört süre; sıranın 4 haftalık değişimi.
   Veri: market.json groups/benchmarks ve data/sektor_sira.json (scripts/sektor_sira.py). Her hücrede sayı yazar, renk yalnız yardımcıdır. ES5. */
(function(){
  "use strict";
  var SURE=[["w","Hafta"],["m1","1 ay"],["m3","3 ay"],["m6","6 ay"]], MOD="getiri", ACIK={};
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function sy(v){var a=Math.abs(v), t=a.toLocaleString("tr-TR",{minimumFractionDigits:a<10?1:0,maximumFractionDigits:a<10?1:0}); return (/^[0,]+$/.test(t)?"":v>0?"+":"−")+t}
  function css(){
    if(document.getElementById("isi-css"))return; var s=document.createElement("style"); s.id="isi-css";
    s.textContent=".isi{width:100%;border-collapse:separate;border-spacing:2px;table-layout:fixed;margin:4px 0 14px;font-variant-numeric:tabular-nums}.isi th{color:var(--mut);font-size:11px;font-weight:600;padding:4px 0;text-align:center}.isi th:first-child,.isi td:first-child{text-align:left;width:38%}"+
      ".isi td{height:36px;padding:0 2px;text-align:center;font-size:13px;font-weight:600;border-radius:5px;color:#fff}.isi td:first-child{font-size:12.5px;line-height:1.2;color:var(--txt);overflow-wrap:anywhere;hyphens:auto;padding-right:4px}.isi td.s{font-size:12.5px;color:var(--mut);white-space:nowrap}.isi td.s small{display:block;font-size:10.5px;line-height:1}"+
      ".isi tr.e td{border-radius:0;border-bottom:1px solid var(--line);color:var(--mut)}.isi-b{border:0;background:transparent;color:#5aa9ff;font:inherit;font-size:14px;font-weight:600;padding:10px 0 2px;cursor:pointer}";
    document.head.appendChild(s);
  }
  /* Sütun başına ölçek: en uçtaki değerler tabloyu soldurmasın diye %85'lik dilim tam renktir */
  function tavan(G,k,mod){var a=G.map(function(g){return deger(g,k,mod)}).filter(function(v){return v!==null}).map(Math.abs).sort(function(x,y){return x-y}); return Math.max(a.length?a[Math.floor((a.length-1)*.85)]:1,.5)}
  function deger(g,k,mod){var v=((mod==="fark"?g.rs:g.perf)||{})[k]; return typeof v==="number"?v:null}
  function renk(v,t){var a=Math.min(1,Math.abs(v)/t); return a<.08?"#1a2030":"rgba("+(v>0?"34,150,90":"205,55,72")+","+(.16+.74*a).toFixed(2)+")"}
  /* 4 hafta öncesinin sırası: veri gününden en az 25 gün eski en yakın kayıt → {gun, S} | null */
  function once(SR,gun){var L=Object.keys((SR&&SR.haftalar)||{}).sort().reverse(); for(var i=0;i<L.length;i++){var f=(Date.parse(gun)-Date.parse(L[i]))/864e5; if(f>=25)return f<=40?{gun:L[i],S:SR.haftalar[L[i]]}:null} return null}
  function siralar(G){var o={},s={}; G.filter(function(g){return g.rs&&typeof g.rs.score==="number"&&!g.stale}).sort(function(a,b){return b.rs.score-a.rs.score}).forEach(function(g){s[g.kind]=(s[g.kind]||0)+1;o[g.sym]=s[g.kind]}); return o}
  function render(box,M,SR,cfg,bugun){
    css(); var G=M.groups||[]; if(!G.length)return; var kart=el("div","sx-card"), bas=el("div","sx-h"), seg=el("div","sx-seg"), ic=el("div");
    bas.appendChild(el("div","sx-t","Isı tablosu")); kart.appendChild(bas);
    [["getiri","Getiri"],["fark","Endekse göre"]].forEach(function(m){var b=el("button",MOD===m[0]?"on":"",m[1]); b.type="button"; b.setAttribute("aria-pressed",MOD===m[0]?"true":"false");
      b.onclick=function(){MOD=m[0]; Array.prototype.forEach.call(seg.children,function(x){var on=x===b; x.className=on?"on":""; x.setAttribute("aria-pressed",on?"true":"false")}); ciz()}; seg.appendChild(b)});
    kart.appendChild(seg); kart.appendChild(ic); box.appendChild(kart);
    var R=siralar(G), E=once(SR,bugun), bp=((M.benchmarks||{})[cfg.bench]||{}).perf;
    function ciz(){
      ic.textContent="";
      ["sektör","tema"].forEach(function(k){
        var L=G.filter(function(g){return g.kind===k}).sort(function(a,b){return (R[a.sym]||99)-(R[b.sym]||99)}); if(!L.length)return;
        var acik=ACIK[k+cfg.bench]||L.length<=13, T={}, t=el("table","isi"), h=el("tr"); SURE.forEach(function(s){T[s[0]]=tavan(L,s[0],MOD)});
        h.appendChild(el("th","",k==="tema"?"Tema":"Sektör")); h.appendChild(el("th","","Sıra")); SURE.forEach(function(s){h.appendChild(el("th","",s[1]))}); t.appendChild(h);
        if(MOD==="getiri"&&bp){var e=el("tr","e"); e.appendChild(el("td","",cfg.bench+" (endeks)")); e.appendChild(el("td","")); SURE.forEach(function(s){e.appendChild(el("td","",typeof bp[s[0]]==="number"?sy(bp[s[0]]):"–"))}); t.appendChild(e)}
        (acik?L:L.slice(0,8).concat(L.slice(-4))).forEach(function(g,i){
          if(!acik&&i===8){var ar=el("tr"), ac=el("td"), bt=el("button","isi-b","Aradaki "+(L.length-12)+(k==="tema"?" temayı":" sektörü")+" göster"); ac.colSpan=6; ac.style.width="auto"; bt.type="button"; bt.onclick=function(){ACIK[k+cfg.bench]=1;ciz()}; ac.appendChild(bt); ar.appendChild(ac); t.appendChild(ar)}
          var r=el("tr"), sd=el("td","s",R[g.sym]||"–"), o=E&&E.S[g.sym], f=o&&R[g.sym]?o[0]-R[g.sym]:null;
          if(f!==null){var z=el("small",Math.abs(f)<3?"":f>0?"up":"dn",f>0?"▲"+f:f<0?"▼"+(-f):"="); z.setAttribute("aria-label",f>0?f+" sıra yükseldi":f<0?(-f)+" sıra düştü":"değişmedi"); sd.appendChild(z)}
          r.appendChild(el("td","",(g.name==="Telekomünikasyon"?"Telekom":g.name)+(g.stale?" (eski)":""))); r.appendChild(sd);
          SURE.forEach(function(s){var v=deger(g,s[0],MOD), d=el("td","",v===null?"–":sy(v)); d.style.background=v===null?"transparent":renk(v,T[s[0]]); r.appendChild(d)}); t.appendChild(r)});
        ic.appendChild(t)});
      ic.appendChild(el("div","sx-s",(MOD==="getiri"?"Yüzde getiri":"Endeksle getiri farkı, puan")+(M.groups[0].close==null?"; grup içindeki hisselerin ortancası":"; sektör fonunun fiyatından")+". Renk her sütunda ayrı ölçeklenir."+
        (E?" ▲▼ "+E.gun.slice(8,10)+"."+E.gun.slice(5,7)+" sırasına göre"+(SR.geriye.indexOf(E.gun)>=0?" (geçmiş fiyatlardan hesaplandı)":"")+"; 1–2 sıralık oynama önemsizdir.":"")+" Bilgi içindir, alım nedeni değildir."));
    }
    ciz();
  }
  window.IsiView={render:render,once:once,siralar:siralar,renk:renk,sy:sy};
})();
