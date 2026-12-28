/* "Bilanço ve beklenti" (Analiz › Temel) ve takvim etiketi (Fırsat › Bilanço). Veri: data/beklenti.json (scripts/beklenti.py). ES5. */
(function(){
  "use strict";
  var YON={yukari:["yükseliyor","up"],asagi:["düşüyor","dn"],karisik:["karışık","warn"],yatay:["değişmedi",""]};
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function n(v,d){return (v<0?"−":"")+Math.abs(v).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function kar(v){return v===null||v===undefined?"–":n(v,Math.abs(v)>=10?1:Math.abs(v)>0&&Math.abs(v)<.1?3:2)}
  function buyuk(v){return v>=1e12?n(v/1e12,2)+" trilyon":v>=1e9?n(v/1e9,1)+" mlr":n(v/1e6,1)+" mn"}
  function tr(d){return d.slice(8,10)+"."+d.slice(5,7)+"."+d.slice(0,4)}
  function yuzde(p){return "%"+n(Math.abs(p),Math.abs(p)<10?1:0)}
  function kv(w,a,b,c,alt){var r=el("div","kv"),s=el("span",c||"",b); s.style.maxWidth="66%"; s.style.textAlign="right"; r.appendChild(el("span","",a)); if(alt){var m=el("div","",alt); m.style.cssText="font-weight:400;color:var(--mut);font-size:12.5px"; s.appendChild(m)} r.appendChild(s); w.appendChild(r)}
  /* s: 1 üstünde, -1 altında, 0 beklentiye yakın */
  function soz(s){return s===1?["beklentinin üstünde","up"]:s===-1?["beklentinin altında","dn"]:["beklentiye yakın",""]}
  function etiket(D,t){var k=D&&D.symbols&&D.symbols[t], y=k&&YON[k.yon]; return y&&!k.az&&(k.yon==="yukari"||k.yon==="asagi")?["kâr tahmini "+y[0],y[1]]:null}
  function render(box,t,D,cur){
    var k=D&&D.symbols&&D.symbols[t], yok=D&&D.yok&&D.yok.indexOf(t)>=0; if(!k&&!yok)return false;
    var w=el("div"); w.style.marginBottom="16px"; w.appendChild(el("div","big","Bilanço ve beklenti")); box.appendChild(w);
    if(!k){w.appendChild(el("div","sub","Bu hisse için yayımlanmış analist tahmini bulunamadı.")); return true}
    var s=k.son;
    if(s){w.appendChild(el("div","sub","Son bilanço "+tr(s.tarih)));
      if(s.satis)kv(w,"Satış",soz(s.satis[3])[0]+(s.satis[3]?" ("+yuzde(s.satis[2])+")":""),soz(s.satis[3])[1],buyuk(s.satis[0])+", beklenti "+buyuk(s.satis[1]));
      if(s.kar&&!k.celiski)kv(w,"Hisse başı kâr",soz(s.kar[2])[0],soz(s.kar[2])[1],kar(s.kar[0])+", beklenti "+kar(s.kar[1]));
      if(s.kar&&k.celiski)kv(w,"Hisse başı kâr","kaynaklar farklı","warn","TradingView: "+soz(s.kar[2])[0]+", Yahoo: "+soz(k.ceyrek[k.ceyrek.length-1][3])[0])}
    var C=k.ceyrek||[]; if(C.length>1){var u=C.filter(function(c){return c[3]===1}).length, a=C.filter(function(c){return c[3]===-1}).length;
      kv(w,"Son "+C.length+" çeyrek kâr",u+" kez üstünde, "+a+" kez altında",u>a?"up":a>u?"dn":"",C.length-u-a?(C.length-u-a)+" kez beklentiye yakın":"")}
    if(k.tahmin&&k.yon){var y=YON[k.yon]; kv(w,"Kâr tahmini, 3 ayda",y[0],y[1]);
      ["Bu yıl","Gelecek yıl"].forEach(function(ad,i){var x=k.tahmin[i], m=k.analist&&k.analist[i]; if(x&&x[2]!==null)kv(w,ad,kar(x[2])+" → "+kar(x[0]),"",(m?m+" analist":"")+(x[1]!==null?(m?" · ":"")+"1 ay önce "+kar(x[1]):""))})}
    if(k.hedef){var f=(k.hedef[0]/k.hedef[2]-1)*100; kv(w,"Ortalama hedef fiyat",cur+n(k.hedef[0],k.hedef[0]<100?2:0),"",k.hedef[1]+" analist · fiyatın "+yuzde(f)+(f>=0?" üstünde":" altında"))}
    w.appendChild(el("div","sub","Tahminler hisse başına kârdır; kaynak TradingView ve Yahoo, son bakış "+tr(k.bakildi)+". "+(k.az&&k.yon?"Tahmini yalnız 1–2 analist veriyor, zayıf bilgidir. ":"")+"Birleşme ve tek seferlik kalemler farkı büyütebilir; hedef fiyatlar genelde iyimserdir. Bilgi içindir, alım nedeni değildir.")).style.marginTop="8px";
    return true;
  }
  window.BeklentiView={render:render,etiket:etiket};
})();
