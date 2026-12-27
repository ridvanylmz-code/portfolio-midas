/* Portföy riski (mini uygulama): alım boyu, birlikte hareket eden hisseler, kötü gün, pozisyon riski.
   Veri: portföy (P), günlük mumlar (bars.json / bars-bist.json), market.json. Elle giriş gerekmez; hesap yalnız tarayıcıda, hiçbir şey dışarı gitmez.
   Sınırlar: porsiyon riski %1, tek hisse %20, tema %30, nakit bandının alt sınırı. ES5; tüm metin textContent ile yazılır. */
(function(){
  "use strict";
  var ESIK=0.6, EN_AZ=60, CEYREK=63, HISSE_MAX=20, TEMA_MAX=30, RISK=1, ISI_MAX=6;   /* ESIK, EN_AZ, CEYREK: teknik/kod/birlikte.py ile aynı */
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function n(x,d){return x===null||x===undefined||isNaN(+x)?"–":(+x).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function adetTxt(x){return (+x).toLocaleString("tr-TR",{maximumFractionDigits:2})}
  function ort(a){return a.reduce(function(s,x){return s+x},0)/a.length}
  function kov(a,b){var x=ort(a),y=ort(b),s=0;for(var i=0;i<a.length;i++)s+=(a[i]-x)*(b[i]-y);return s/(a.length-1)}
  function kor(a,b){var v=Math.sqrt(kov(a,a)*kov(b,b));return v>0?kov(a,b)/v:null}

  /* İki ya da daha çok hissenin ortak günlerdeki getirileri */
  function getiriler(BARS,T){
    var B=(BARS&&BARS.bars)||{}, M=T.map(function(t){var m={};(B[t]||[]).forEach(function(b){if(+b[4]>0)m[b[0]]=+b[4]});return m});
    if(!T.length)return [];
    var D=Object.keys(M[0]).filter(function(d){return M.every(function(m){return m[d]})}).sort();
    return M.map(function(m){return D.slice(1).map(function(d,i){return m[d]/m[D[i]]-1})});
  }
  function ciftler(BARS,T){
    var o=[]; for(var i=0;i<T.length;i++)for(var j=i+1;j<T.length;j++){
      var g=getiriler(BARS,[T[i],T[j]]); if(g[0].length<EN_AZ)continue;
      var u=kor(g[0],g[1]), k=kor(g[0].slice(-CEYREK),g[1].slice(-CEYREK)); if(u===null||k===null)continue;
      o.push({a:T[i],b:T[j],uzun:u,kisa:k,m:Math.max(u,k)})}
    return o.sort(function(x,y){return y.m-x.m});
  }
  /* Eşiği geçen çiftlerden zincirle gruplar */
  function gruplar(C,T){
    var g={}; T.forEach(function(t){g[t]=t});
    C.forEach(function(c){if(c.m>=ESIK){var x=g[c.a],y=g[c.b];if(x!==y)T.forEach(function(t){if(g[t]===y)g[t]=x})}});
    var o={}; T.forEach(function(t){(o[g[t]]=o[g[t]]||[]).push(t)});
    return Object.keys(o).map(function(k){return o[k]}).filter(function(x){return x.length>1});
  }
  /* Bugünkü ağırlıklarla son ~9 ayı yeniden yaşasaydı: en kötü %5 günün ortalaması + her hissenin bu kayıptaki payı */
  function kotuGun(BARS,rows){
    var R=rows.filter(function(r){return (((BARS&&BARS.bars)||{})[r.t]||[]).length>EN_AZ}), eksik=rows.filter(function(r){return R.indexOf(r)<0}).map(function(r){return r.t});
    if(!R.length)return null;
    var G=getiriler(BARS,R.map(function(r){return r.t})); if(G[0].length<EN_AZ)return null;
    var gun=G[0].map(function(_,i){return {i:i,x:R.reduce(function(s,r,k){return s+r.w*G[k][i]},0)}}).sort(function(a,b){return a.x-b.x}), k=Math.max(3,Math.round(gun.length*0.05)), kt=gun.slice(0,k), top=ort(kt.map(function(g){return g.x}));
    if(!(top<0))return null;
    return {gun:G[0].length,kayip:-top,enkotu:-gun[0].x,eksik:eksik,pay:R.map(function(r,j){return {t:r.t,w:r.w,pay:r.w*ort(kt.map(function(g){return G[j][g.i]}))/top*100}}).sort(function(a,b){return b.pay-a.pay})};
  }

  /* Alım boyu. b = SectorView.book çıktısı. Her sınır para olarak "yer" verir; en darı belirler. */
  function boy(b,M,t,e,s,riskPct){
    var S=((M&&M.stocks)||{}), st=S[t]||{}, r=(M&&M.regime)||{}, alt=+((r.cash_target||[])[0])||0, kod=r.kural&&r.kural.kod, tema=st.group_name||st.group||null, hv=0, tv=0;
    if(!(e>0)||!(s>0)||s>=e)return {hata:"Stop giriş fiyatının altında olmalı."};
    b.rows.forEach(function(x){var q=S[x.t]||{};if(x.t===t)hv=x.v;if(tema&&(q.group_name||q.group)===tema)tv+=x.v});
    var L=[["risk","porsiyon riski %"+n(riskPct,riskPct%1?2:0),b.eq*riskPct/100/(e-s)*e],["hisse","tek hisse %"+HISSE_MAX,b.eq*HISSE_MAX/100-hv],["nakit","nakit alt sınırı %"+n(alt,0),b.cash-b.eq*alt/100]];
    if(tema)L.push(["tema",tema+" teması %"+TEMA_MAX,b.eq*TEMA_MAX/100-tv]);
    if(kod==="risk-off")L.push(["rejim","rejim risk-off",0]);
    L.sort(function(x,y){return x[2]-y[2]});
    var yer=Math.max(0,L[0][2]), a=yer/e; a=M&&M.kesirli&&a<10?Math.floor(a*100)/100:Math.floor(a+1e-9);
    return {adet:a,tutar:a*e,neden:L[0][0],nedenAd:L[0][1],kayip:a*(e-s),kayipPct:b.eq?a*(e-s)/b.eq*100:0,uzak:(e-s)/e*100,sinir:L,tema:tema};
  }
  /* Sektör süzgeci (SINAMA2.md): grubun fiyatı 200 günlük ortalamasının altındaysa zayıf. BIST grubunda üye çoğunluğu kullanılır. true/false/null */
  function zayif(M,t){
    var s=((M&&M.stocks)||{})[t]||{}, g=((M&&M.groups)||[]).filter(function(x){return x.sym===s.group})[0]; if(!g)return null;
    if(g.close&&g.sma200)return g.close<g.sma200;
    var c=((g.trend||{}).checks||[]).filter(function(k){return /SMA200 üstünde/.test(k[0])})[0]; return c?!c[1]:null;
  }
  function stopSec(P,M,t,px){
    var u=+(((P&&P.position_levels)||{})[t]||{}).stop_loss, a=+(((M&&M.stocks)||{})[t]||{}).stop_atr;
    return u>0&&u<px?[u,"senin stopun"]:a>0&&a<px?[a,"ATR önerisi"]:null;
  }
  function liste(P,Q,M,BARS,b,riskPct){
    var tut=b.rows.map(function(x){return x.t}), T=tut.concat(((P&&P.watchlist)||[]).filter(function(t){return tut.indexOf(t)<0})), C=ciftler(BARS,T);
    return T.map(function(t){
      var px=+((((Q&&Q.quotes)||{})[t]||{}).c||(((M&&M.stocks)||{})[t]||{}).close)||null, st=px?stopSec(P,M,t,px):null, el0=tut.indexOf(t)>=0, o={t:t,elde:el0,px:px,stop:st&&st[0],stopAd:st&&st[1],uyari:[]};
      if(!st){o.hata=px?"stop seviyesi yok":"fiyat yok";return o}
      o.boy=boy(b,M,t,px,st[0],riskPct);
      var v=(((M&&M.stocks)||{})[t]||{}).verdict; if(/^(Uzak|Azalt)/.test(v||""))o.uyari.push("momentum zayıf ("+v+")");
      if(zayif(M,t))o.uyari.push("sektörü zayıf (200 gün altı)");
      var br=C.filter(function(c){return c.m>=ESIK&&(c.a===t||c.b===t)&&tut.indexOf(c.a===t?c.b:c.a)>=0}).map(function(c){return c.a===t?c.b:c.a});
      if(br.length)o.uyari.push("elindeki "+br.join(", ")+" ile birlikte hareket ediyor");
      if(b.rows.some(function(x){return x.t===t&&x.below}))o.uyari.unshift("stop altında; alım değil satış konusu");
      return o});
  }
  /* Bütün alımları durduran ortak neden */
  function kapali(b,M){
    var r=(M&&M.regime)||{}, alt=+((r.cash_target||[])[0])||0;
    if(r.kural&&r.kural.kod==="risk-off")return "Rejim risk-off: yeni alım yok.";
    if(b.cashPct<=alt)return "Nakit %"+n(b.cashPct,1)+"; alt sınır %"+n(alt,0)+". Bu sınırın üstüne çıkana kadar yeni alım yok.";
    return null;
  }

  function kart(box,baslik,alt){var c=el("div","sx-card");c.appendChild(el("div","sx-t",baslik));if(alt)c.appendChild(el("div","sx-s",alt));box.appendChild(c);return c}
  function satir(c,sol,sag,cls,alt){var r=el("div","sx-row"),h=el("div","sx-r1");r.style.cursor="default";h.appendChild(el("div","sx-nm",sol));h.appendChild(el("span","sx-v "+(cls||""),sag));r.appendChild(h);(alt||[]).forEach(function(a){if(a)r.appendChild(el("div","sx-r2 "+(a[1]||""),a[0]))});c.appendChild(r);return r}
  function render(box,x){
    var P=x.P,Q=x.Q,M=x.M,B=x.BARS,b=x.book,hide=x.hide,cur=x.cur; if(M)M.kesirli=cur==="$";
    function para(v){return hide?"*****":cur+n(v,0)}
    var K=kotuGun(B,b.rows.map(function(r){return {t:r.t,w:r.w}})), T=b.rows.map(function(r){return r.t}), W={}; b.rows.forEach(function(r){W[r.t]=r.w});
    /* 1. özet */
    var c=kart(box,"Portföy riski");
    satir(c,"Bütün stoplar çalışırsa","−%"+n(b.heatPct,1),b.heatPct>ISI_MAX?"dn":"up",[[para(b.heat)+" · öneri en çok %"+ISI_MAX]]);
    if(K)satir(c,"Kötü bir gün","−%"+n(K.kayip,1),"warn",[[para(K.kayip/100*b.eq)+" · bugünkü portföyle son "+K.gun+" günün en kötü %5'inin ortalaması; en kötüsü −%"+n(K.enkotu,1)],
      ["Kaybın kaynağı: "+K.pay.slice(0,3).map(function(p){return p.t+" %"+n(p.pay,0)+" (portföyde %"+n(p.w,0)+")"}).join(" · ")],K.eksik.length?["Fiyat geçmişi eksik, hesaba girmedi: "+K.eksik.join(", "),"warn"]:null]);
    else c.appendChild(el("div","sx-s",B?"Kötü gün hesabı için yeterli fiyat geçmişi yok.":"Fiyat geçmişi bekleniyor…"));
    /* 2. birlikte hareket */
    var C=ciftler(B,T), G=gruplar(C,T), c2=kart(box,"Birlikte hareket edenler","Aynı gruptakiler genelde birlikte yükselip düşer; ayrı ayrı risk sayma.");
    G.forEach(function(g){var w=g.reduce(function(s,t){return s+W[t]},0);
      satir(c2,g.join(" + "),"portföyün %"+n(w,0),w>TEMA_MAX?"dn":"warn",[["En güçlü bağ: "+C.filter(function(q){return g.indexOf(q.a)>=0&&g.indexOf(q.b)>=0&&q.m>=ESIK}).slice(0,3).map(function(q){return q.a+"–"+q.b+" "+n(q.uzun,2)+" (son 3 ay "+n(q.kisa,2)+")"}).join(" · ")]])});
    if(!G.length)c2.appendChild(el("div","sx-s",C.length?"Güçlü bağ yok; en yakını "+C[0].a+"–"+C[0].b+" ("+n(C[0].m,2)+").":"Karşılaştıracak veri yok."));
    /* 3. alım boyu */
    var rk=RISK, kp=kapali(b,M), c3=kart(box,"Alırsam en çok kaç adet?","Bir porsiyon, son fiyattan. Sınırlar: riski portföyün %"+RISK+"'i, tek hisse %"+HISSE_MAX+", tema %"+TEMA_MAX+", nakit alt sınırı. Al önerisi değildir; alım yeri haftalık plandadır.");
    if(kp){var k=el("div","sx-note",kp);c3.appendChild(k)}
    else{var LS=liste(P,Q,M,B,b,rk), yeni=LS.filter(function(o){return !o.elde}), eld=LS.filter(function(o){return o.elde}), det=null;
      if(yeni.length&&eld.length){det=el("details"); var su=el("summary","","Elindekilere ekleme ("+eld.length+")"); su.style.cssText="cursor:pointer;color:#5aa9ff;font-weight:600;font-size:14px;padding:12px 0"; det.appendChild(su)}
      yeni.concat(eld).forEach(function(o){ var c3_=c3; if(o.elde&&det)c3_=det;
      var ad=o.t+(o.elde?" · elinde":""); if(o.hata){satir(c3_,ad,"hesaplanamadı","",[[o.hata]]);return}
      var y=o.boy; satir(c3_,ad,y.adet>0?adetTxt(y.adet)+" adet":"alım yok",y.adet>0?(o.uyari.length?"warn":"up"):"dn",
        [[(y.adet>0?para(y.tutar)+" · stop "+n(o.stop,2)+" ("+o.stopAd+", %"+n(y.uzak,1)+" aşağıda) · stopta kayıp "+para(y.kayip):"Sınır dolu")+" · belirleyen: "+y.nedenAd],o.uyari.length?["Dikkat: "+o.uyari.join(" · "),"warn"]:null])});
      if(det)c3.appendChild(det)}
    /* 4. pozisyonlar */
    var c4=kart(box,"Pozisyonların stopa uzaklığı");
    b.rows.slice().sort(function(p,q){return (q.risk||0)-(p.risk||0)}).forEach(function(r){
      satir(c4,r.t+" · %"+n(r.w,1),r.stop===null?"stop yok":r.below?"stop altında":"stopa %"+n((r.px-r.stop)/r.px*100,1),r.below?"dn":"",
        [["Stop "+n(r.stop,2)+(r.stop===null?"":" ("+r.stopSrc+")")+" · stopta kayıp "+para(r.risk)+" = portföyün %"+n(b.eq?(r.risk||0)/b.eq*100:0,1)]])});
  }
  window.RiskView={render:render,boy:boy,ciftler:ciftler,gruplar:gruplar,kotuGun:kotuGun,liste:liste,kapali:kapali,zayif:zayif};
})();
