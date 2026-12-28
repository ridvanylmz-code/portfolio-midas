/* "Bugün" ana ekranı: tek karar sayfası (gunluk.js) + hesap toplamları. ES5; DOM textContent ile kurulur,
   veriyle innerHTML kullanılmaz. Her dosya bağımsız yüklenir: gelmeyen dosya yalnız kendi bölümünü düşürür.
   Şifreli dosyalar yalnız window.Vault.open ile açılır (düz JSON olduğu gibi geçer). */
(function(){
  "use strict";
  /* Piyasa ayarları ve market.json adresleri tg.html / bist/tg.html içindeki APP_CFG ile AYNI kalmalı. */
  var RAW="https://raw.githubusercontent.com/ridvanylmz-code/portfolio-midas/";
  var MK=[
    {k:"us",name:"ABD",cur:"$",dir:"",tz:"America/New_York",from:570,to:960,market:RAW+"market-data/market.json"},
    {k:"bist",name:"BIST",cur:"₺",dir:"bist/",tz:"Europe/Istanbul",from:600,to:1090,market:RAW+"market-bist-data/market-bist.json"}
  ];
  var S={us:{},bist:{}};   /* S[k].P/Q/M: undefined = bekliyor, null = alınamadı */
  var DEFTER, PLAN, ISL;       /* aynı: undefined bekliyor, null alınamadı */
  var ACC=[["midas_tr","Midas-TR","TRY"],["info_tr","Info-TR","TRY"],["midas_usd","Midas-USD","USD"],["ibkr","IBKR","USD"]];
  var GRP={tl:{name:"TL TOPLAM",accs:["midas_tr","info_tr"],cur:"TRY"},usd:{name:"USD TOPLAM",accs:["midas_usd","ibkr"],cur:"USD"}};

  var $=function(id){return document.getElementById(id)};
  function el(tag,c,t){var e=document.createElement(tag);if(c)e.className=c;if(t!==undefined)e.textContent=t;return e}
  function num(n,d){return n.toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function sgn(n){return n>=0?"+":"−"}
  function pc(n,d){return "%"+sgn(n)+num(Math.abs(n),d===undefined?1:d)}
  function cls(n){return n>0?"up":n<0?"dn":""}
  function pad2(n){return (n<10?"0":"")+n}
  function fmtT(ms){var o={};  /* İstanbul saati: gg.aa ss:dd (app.js fmtT ile aynı) */
    new Intl.DateTimeFormat("tr-TR",{timeZone:"Europe/Istanbul",hourCycle:"h23",day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}).formatToParts(new Date(ms)).forEach(function(p){o[p.type]=p.value});
    return o.day+"."+o.month+" "+o.hour+":"+o.minute}
  function trDate(ds){var p=ds.split("-");return p[2]+"."+p[1]+"."+p[0]}

  /* tutar gizleme: app.js ile aynı tercih (pm_hide); tutarlar *****, yüzdeler ve fiyatlar açık kalır */
  var hide=false;
  try{hide=localStorage.getItem("pm_hide")==="1"}catch(e){}
  document.body.classList.toggle("hide",hide);
  function mk(s){return hide?"*****":s}
  $("eye").addEventListener("click",function(){
    hide=!hide; document.body.classList.toggle("hide",hide);
    try{localStorage.setItem("pm_hide",hide?"1":"0")}catch(e){}
    render();
  });

  function load(url,vault){
    return fetch(url+(url.indexOf("?")<0?"?":"&")+"t="+Date.now(),{cache:"no-store"}).then(function(r){
      if(!r.ok)throw new Error(url+" "+r.status);return r.json()}).then(function(j){
      return vault&&window.Vault?Vault.open(j):j}).catch(function(){return null});
  }

  /* ---------- piyasa saati ve veri yaşı (app.js marketOpenNow / renderStatus ile aynı mantık) ---------- */
  function marketOpen(m){
    try{
      var o={}; new Intl.DateTimeFormat("en-US",{timeZone:m.tz,weekday:"short",hour:"2-digit",minute:"2-digit",hourCycle:"h23"})
        .formatToParts(new Date()).forEach(function(p){o[p.type]=p.value});
      if(o.weekday==="Sat"||o.weekday==="Sun")return false;
      var mn=(+o.hour)*60+(+o.minute); return mn>=m.from&&mn<m.to;
    }catch(e){var q=S[m.k].Q;return !!(q&&q.market_open)}
  }
  function ageTxt(ms){var mn=Math.floor(ms/6e4);return mn<60?mn+" dk":Math.floor(mn/60)+" sa "+(mn%60)+" dk"}
  function today(m){return new Date().toLocaleDateString("en-CA",{timeZone:m.tz})}

  /* ---------- günün kararı (gunluk.js) ---------- */
  /* Anlık fiyatı olmayan hissede rejim dosyasındaki son fiyat kullanılır */
  function fiyatlar(s){var o={}, q=s.Q.quotes||{}, st=(s.M&&s.M.stocks)||{}; Object.keys(st).forEach(function(t){if(+st[t].close>0)o[t]={c:+st[t].close}}); Object.keys(q).forEach(function(t){if(q[t]&&+q[t].c>0)o[t]=q[t]}); return {quotes:o}}
  function hesap(m){
    var s=S[m.k]; if(!s.P||!s.Q||!window.Gunluk)return null; var Q=fiyatlar(s);
    var K=[{acc:"",ad:"",P:s.P,H:s.H}], acik=[], b=window.SectorView&&s.M&&s.M.regime?SectorView.book(s.P,s.Q,s.M):null;
    if(window.KararView&&s.H&&ISL!==undefined){K=KararView.kitaplar(ISL,m.k,s.H,s.P); if(s.SL)acik=KararView.topla(s.SL,K,Q).acik}
    /* Midas defteri formdan işlenir; islem.json gece gelir. Gündüz yapılan işlem kaçmasın diye portföy dosyası da eklenir. */
    K=K.concat([{acc:"",ad:"",P:s.P}]);
    var sonra=b&&b.eq?acik.reduce(function(t,o){return (!o.acc||o.acc.indexOf("midas")===0)&&o.px?t+Math.max(0,o.hedef-o.satilan)*o.px:t},b.cash)/b.eq*100:null;
    var r=Gunluk.hesapla({k:m.k,ad:m.name,cur:m.cur,P:s.P,Q:Q,M:s.M,SL:s.SL,O:s.O,PLAN:PLAN,acik:acik,kitaplar:K,bugun:today(m),nakit:b?b.cashPct:null,nakitSonra:sonra,kapali:b&&window.RiskView?RiskView.kapali(b,s.M):null});
    r.b=b; r.sonra=sonra; r.kapali=b&&window.RiskView?RiskView.kapali(b,s.M):null; r.m=m; r.sinyalYok=s.SL===null; return r;
  }

  /* ---------- bölümler ---------- */
  function section(title,id,badge){
    var h=el("div","sec",title); h.id=id;
    if(badge!==undefined)h.appendChild(el("span","badge",badge));
    $("app").appendChild(h);
  }
  function box(h){var b=el("div","box"); if(h)b.appendChild(el("h3","",h)); return b}
  function kv(b,k,v,c){var r=el("div","kv"); r.appendChild(el("span","",k)); r.appendChild(el("span",c||"",v)); b.appendChild(r); return r}

  /* Veri sorunu yalnız varsa görünür */
  function eksikler(R){
    var L=[];
    MK.forEach(function(m){var s=S[m.k], Q=s.Q;
      if(Q===null)L.push(m.name+" fiyatları alınamadı");
      else if(Q){var u=Q.updated?Date.parse(Q.updated):NaN, a=Date.now()-u, ac=marketOpen(m); if(isNaN(u)||(ac?a>45*6e4:a>96*36e5))L.push(m.name+" fiyatları eski"+(isNaN(u)?"":": "+ageTxt(a)))}
      if(s.P===null)L.push(m.name+" portföyü açılamadı"); if(s.M===null)L.push(m.name+" rejim verisi alınamadı"); if(s.SL===null)L.push(m.name+" stop sinyali kaydı alınamadı")});
    if(PLAN===null)L.push("Haftalık plan okunamadı");
    if(ISL===null)L.push("İşlem kaydı açılamadı; yalnız Midas portföyü gösteriliyor");
    R.forEach(function(r){if(r.planEski)L.push(r.m.name+" haftalık planı eski: "+trDate(r.planTarih))});
    if(L.length)$("app").appendChild(el("div","err","⚠ Eksik veri: "+L.join(" · ")+". Karar vermeden önce kontrol et."));
  }
  function piyasa(R){
    var b=el("div","box ozet");
    MK.forEach(function(m){
      var s=S[m.k], r=R.filter(function(x){return x.m===m})[0]; if(!r||!r.b)return;
      var g=s.M.regime, lo=g.cash_target[0], hi=g.cash_target[1], c=r.b.cashPct, y=c<lo?["az","dn"]:c>hi?["fazla","warn"]:["uygun","up"], w=el("div","pz");
      var u=el("div","pzu"); u.appendChild(el("span","tk",m.name)); u.appendChild(el("span","sub",marketOpen(m)?"açık":"kapalı"));
      u.appendChild(el("span","r "+(r.kapali?"dn":"up"),r.kapali?"Yeni alım kapalı":"Alım kurala uygun")); w.appendChild(u);
      var d=el("div","sub"); d.appendChild(el("span","",g.label+(g.borderline?" (sınırda)":"")+" · nakit %"+num(c,0)+" ")); d.appendChild(el("span",y[1],y[0])); d.appendChild(el("span",""," (hedef %"+(g.cash_hedef!=null?g.cash_hedef+", ":"")+lo+"–"+hi+")"+(r.sonra!==null&&r.sonra-c>=1?" · stop satışlarından sonra %"+num(r.sonra,0):""))); w.appendChild(d);
      b.appendChild(w)});
    if(b.children.length)$("app").appendChild(b);
  }
  function yonu(u){return u>0?"%"+num(u,1)+" aşağıda":u<0?"%"+num(-u,1)+" yukarıda":"tam seviyede"}
  function kart(h,yer){
    var a=h[yer][0], row=el("div","act"+(yer==="yap"&&a.cls==="dn"?" dn":"")), l=el("div","l"), t=el("div","tk",h.t); t.appendChild(el("small","",h.ad+(h.elde?"":" · izlemede")+(h.px===null?"":" · "+h.cur+num(h.px,2)))); l.appendChild(t);
    h[yer].forEach(function(x,i){
      var d=el("div",i?"ln":"ln ilk"); d.appendChild(el("span","ne "+x.cls,x.tur==="sinyal"&&x.o?KararView.emir(x.o,hide):x.ne));
      if(x.f)d.appendChild(el("span","sv",h.cur+num(x.f,2)+(x.u===undefined?"":" · "+yonu(x.u)))); l.appendChild(d);
      var n=x.o?(KararView.TF[x.tf]||[x.tf])[0]+(x.hesap?" · "+x.hesap:"")+" · "+(x.o.yeni?"yeni, ilk seansta":trDate(x.o.s.tarih).slice(0,5)+"'ten beri açık"+(x.o.etki===null?"":", bu arada fiyat "+pc(x.o.etki))):x.not;
      if(n&&(yer==="yap"||i===0))l.appendChild(el("div","sub",n))});
    row.appendChild(l); return row;
  }
  function renderGun(R){
    var Y=[], K=[]; R.forEach(function(r){Y=Y.concat(r.yap);K=K.concat(r.yakin)});
    function s(y){return function(a,b){return a[y][0].on-b[y][0].on||Math.abs(a[y][0].u||0)-Math.abs(b[y][0].u||0)}} Y.sort(s("yap"));K.sort(s("yakin"));
    var bekle=MK.some(function(m){var x=S[m.k];return x.P===undefined||x.Q===undefined||x.SL===undefined||x.H===undefined||x.M===undefined})||ISL===undefined||PLAN===undefined;
    var sat=Y.filter(function(h){return h.yap[0].cls==="dn"}).length, bas=el("div","bas "+(sat?"dn":Y.length?"warn":"up"),bekle?"Hesaplanıyor…":sat?sat+" hissede satış kararı var":Y.length?Y.length+" hissede bakılacak iş var":"Bugün yapılacak bir şey yok");
    if(bekle)bas.className="bas"; $("app").appendChild(bas); if(bekle)return;
    eksikler(R); piyasa(R);
    if(Y.length){section("Şimdi","s-yap",String(Y.length)); Y.forEach(function(h){$("app").appendChild(kart(h,"yap"))})}
    if(K.length){section("Yaklaşan","s-yakin",String(K.length)); var kap=el("div"); K.slice(0,5).forEach(function(h){$("app").appendChild(kart(h,"yakin"))});
      if(K.length>5){var d=el("details","kat"); d.appendChild(el("summary","","Diğer "+(K.length-5)+" hisse")); K.slice(5).forEach(function(h){d.appendChild(kart(h,"yakin"))}); $("app").appendChild(d)}}
    var not=[]; R.forEach(function(r){
      if(r.satisGizli)not.push(r.m.name+": nakit bandın üstünde kalacağı için "+r.satisGizli+" kâr satışı gösterilmedi");
      if(r.alimGizli)not.push(r.m.name+": "+r.alimGizli+" alım işareti gösterilmedi ("+r.kapali.replace(/\.$/,"")+")");
      if(r.fiyatsiz.length)not.push(r.m.name+" fiyatı izlenmeyen: "+r.fiyatsiz.join(", "));
      if(r.plansiz.length)not.push(r.m.name+" haftalık planı olmayan: "+r.plansiz.join(", "))});
    var p=el("div","lnk"); [["Haftalık plan","teknik/index.html"],["ABD alım boyu","tg.html#portfoy/risk"],["BIST alım boyu","bist/tg.html#portfoy/risk"]].forEach(function(x){var a=el("a","",x[0]+" →");a.href=x[1];p.appendChild(a)}); $("app").appendChild(p);
    if(not.length){var e=el("details","kat"); e.appendChild(el("summary","","Neden gösterilmedi / neye bakılmadı")); not.forEach(function(x){e.appendChild(el("div","sub",x))}); $("app").appendChild(e)}
  }

  /* Defter: son gün değerleri. Grup toplamı için taşıma kuralı docs/defter/index.html build() ile BİREBİR AYNI kalmalı
     (o gün kaydı olmayan hesap son bilinen değeriyle toplanır; değişim/yüzde yalnız gerçek kayıtlardan). Sayfa kendi
     global D'sine bağlı olduğu için burada yalnız gereken kısım kopyalandı (grafik/endeks/kur hesapları yok). */
  function ledger(D){
    var prev={}, last={}, rows=[];
    (D.days||[]).forEach(function(x){
      var r={d:x.d,a:{}};
      Object.keys(x.a||{}).forEach(function(k){
        var st=(D.accounts[k]||{}).start; if(st&&x.d<st)return;
        var e=x.a[k], p=prev[k];
        var pct=(p&&p.v&&e.c!=null)?e.c/p.v:null;
        var A0=D.accounts[k]||{}, R0=A0.cur==="TRY"?(e.r!=null?e.r:(e.s==="x"?0:(A0.reserve||0))):0;
        r.a[k]={v:e.v,c:e.c,pct:pct,pv:p?p.v:null,tot:(A0.cur==="TRY"&&e.s==="x"&&e.h)?e.h:e.v+R0};
        prev[k]=e;
      });
      Object.keys(GRP).forEach(function(g){
        var accs=GRP[g].accs, es=accs.map(function(a){return r.a[a]}).filter(Boolean); if(!es.length)return;
        var ok=es.filter(function(e){return e.pct!=null}), nu=0, de=0;
        ok.forEach(function(e){nu+=e.c;de+=e.pv});
        var v=0, tot=0, carry=[];
        accs.forEach(function(a){var e=r.a[a];if(e){v+=e.v;tot+=e.tot}else if(last[a]){v+=last[a].e.v;tot+=last[a].e.tot;carry.push(a)}});
        r[g]={v:v,tot:tot,c:ok.length?nu:null,pct:de?nu/de:null,carry:carry};
      });
      Object.keys(r.a).forEach(function(k){last[k]={d:x.d,e:r.a[k]}});
      rows.push(r);
    });
    return rows;
  }
  function accName(k){for(var i=0;i<ACC.length;i++)if(ACC[i][0]===k)return ACC[i][1];return k}
  function money(v,cur){return (cur==="USD"?"$":"₺")+num(v,0)}
  function chg(c,pct,cur){
    if(c==null)return ["–",""];
    return [(c>0?"▲ ":c<0?"▼ ":"■ ")+sgn(c)+mk(money(Math.abs(c),cur))+(pct==null?"":" · "+pc(pct*100,2)),cls(c)];
  }
  function renderLedger(){
    if(!DEFTER||!DEFTER.days||!DEFTER.days.length)return;
    var rows=ledger(DEFTER), lastRow=rows[rows.length-1];
    section("Hesaplar","s-hesap",trDate(lastRow.d));
    var cols=el("div","cols");
    Object.keys(GRP).forEach(function(g){
      var r=null; for(var i=rows.length-1;i>=0;i--)if(rows[i][g]){r=rows[i];break}
      if(!r)return;
      var G=GRP[g], e=r[g], bx=box(G.name+" · "+trDate(r.d)), c=chg(e.c,e.pct,G.cur);
      kv(bx,"Toplam",mk(money(e.v,G.cur)));
      kv(bx,"Günlük değişim",c[0],c[1]);
      G.accs.forEach(function(a){
        var x=null,xd=null; for(var j=rows.length-1;j>=0;j--)if(rows[j].a[a]){x=rows[j].a[a];xd=rows[j].d;break}
        if(!x)return;
        var cc=chg(x.c,x.pct,G.cur);
        kv(bx,accName(a)+(xd!==lastRow.d?" ⚠ "+trDate(xd).slice(0,5):""),mk(money(x.v,G.cur))+" · "+cc[0],cc[1]);
      });
      if(e.carry.length)bx.appendChild(el("div","sub warn","⚠ "+e.carry.map(accName).join(", ")+": bu gün girilmedi, son değer toplama taşındı"));
      cols.appendChild(bx);
    });
    $("app").appendChild(cols);
    var a=el("a","sub","Ayrıntı: Defter →"); a.href="defter/index.html"; a.style.display="inline-block"; a.style.margin="6px 4px 0"; $("app").appendChild(a);
  }

  var rainDone=window.Rain?Rain.intro({minMs:1200,z:-1}):null;
  function render(){
    var app=$("app"); app.textContent="";
    var d=new Date(); $("today").textContent=d.toLocaleDateString("tr-TR",{timeZone:"Europe/Istanbul",weekday:"long",day:"numeric",month:"long"});
    renderGun(MK.map(hesap).filter(Boolean)); renderLedger();
    var pend=DEFTER===undefined||PLAN===undefined||MK.some(function(m){var s=S[m.k];return s.P===undefined||s.Q===undefined||s.M===undefined});
    var msg=$("msg"); msg.textContent=pend?"Yükleniyor…":(app.children.length?"":"Hiçbir veri alınamadı.");
    msg.style.display=msg.textContent?"":"none";
    if(rainDone){rainDone();rainDone=null}
  }

  MK.forEach(function(m){
    var s=S[m.k];
    load(m.dir+"data/portfolio.json",true).then(function(j){s.P=j;render()});
    load(m.dir+"data/history.json",true).then(function(j){s.H=j;render()});
    load(m.dir+"data/olaylar.json").then(function(j){s.O=j;render()});
    load(m.dir+"data/sinyal_log.json").then(function(j){s.SL=j;render()});
    load(m.dir+"data/quotes.json").then(function(j){s.Q=j;render()});
    load(m.market).then(function(j){s.M=j;render()});
  });
  load("defter/data/defter.json",true).then(function(j){DEFTER=j;render()});
  load("defter/data/islem.json",true).then(function(j){ISL=j;render()});
  load("teknik/data/salinim.json").then(function(j){PLAN=j;render()});
  render();
  setInterval(render,60000);
})();
