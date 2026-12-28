/* Hisse taraması ve bilanço takvimi (Fırsat › Tarama ve Bilanço). Veri: market.json `tarama` (scripts/hisse_tarama.py), `stocks[].earn_next`, karne.json.
   Elek kodları `engel` sunucuda konur; burada yalnız gizlenir/gösterilir. Bilgi amaçlıdır. ES5; metin textContent ile yazılır. */
(function(){
  "use strict";
  var AY=["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"], GUN=60;
  var ELEK=[["sektor","Sektörü zayıf"],["sulanma","Sermaye artırımı riski"],["bilanco","Bilançoya ≤2 gün"],["kalite","Bilançosu zayıf"],["uzamis","Fazla yükselmiş"]];
  var NOKTA={iyi:["●","up"],orta:["●","warn"],zayif:["●","dn"],yok:["○",""]};
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function n(x,d){return x===null||x===undefined||isNaN(+x)?"–":(+x).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function gunAd(i){return (+i.slice(8,10))+" "+AY[+i.slice(5,7)-1]}
  function fark(a,b){return Math.round((Date.parse(b+"T12:00:00Z")-Date.parse(a+"T12:00:00Z"))/864e5)}
  function ekle(i,g){return new Date(Date.parse(i+"T12:00:00Z")+g*864e5).toISOString().slice(0,10)}

  /* BIST: açıklanmış tarih yoksa son bilanço döneminden sonraki dönemin yasal son günü (konsolide: ara dönem 40, 6 aylık 50, yıllık 70 gün) */
  function yasal(donem){
    if(!/^\d{4}-\d{2}/.test(donem||""))return null;
    var y=+donem.slice(0,4), a=+donem.slice(5,7)+3; if(a>12){a-=12;y++}
    var son=y+"-"+(a<10?"0":"")+a+"-"+(a===6||a===9?"30":"31"); son=ekle(son,a===12?70:a===6?50:40);
    var g=new Date(son+"T12:00:00Z").getUTCDay(); return g===6?ekle(son,2):g===0?ekle(son,1):son;   /* hafta sonuysa pazartesi */
  }
  function takvim(M,P,KRN,bist,bugun){
    var S=(M&&M.stocks)||{}, K=(KRN&&KRN.symbols)||{}, tut=Object.keys((P&&P.portfolio)||{}), T=tut.concat(((P&&P.watchlist)||[]).filter(function(t){return tut.indexOf(t)<0})), var_=[], yok=[];
    T.forEach(function(t){
      var d=(S[t]||{}).earn_next, o={t:t,elde:tut.indexOf(t)>=0};
      if(d&&d>=bugun){o.d=d;o.gun=fark(bugun,d);var_.push(o);return}
      var y=bist?yasal((K[t]||{}).donem):null;
      if(y){o.d=y;o.gun=fark(bugun,y);o.yasal=true;var_.push(o)}else if(S[t]&&(!bist||K[t]))yok.push(t)});
    var_.sort(function(a,b){return a.d<b.d?-1:a.d>b.d?1:0});
    return {yakin:var_.filter(function(o){return !o.yasal&&o.gun<=GUN}),uzak:var_.filter(function(o){return !o.yasal&&o.gun>GUN}),yasal:var_.filter(function(o){return o.yasal}),yok:yok};
  }
  /* Kapalı elekler. BIST'te sektör eleği baştan kapalı: orada sınamayı geçemedi, yalnız uyarı (SINAMA2.md) */
  function kapali(pz){try{var x=JSON.parse(localStorage.getItem("pm_elek_"+pz)||(pz==="bist"?'["sektor"]':"[]"));return x instanceof Array?x:[]}catch(e){return []}}
  function yaz(pz,a){try{localStorage.setItem("pm_elek_"+pz,JSON.stringify(a))}catch(e){}}
  /* Açık eleklere takılmayanlar */
  function suz(L,acik){return L.filter(function(x){return !(x.engel||[]).some(function(k){return acik.indexOf(k)>=0})})}

  function kart(box,b,s){var c=el("div","sx-card");c.appendChild(el("div","sx-t",b));if(s)c.appendChild(el("div","sx-s",s));box.appendChild(c);return c}
  function satir(c,sol,kucuk,sag,cls){var r=el("div","sx-row"),h=el("div","sx-r1"),m=el("div","sx-nm",sol);r.style.cursor="default";if(kucuk)m.appendChild(el("small","",kucuk));h.appendChild(m);h.appendChild(el("span","sx-v "+(cls||""),sag));r.appendChild(h);c.appendChild(r);return r}
  function render(box,x){
    var M=x.M||{}, bist=x.bench!=="SPY", pz=bist?"bist":"us", cur=x.cur, bugun=x.bugun||new Date().toLocaleDateString("en-CA",{timeZone:"Europe/Istanbul"});
    /* 1. takvim (x.bolum "tarama" değilse) */
    if(x.bolum==="tarama"){}
    else if(!x.P)kart(box,"Bilanço takvimi","Portföy kilitli; kendi hisselerin için parolayla aç.");
    else{
      var V=takvim(M,x.P,x.KRN,bist,bugun), c=kart(box,"Bilanço takvimi","Elindeki ve takip listendeki hisseler. Bilançodan 2 işlem günü önce 1 ticaret porsiyonu nakde alınır; yeni alım bilanço sonrasına kalır.");
      V.yakin.forEach(function(o){var r=satir(c,o.t,o.elde?"elinde":"takipte",gunAd(o.d)+" · "+(o.gun===0?"bugün":o.gun+" gün"),o.gun<=3?"dn":o.gun<=10?"warn":""), b=window.BeklentiView&&BeklentiView.etiket(x.BEK,o.t);
        if(b)r.appendChild(el("div","sx-r2 "+b[1],b[0]+" (3 ay)"))});
      if(!V.yakin.length)c.appendChild(el("div","sx-s","Önümüzdeki "+GUN+" günde açıklanmış tarih yok."));
      if(V.uzak.length)c.appendChild(el("div","sx-r2","Daha sonra: "+V.uzak.map(function(o){return o.t+" "+gunAd(o.d)}).join(" · ")));
      if(V.yasal.length){var g={};V.yasal.forEach(function(o){(g[o.d]=g[o.d]||[]).push(o.t)});
        Object.keys(g).sort().forEach(function(d){var gc=d<bugun;c.appendChild(el("div","sx-r2"+(gc?" warn":""),(gc?"Yasal süresi "+gunAd(d)+" günü doldu, ek süre almış olabilir: ":"Gün açıklanmadı, yasal son gün "+gunAd(d)+": ")+g[d].join(", ")))});
        c.appendChild(el("div","sx-r2","Yasal gün konsolide bilanço içindir; konsolide etmeyen şirkette 10 gün erken. SPK ek süre verebilir."))}
      if(V.yok.length)c.appendChild(el("div","sx-r2 warn","Tarihi bulunamadı: "+V.yok.join(", ")));
      c.appendChild(el("div","sx-r2","Tarihler TradingView tahminidir, şirket değiştirebilir."));
    }
    if(x.bolum==="takvim")return;
    /* 2. tarama */
    var Z=M.tarama, k=kart(box,"Hisse taraması","Trendi güçlü ve endeksten iyi giden hisseler. Bir araştırma listesidir, al önerisi değil: bu sıralama henüz sınanmadı, her hafta kaydedilip ölçülecek.");
    if(!Z||!Z.liste){k.appendChild(el("div","sx-s","Tarama verisi bir sonraki sektör güncellemesinde gelir."));return}
    var huni=el("div","sx-r2",(Z.huni||[]).map(function(h){return h[0]+": "+n(h[1],0)}).join(" → "));k.appendChild(huni);
    k.appendChild(el("div","sx-nh","Elekler (✕ = gizli; dokunup aç/kapat)"));
    var chips=el("div","sx-chips"), out=el("div");k.appendChild(chips);k.appendChild(out);
    var tut=(x.P&&x.P.portfolio)||{};
    function ciz(){
      var kp=kapali(pz), acik=ELEK.map(function(e){return e[0]}).filter(function(e){return kp.indexOf(e)<0}), L=suz(Z.liste,acik);
      chips.textContent="";out.textContent="";
      ELEK.forEach(function(e){var a=acik.indexOf(e[0])>=0, s=Z.liste.filter(function(q){return (q.engel||[]).indexOf(e[0])>=0}).length, b=el("button","sx-chip"+(a?" dn":""),(a?"✕ ":"")+e[1]+" ("+s+")");
        b.type="button";b.style.color=a?"":"inherit";b.style.font="inherit";b.style.fontSize="12.5px";b.onclick=function(){var y=kapali(pz),i=y.indexOf(e[0]);if(i<0)y.push(e[0]);else y.splice(i,1);yaz(pz,y);ciz()};chips.appendChild(b)});
      out.appendChild(el("div","sx-nh",L.length+" / "+Z.liste.length+" hisse"));
      if(!L.length)out.appendChild(el("div","sx-s","Bütün eleklerden geçen hisse yok. Bu da bir cevaptır: şu an zorlamaya gerek yok."));
      L.forEach(function(q){
        var r=satir(out,q.t,(x.gizli?"":tut[q.t]?"elinde · ":"")+String(q.name||"").slice(0,26),"endekse göre "+(q.rs>0?"+":"−")+n(Math.abs(q.rs),0),"up");
        r.appendChild(el("div","sx-r2",(q.gn||q.g)+" · "+n(q.close,2)+" · trend "+q.trend+"/7 · "+n(q.mcap_bn,1)+" mlr "+cur+" · stop ≈ "+n(q.stop_atr,2)+(q.earn_next?" · bilanço "+gunAd(q.earn_next):"")));
        var d=el("div","sx-r2");
        if(q.soru){d.appendChild(el("span","","Karne "));["Kârlı","Büyüyor","Sağlam","İyileşiyor","Ucuz"].forEach(function(a,i){var m=NOKTA[q.soru[i]]||NOKTA.yok;d.appendChild(el("span",m[1],m[0]+" "+a))})}
        else d.appendChild(el("span","","Karne henüz yok"));
        r.appendChild(d);
        var u=(q.engel||[]).map(function(e){return (ELEK.filter(function(z){return z[0]===e})[0]||[e,e])[1]});
        if(!q.sulanma||q.sulanma==="Doğrulanamadı")u.push("sermaye artırımı riski taranmadı"); else if(q.sulanma==="Orta")u.push("sermaye artırımı riski orta");
        if(u.length)r.appendChild(el("div","sx-r2 warn","Dikkat: "+u.join(" · ")));
      });
    }
    ciz();
  }
  window.TaramaView={render:render,takvim:takvim,yasal:yasal,suz:suz};
})();
