/* Günün kararı ("Bugün" ekranının hesabı): her kaynaktan gelen işaretleri hisse başına TEK karara indirir.
   Kaynak sırası: bekleyen stop sinyali (karar.js) → haftalık plan seviyeleri (teknik/data/salinim.json) → planı olmayan hissede portföy seviyeleri → bilanço.
   Kural süzgeçleri: "tamamen çık" varsa o hissede başka emir gösterilmez; açık satış sinyali varken alım yok; nakit bandı/rejim alımı kapatır;
   bandın üstünde ticaret satışı yapılmaz. Ağ ve ekran işi yoktur. ES5. */
(function(){
  "use strict";
  var YAKIN=3, PLAN_ESKI=10;   /* % ve gün */
  function num(x,d){return (+x).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function gunFark(a,b){return Math.round((Date.parse(b+"T12:00:00Z")-Date.parse(a+"T12:00:00Z"))/864e5)}
  function buyuk(s){return String(s||"").replace(/^./,function(c){return c.toLocaleUpperCase("tr-TR")})}

  function kisa(s){return String(s||"").split(" · ")[0]}   /* nakit bandı koşulu burada hesaplandığı için metni atılır */

  /* Dört hesaptaki eldekiler: {hisse: [hesap adları]} */
  function elde(K){var o={}; K.forEach(function(k){Object.keys((k.P&&k.P.portfolio)||{}).forEach(function(t){if(+k.P.portfolio[t].shares>0)(o[t]=o[t]||[]).push(k.ad||"")})}); return o}
  function seviye(P,t){
    var pos=(P.portfolio||{})[t]||{}, c=(P.position_levels||{})[t]||{}, a=P.alerts||{}, s=c.stop_loss, g=c.target;
    if(s==null&&a.stop_loss_pct!=null&&pos.cost_basis)s=pos.cost_basis*(1+a.stop_loss_pct/100);
    if(g==null&&a.target_pct!=null&&pos.cost_basis)g=pos.cost_basis*(1+a.target_pct/100);
    return {stop:s==null?null:+s,target:g==null?null:+g};
  }
  function bolge(P,t){var z=(P.buy_zones||{})[t]; return z==null?{}:typeof z==="number"?{below:z}:z}

  /* x: {k:"us"|"bist",ad,cur,P,Q,M,acik (KararView.topla().acik),kitaplar,SL,PLAN,bugun,kapali (RiskView.kapali sonucu),nakit (yüzde), nakitSonra (bekleyen stop satışları yapılırsa yüzde)} */
  function hesapla(x){
    var P=x.P, q=(x.Q&&x.Q.quotes)||{}, st=(x.M&&x.M.stocks)||{}, E=elde(x.kitaplar), H={}, r=(x.M&&x.M.regime)||{}, ust=(r.cash_target||[])[1], ustte=ust!=null&&x.nakit!=null&&Math.max(x.nakit,x.nakitSonra||0)>ust;
    var plan={}, gizli=0, fiyatsiz=[], planTarih=null, tut=Object.keys(E), izle=[];
    (x.PLAN||[]).forEach(function(p){(plan[p.hisse]=plan[p.hisse]||[]).push(p)});
    (P.watchlist||[]).concat(Object.keys(P.buy_zones||{})).forEach(function(t){if(!E[t]&&izle.indexOf(t)<0)izle.push(t)});
    function px(t){return q[t]&&+q[t].c>0?+q[t].c:null}
    function kart(t){return H[t]||(H[t]={t:t,k:x.k,cur:x.cur,ad:x.ad,px:px(t),hesap:(E[t]||[]).filter(Boolean),elde:!!E[t],yap:[],yakin:[]})}
    function ekle(t,yer,o){kart(t)[yer].push(o)}
    function uzak(p,f){return (p/f-1)*100}

    /* 1. bekleyen stop sinyalleri */
    (x.acik||[]).forEach(function(o){var s=o.s;
      ekle(s.hisse,"yap",{on:s.kalan===0?0:1,tur:"sinyal",tf:s.tf,tam:s.kalan===0,o:o,cls:"dn",ne:s.kalan===0?"Tamamen çık":s.kalan===null||s.kalan===undefined?"1 porsiyon sat":"En fazla "+s.kalan+" porsiyon kalsın",hesap:o.ad})});
    /* 2. haftalık plan */
    tut.forEach(function(t){
      var p=px(t); if(p===null){fiyatsiz.push(t);return}
      if(!plan[t]){                                            /* planı olmayan hisse: portföydeki seviyeler */
        var v=seviye(P,t);
        if(v.stop!==null&&p<=v.stop)ekle(t,"yap",{on:2,tur:"stop",cls:"dn",ne:"Stop kırıldı",f:v.stop,not:"Haftalık planda yok; portföydeki stopun"});
        else if(v.stop!==null&&uzak(p,v.stop)<=YAKIN)ekle(t,"yakin",{on:2,cls:"warn",ne:"Stopa yakın",f:v.stop,u:uzak(p,v.stop)});
        if(v.target!==null&&p>=v.target)ekle(t,"yap",{on:4,tur:"sat",cls:"up",ne:"Hedefe geldi",f:v.target});
        return}
      plan[t].forEach(function(e){
        if(!planTarih||e.hafta<planTarih)planTarih=e.hafta;
        var f=+e.fiyat; if(/ESKİ kırılım/.test(e.emir))return;
        if(e.tip==="stop"&&/^SAT /i.test(e.emir)){      /* planın verdiği merdiven satışı: sinyal kaydında varsa oradan gelir, yoksa asla gizlenmez */
          var mt=/haftalık/i.test(e.emir)?"1H":/\b4s\b/.test(e.emir)?"4s":"1s", tm=/TAMAMEN/.test(e.emir); if(mt==="1s")return;   /* 1 saatlik yalnız uyarı */
          if(!((x.SL&&x.SL.sinyaller)||[]).some(function(s){return s.hisse===t&&s.tf===mt}))ekle(t,"yap",{on:tm?0:1,tur:"sinyal",tam:tm,cls:"dn",ne:e.emir.replace(/^SAT\s*—\s*/i,"Sat: "),f:f>0?f:null,not:e.kosul});
          return}
        if(!(f>0))return;
        var d=uzak(p,f), cek=/çekirdek/.test(e.emir);
        if(e.tip==="stop"){
          if(cek&&(x.acik||[]).some(function(o){return o.s.hisse===t&&o.s.tf==="cekirdek"}))return;
          if(d<=0)ekle(t,"yap",{on:2,tur:"stop",cls:"dn",ne:cek?"Kapanış da altındaysa 1 porsiyon sat":e.emir,f:f,not:e.kosul});
          else if(d<=YAKIN)ekle(t,"yakin",{on:2,cls:"warn",ne:cek?"Çekirdek stop":"Stop",f:f,u:d,not:"Altına inerse: "+e.emir});
        }else if(e.tip==="sat"){
          if(ustte&&!/^Fazla/i.test(e.emir)){if(d>=-YAKIN)gizli++;return}
          if(d>=0)ekle(t,"yap",{on:3,tur:"sat",cls:"up",ne:e.emir,f:f,not:kisa(e.kosul)});
          else if(d>=-YAKIN)ekle(t,"yakin",{on:4,cls:"up",ne:e.emir,f:f,u:d,not:kisa(e.kosul)});
        }else if(e.tip==="al"){
          if(d<=.5&&d>-YAKIN)ekle(t,"yap",{on:5,tur:"al",cls:"acc",ne:e.emir,f:f,not:e.kosul});
          else if(d>.5&&d<=YAKIN)ekle(t,"yakin",{on:5,tur:"al",cls:"acc",ne:e.emir,f:f,u:d,not:e.kosul});
        }else if(e.tip==="sigorta"){
          if(d>=0&&!/Risk-off/i.test(e.kosul||""))ekle(t,"yap",{on:6,tur:"al",cls:"acc",ne:"Sattıysan yarısını geri al",f:f,not:e.kosul});
        }else if(e.tip==="uyari"&&/^Merdiven/.test(e.emir)){
          var tf=/1 saat/.test(e.emir)?"1s":/4 saat/.test(e.emir)?"4s":"1H"; if(tf==="1s"){if(d<=0)ekle(t,"yakin",{on:7,cls:"warn",ne:"1 saatlik uyarı çizgisinin altında",f:f,u:d,not:"Satış yok; karar 4 saatlik ve haftalık çizgide"}); return}
          if(((x.SL&&x.SL.sinyaller)||[]).some(function(s){return s.hisse===t&&s.tf===tf&&s.tarih>=e.hafta}))return;   /* bu kırılım zaten kayıtta */
          if(d<=YAKIN)ekle(t,"yakin",{on:d<=0?1:3,cls:d<=0?"dn":"warn",ne:({"1s":"1 saatlik","4s":"4 saatlik","1H":"Haftalık"})[tf]+" stop çizgisi",f:f,u:d,
            not:(d<=0?"Fiyat plandaki çizginin altında; çizgi hareketli, kesin sinyal gece yazılır. ":"")+(tf==="1H"?"Hafta kapanışı":"Kapanış")+" altında kalırsa: "+e.emir.split("→").pop().trim()});
        }
      });
    });
    /* 3. izlenenlerde alım bölgesi */
    izle.forEach(function(t){var p=px(t), z=bolge(P,t); if(p===null)return;
      if(z.below!=null&&p<=+z.below)ekle(t,"yap",{on:5,tur:"al",cls:"acc",ne:"Alım bölgesinde",f:+z.below});
      if(z.above!=null&&p>=+z.above)ekle(t,"yap",{on:5,tur:"al",cls:"acc",ne:"Kırılım seviyesinin üstünde",f:+z.above})});
    /* 4. bilanço */
    tut.concat(izle).forEach(function(t){var d=(st[t]||{}).earn_next; if(!d)return; var g=gunFark(x.bugun,d);
      if(g>=0&&g<=3)ekle(t,E[t]?"yap":"yakin",{on:E[t]?4:6,tur:"bilanco",cls:"warn",ne:g===0?"Bilanço bugün":"Bilanço "+g+" gün sonra",not:E[t]?"Bilançodan 2 işlem günü önce 1 ticaret porsiyonu nakde":"Alım bilanço sonrasına kalsın"})});

    /* 5. şirket olayı: kritik olan 7 gün "Şimdi"de, önemli olan 14 gün "Yaklaşan"da. Kendi başına al/sat emri değildir. */
    tut.forEach(function(t){((((x.O||{}).hisseler||{})[t]||{}).olaylar||[]).forEach(function(o){var g=gunFark(o.tarih,x.bugun), kr=o.onem==="kritik"; if(g<0||o.onem==="bilgi"||g>(kr?7:14))return;
      ekle(t,kr?"yap":"yakin",{on:kr?3:7,tur:"olay",cls:"warn",ne:o.metin,not:(g===0?"Bugün":g+" gün önce")+" · ayrıntı Analiz › Temel"})})});

    /* Süzgeç: hisse başına tek karar */
    var alimGizli=0;
    Object.keys(H).forEach(function(t){var h=H[t], tam=h.yap.some(function(a){return a.tam}), sat=h.yap.some(function(a){return a.tur==="sinyal"||a.tur==="stop"});
      if(tam){h.yap=h.yap.filter(function(a){return a.tam});h.yakin=[]}
      else{["yap","yakin"].forEach(function(y){h[y]=h[y].filter(function(a){if(a.tur!=="al")return true; if(sat)return false; if(x.kapali){alimGizli++;return false} return true})})}
      h.yap.sort(function(a,b){return a.on-b.on});h.yakin.sort(function(a,b){return a.on-b.on||Math.abs(a.u||0)-Math.abs(b.u||0)})});
    var L=Object.keys(H).map(function(t){return H[t]});
    function sira(y){return L.filter(function(h){return h[y].length}).sort(function(a,b){return a[y][0].on-b[y][0].on||Math.abs(a[y][0].u||0)-Math.abs(b[y][0].u||0)})}
    return {yap:sira("yap"),yakin:sira("yakin").filter(function(h){return !h.yap.length}),satisGizli:gizli,alimGizli:alimGizli,fiyatsiz:fiyatsiz,
      planTarih:planTarih,planEski:!!planTarih&&gunFark(planTarih,x.bugun)>PLAN_ESKI,plansiz:tut.filter(function(t){return !plan[t]})};
  }
  window.Gunluk={hesapla:hesapla,elde:elde};
})();
