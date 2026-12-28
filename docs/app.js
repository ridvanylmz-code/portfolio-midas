/* Telegram mini uygulaması: ABD (tg.html) ve BIST (bist/tg.html) için TEK kod. Sayfaya özgü her şey window.APP_CFG'de
   (sayfa kendi satır içi betiğinde tanımlar). ES5; DOM textContent ile kurulur, veriyle innerHTML kullanılmaz. */
(function(){
  var CFG=window.APP_CFG, TX=CFG.txt;
  try{
    var tg=window.Telegram&&window.Telegram.WebApp;
    if(tg){tg.ready();tg.expand();try{if(tg.disableVerticalSwipes)tg.disableVerticalSwipes()}catch(e){}
      try{tg.setHeaderColor("#0a0d14");tg.setBackgroundColor("#0a0d14");}catch(e){}}
  }catch(e){}

  var mode="all", sub="momentum", cur=null, P=null, Q=null, A=null, INTRA=null, BARS=null, H=null, M=null, NOTES=null, TRENDD=null;
  var FV=null;  /* finviz.json */
  var ISL=null;  /* defter/data/islem.json: 4 hesabın işlemleri (karar takibi) */
  var SLOG=null; /* sinyal_log.json (karar takibi) */
  var BEK=null; /* beklenti.json (bilanço sürprizi, tahmin değişimi) */
  var KYS=null, SIRA=null; /* kiyas.json (sektörüne göre) · sektor_sira.json (haftalık sıra) */
  var OLY=null; /* olaylar.json (şirket olayları) */
  var KRN=null; /* karne.json (şirket karnesi, yalnız CFG.karne) */
  var PEND={a:true,i:true,m:true,b:true};  /* arka planda yüklenen dosyalar: true = henüz gelmedi */
  if(CFG.urls.trend)PEND.t=true;  /* ayrı trend dosyası yalnız ABD'de */
  function techPending(){return PEND.m||PEND.b||PEND.i||PEND.t}
  function isHeld(t){return !!(P&&P.portfolio&&P.portfolio[t])}
  function isWatched(t){return !!(P&&P.watchlist&&P.watchlist.indexOf(t)>=0)}
  function hasInfo(t){return !!((A&&A.tickers&&A.tickers[t])||isHeld(t)||isWatched(t))}
  function addKV(box,k,v,c){var row=el("div","kv");row.appendChild(el("span","",k));row.appendChild(el("span",c||"",v));box.appendChild(row);return row}
  /* Ön/kapanış sonrası fiyatı: quotes.json'daki ext alanı güncelse (3 saat) fiyat/değişim onunla gösterilir; kapanış korunur. */
  function eff(q){
    var e=q&&q.ext; if(!e||!(+e.p>0))return q;
    if(!(Date.now()-new Date(e.t).getTime()<3*3600e3))return q;
    var base=e.sess==="pre"?+q.c:(+q.pc||+q.c); if(!(base>0))return q;
    var o={}; for(var k in q)o[k]=q[k];
    o.c=+e.p; o.d=o.c-base; o.dp=(o.c/base-1)*100; o.pc=base; o.extp=e.sess; o.close=+q.c; return o;
  }
  function extTag(x){return x&&x.extp?(x.extp==="pre"?" 🌅":" 🌙"):""}
  var SESS_ICO={pre:"🌅",regular:"☀️",post:"🌙",kapali:"⏸"};
  function arrow(d){return d==="up"?["▲","up"]:d==="down"?["▼","dn"]:["■","warn"]}
  function renderIntraday(box,t){
    var hd=el("div","sub","Gün içi sinyaller"); hd.style.margin="4px 0 2px"; box.appendChild(hd);
    if(PEND.i){box.appendChild(el("div","sub","Yükleniyor…"));return}
    var e=INTRA&&INTRA.tickers&&INTRA.tickers[t];
    if(!e){box.appendChild(el("div","sub",TX.intraEmpty));return}
    var h=e.h4, m=e.m15, w=e.elliott, a;
    var pl=!!CFG.plain, st=pl?e.st15:null;  /* sade dil: BIST trend dosyası (4S/15dk Trend + 15dk Tamam yada Devam) */
    var dirTxt=function(d){return d==="up"?"yükseliş":d==="down"?"düşüş":"yatay"};
    var ago=function(v){return pl?(v!==null&&v!==undefined):v!==null};
    if(h){a=arrow(h.dir);
      if(pl){addKV(box,"4S Trend",a[0]+" "+dirTxt(h.dir),a[1]);
        addKV(box,"   değerler",num(h.ema8,2)+" / "+num(h.ema20,2)+(ago(h.cross_bars_ago)?" · kesişim "+h.cross_bars_ago+" mum önce":""),a[1])}
      else{addKV(box,"4s trend (EMA 8 / 20)",a[0]+" "+num(h.ema8,2)+" / "+num(h.ema20,2),a[1]);
        addKV(box,"   fark",(h.diff>=0?"+":"−")+num(Math.abs(h.diff),2)+(ago(h.cross_bars_ago)?" · kesişim "+h.cross_bars_ago+" mum önce":""),a[1])}
    }
    if(m){a=arrow(m.dir);
      if(pl){addKV(box,"15dk Trend",a[0]+" "+dirTxt(m.dir),a[1]);
        addKV(box,"   değerler",num(m.ema34,2)+" / "+num(m.ema89,2)+(ago(m.cross_bars_ago)?" · kesişim "+m.cross_bars_ago+" mum önce":""),a[1])}
      else{addKV(box,"15dk kısa vade (EMA 34 / 89)",a[0]+" "+dirTxt(m.dir),a[1]);
        addKV(box,"   değerler",num(m.ema34,2)+" / "+num(m.ema89,2)+(ago(m.cross_bars_ago)?" · kesişim "+m.cross_bars_ago+" mum önce":""),a[1])}
    }
    if(st){a=st.dir==="up"?["▲ Devam","up"]:["▼ Tamam","dn"];
      addKV(box,"15dk Tamam yada Devam",a[0],a[1]);
      addKV(box,"   çizgi",num(st.line,2)+" · fiyata %"+num(+st.dist_pct,1)+" uzak"+(st.bars_since_flip!==null&&st.bars_since_flip!==undefined?" · "+st.bars_since_flip+" mumdur bu yönde":""),a[1]);
    }
    if(w){a=w.bias==="up"?["▲","up"]:w.bias==="down"?["▼","dn"]:["■","warn"];
      addKV(box,pl?"Elliott (4S, muhtemel)":"Elliott (4s, muhtemel)",a[0]+" "+w.label,a[1]);
    }
    var when=INTRA.updated?new Date(INTRA.updated).toLocaleString("tr-TR",{timeZone:"Europe/Istanbul",hour12:false,day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}):"–";
    var n=el("div","sub",(SESS_ICO[INTRA.session]||"")+" Veri: "+when+" (İstanbul)"+(e.stale?" · bu hisse eski":"")+" · "+(pl?"Yahoo Finance 15dk (gecikmeli), yalnızca normal seans mumları":"Twelve Data 15dk, "+(INTRA.prepost?"ön/sonrası dahil":"yalnızca normal seans mumları"))+"."); n.style.margin="6px 0 12px"; box.appendChild(n);
  }
  var $=function(id){return document.getElementById(id)};
  var usd=function(n){return CFG.cur+n.toLocaleString("tr-TR",{minimumFractionDigits:2,maximumFractionDigits:2})};
  var num=function(n,d){return n.toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})};
  var sgn=function(n){return n>=0?"+":"−"};
  var cls=function(n){return n>=0?"up":"dn"};
  function el(tag,c,t){var e=document.createElement(tag);if(c)e.className=c;if(t!==undefined)e.textContent=t;return e}
  var TRMON=["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"];
  function fmtT(ms){var o={};  /* İstanbul saati: gg.aa ss:dd */
    new Intl.DateTimeFormat("tr-TR",{timeZone:"Europe/Istanbul",hourCycle:"h23",day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}).formatToParts(new Date(ms)).forEach(function(p){o[p.type]=p.value});
    return o.day+"."+o.month+" "+o.hour+":"+o.minute}
  function dayTxt(iso){var y=+iso.slice(0,4);return (+iso.slice(8,10))+" "+TRMON[+iso.slice(5,7)-1]+(y!==new Date().getFullYear()?" "+y:"")}
  function pad2(n){return (n<10?"0":"")+n}
  /* Yazılı teknik bloğun tarihi: technical_date (ISO) varsa o; yoksa ilk satırın başındaki "9 Eki" gibi tarih (gelecekte olmayan en yakın gün). */
  function techDate(d){
    var iso=null, s=d&&d.technical_date, today=new Date().toLocaleDateString("en-CA");
    if(typeof s==="string"&&/^\d{4}-\d{2}-\d{2}/.test(s))iso=s.slice(0,10);
    else{
      var m=String(((d&&d.technical)||[])[0]||"").match(/^\s*(\d{1,2}) (Oca|Şub|Mar|Nis|May|Haz|Tem|Ağu|Eyl|Eki|Kas|Ara)(?![a-zçğıöşü])/);
      if(m){var y=+today.slice(0,4), mo=TRMON.indexOf(m[2])+1;
        iso=y+"-"+pad2(mo)+"-"+pad2(+m[1]); if(iso>today)iso=(y-1)+"-"+pad2(mo)+"-"+pad2(+m[1])}
    }
    if(!iso)return null;
    return {iso:iso,txt:dayTxt(iso),days:Math.floor((Date.parse(today+"T12:00:00Z")-Date.parse(iso+"T12:00:00Z"))/864e5)};
  }
  function load(name,optional,tamYol){
    return fetch((tamYol?"":"data/")+name+"?t="+Date.now(),{cache:"no-store"}).then(function(r){
      if(!r.ok)throw new Error(name+" "+r.status);return r.json()}).catch(function(e){
      if(optional)return null;throw e}).then(function(j){return window.Vault?Vault.open(j):j});
  }
  function momCls(s){s=(s||"").toLowerCase();
    if(s.indexOf("güçlü")===0)return "up"; if(s.indexOf("zayıf")===0)return "dn"; return "warn"}
  function riskCls(s){s=(s||"").toLowerCase();
    if(s.indexOf("yüksek")===0)return "dn"; if(s.indexOf("düşük")===0)return "up"; return "warn"}

  /* ---------- sekmeler (tanım: menu.js) ---------- */
  var ALT={}, acikTab="portfoy"; Menu.TABS.forEach(function(t){ALT[t.k]=t.alt[0][0]});
  function altCiz(){
    [].forEach.call(document.querySelectorAll(".alt"),function(n){
      var t=Menu.bul(n.getAttribute("data-nav")); if(!n.firstChild){
        var so=el("div","soru",t.soru), h=n.parentNode.querySelector(".h1"); if(h)h.parentNode.insertBefore(so,h.nextSibling); else{so.style.marginTop="14px";n.parentNode.insertBefore(so,n)}
        t.alt.forEach(function(a){var b=el("button","",a[1]); b.type="button"; b.setAttribute("data-a",a[0]); b.addEventListener("click",function(){showTab(t.k,a[0])}); n.appendChild(b)})}
      [].forEach.call(n.children,function(b){var on=b.getAttribute("data-a")===ALT[t.k]; b.classList.toggle("on",on); b.setAttribute("aria-pressed",on?"true":"false")})});
    [].forEach.call(document.querySelectorAll(".pane"),function(p){var x=p.getAttribute("data-p").split("/"); p.classList.toggle("on",ALT[x[0]]===x[1])});
  }
  function showTab(t,a){
    var ayni=t===acikTab, d=Menu.bul(t)||Menu.TABS[0]; t=d.k; acikTab=t;
    if(a)ALT[t]=a;
    if(t==="portfoy"&&ALT.portfoy==="hesap")loadPoz();
    if(t==="analiz"&&a){sub=a;if(P)renderAnaliz()}
    if(t==="piyasa"&&a)renderSector();
    altCiz();
    [].forEach.call(document.querySelectorAll(".tab"),function(s){s.classList.toggle("on",s.id==="t-"+t)});
    [].forEach.call($("nav").children,function(b){b.classList.toggle("on",b.getAttribute("data-t")===t)});
    try{history.replaceState(null,"","#"+t+"/"+ALT[t])}catch(e){}
    /* Aynı sayfada düğme değişince başa değil, düğme şeridine dön */
    var n=document.querySelector('.alt[data-nav="'+t+'"]'), ust=0;
    if(ayni&&a&&n){n.style.position="static"; ust=n.getBoundingClientRect().top+window.pageYOffset-(parseFloat(getComputedStyle(document.body).paddingTop)||0); n.style.position=""; ust=Math.min(window.pageYOffset,Math.max(0,ust))}
    window.scrollTo(0,ust);
  }
  /* Düğme şeridi üste yapışınca zemin alır */
  window.addEventListener("scroll",function(){var n=document.querySelector('.alt[data-nav="'+acikTab+'"]'); if(n)n.classList.toggle("yap",window.pageYOffset>0&&n.getBoundingClientRect().top<=(parseFloat(getComputedStyle(n).top)||0)+1)},{passive:true});
  function git(h){var x=Menu.coz(h); if(!x)return false; showTab(x[0],x[1]||undefined); return true}
  window.__menuGit=git;
  window.addEventListener("hashchange",function(){git(location.hash)});
  $("nav").addEventListener("click",function(e){
    var b=e.target.closest("button"); if(b)showTab(b.getAttribute("data-t"));
  });
  /* Portföy simgesinde bekleyen satış sayısı (hisse başına bir) */
  function rozet(n){var b=$("nav").querySelector('[data-t="portfoy"]'), s=b.querySelector(".say"); if(s)s.remove(); if(n){s=el("span","say",String(n)); b.appendChild(s)} b.setAttribute("aria-label","Portföy"+(n?", "+n+" hissede bekleyen satış":""))}

  /* ---------- portföy ---------- */
  /* tutar gizleme: tutarlar, adet ve maliyet *****; yüzdeler ve fiyatlar açık kalır */
  var hide=false;
  try{hide=localStorage.getItem("pm_hide")==="1"}catch(e){}
  document.body.classList.toggle("hide",hide);
  function mk(s){return hide?"*****":s}
  // Yazılı notlardaki ortalama maliyet rakamlarını gizler ("maliyetin (78,82) altında" -> "maliyetin ***** altında")
  /* Analiz metinlerinde {cost:T} {stop:T} {target:T} {shares:T}: değerler şifreli portföyden doldurulur (public dosyada sayı yok). */
  function tok(s){return String(s).replace(/\{(cost|stop|target|shares):([A-Z0-9.\-]+)\}/g,function(_,k,t){
    var pos=P&&P.portfolio&&P.portfolio[t], lv=(P&&P.position_levels||{})[t]||{}, v=null;
    if(k==="cost"&&pos)v=pos.cost_basis; else if(k==="shares"&&pos)v=pos.shares;
    else if(k==="stop")v=lv.stop_loss; else if(k==="target")v=lv.target;
    if(v===null||v===undefined)return "–";
    return k==="shares"?num(+v,0):usd(+v)})}
  function mc(s){s=tok(s);return hide?String(s).replace(/(maliyet[a-zçğıöşü]*\s*)\(?\$?\d+(?:[.,]\d+)*\)?/gi,"$1*****"):s}
  $("eye").addEventListener("click",function(){
    hide=!hide; document.body.classList.toggle("hide",hide);
    try{localStorage.setItem("pm_hide",hide?"1":"0")}catch(e){}
    if(P){renderPortfolio();renderAnaliz();renderSector();renderKarar();renderIslem();if(!CFG.perfFromRows)renderPerf();if(POZ)renderPoz()}
  });

  function trendChip(t){
    if(CFG.stateChips){  /* BIST: trend dosyasındaki 4S/15dk durumu (Bullish/Bearish/Karışık) */
      var e=INTRA&&INTRA.tickers&&INTRA.tickers[t]; if(!e||!e.state||e.state==="n/a")return null;
      var L={bullish:["Bullish","up"],bearish:["Bearish","dn"],mixed:["Karışık","warn"]}[e.state]; if(!L)return null;
      return el("span","chipx "+L[1],L[0]);
    }
    var s=M&&M.stocks&&M.stocks[t]; if(!s||!s.trend)return null;
    var p=s.trend.points, c=p>=5?"up":p<=2?"dn":"warn";
    return el("span","chipx "+c,s.trend.label+" "+p+"/7");
  }
  function levelBar(t,price){
    var lv=(P.position_levels||{})[t]||{}, st=lv.stop_loss, tg=lv.target;
    if(st==null||tg==null||!(tg>st))return null;
    var w=el("div","lvl"), tr=el("div","tr"), mkr=el("i","mk");
    var f=Math.max(0,Math.min(1,(price-st)/(tg-st))); mkr.style.left="calc("+(f*100)+"% - 1px)";
    tr.appendChild(mkr); w.appendChild(tr);
    var lb=el("div","lb"); lb.appendChild(el("span",price<=st?"dn":"","Stop "+usd(+st)+(price<=st?" ⚠ kırıldı":" · %"+num((price-st)/price*100,1)+" uzak")));
    lb.appendChild(el("span","","Hedef "+usd(+tg)+" · %"+num((tg-price)/price*100,1))); w.appendChild(lb);
    return w;
  }
  /* Piyasa açık mı: tarayıcı saatinden, seans APP_CFG.mkt'de (ABD 09:30–16:00 New York, BIST 10:00–18:10 İstanbul; tatil takvimi yok).
     Veri yaşı Q.updated'dan. */
  var MKT=CFG.mkt;
  function marketOpenNow(){
    try{
      var o={}; new Intl.DateTimeFormat("en-US",{timeZone:MKT.tz,weekday:"short",hour:"2-digit",minute:"2-digit",hourCycle:"h23"})
        .formatToParts(new Date()).forEach(function(p){o[p.type]=p.value});
      if(o.weekday==="Sat"||o.weekday==="Sun")return false;
      var m=(+o.hour)*60+(+o.minute); return m>=MKT.from&&m<MKT.to;
    }catch(e){return !!(Q&&Q.market_open)}
  }
  function ageTxt(ms){var m=Math.floor(ms/6e4);return "⚠ Veri "+Math.floor(m/60)+" sa "+(m%60)+" dk eski"}
  function renderStatus(){
    if(!P)return;
    var q=(Q&&Q.quotes)||{}, open=marketOpenNow(), upd=Q&&Q.updated?new Date(Q.updated):null;
    var age=upd&&!isNaN(upd.getTime())?Date.now()-upd.getTime():null, stale=age!==null&&(open?age>45*6e4:age>24*36e5);
    var ex=Object.keys(P.portfolio||{}).map(function(t){return q[t]}).filter(function(x){return x&&x.extp})[0];
    var foot=$("foot"); foot.textContent=(open?"Piyasa Açık":"Piyasa Kapalı")+(ex?" · "+(ex.extp==="pre"?"🌅 ön piyasa fiyatı":"🌙 kapanış sonrası fiyat"):"")+
      (upd?" · Son güncelleme "+fmtT(upd.getTime()):"");
    if(stale)foot.appendChild(el("span","stale"," · "+ageTxt(age)));
    foot.appendChild(document.createTextNode(" · Gecikmeli veri"));
    var bar=$("stale"); bar.textContent=""; if(stale&&open)bar.appendChild(el("div","stalebar",ageTxt(age)));
  }
  function renderPortfolio(){
    var pf=P.portfolio||{}, q=(Q&&Q.quotes)||{};
    var rows=[], posVal=0, cost=0, dayPnl=0;
    Object.keys(pf).forEach(function(t){
      var s=+pf[t].shares||0, cb=+pf[t].cost_basis||0;
      if(!s)return;
      var x=q[t]||{}, c=+x.c||0;
      var v=s*c, cs=s*cb, pnl=v-cs, d=s*(+x.d||0);
      posVal+=v; cost+=cs; dayPnl+=d;
      rows.push({t:t,s:s,cb:cb,c:c,v:v,pnl:pnl,pct:cs?pnl/cs*100:0,dp:+x.dp||0,d:d,x:x});
    });
    rows.sort(function(a,b){return b.v-a.v});
    var cash=+P.cash||0, total=posVal+cash;

    $("total").textContent=mk(usd(total));
    var pill=$("pnl"), val, pct;
    if(mode==="day"){val=dayPnl;pct=(posVal-dayPnl)?dayPnl/(posVal-dayPnl)*100:0}
    else{val=posVal-cost;pct=cost?(posVal-cost)/cost*100:0}
    pill.className="pill "+cls(val);
    pill.textContent=(val>=0?"▲ ":"▼ ")+sgn(val)+mk(usd(Math.abs(val)))+"  (%"+sgn(pct)+num(Math.abs(pct),2)+")";

    $("cnt").textContent=rows.length;
    var list=$("list"); list.textContent="";
    rows.forEach(function(r){
      var card=el("div","card"), l=el("div","l"), rr=el("div","r");
      var tk=el("div","tk",r.t); tk.appendChild(el("small","",mk(num(r.s,r.s%1?2:0)+" adet")));
      l.appendChild(tk);
      var tl=el("div","sub"), ch=trendChip(r.t); if(ch)tl.appendChild(ch);
      tl.appendChild(document.createTextNode("ağırlık %"+num(total?r.v/total*100:0,1))); l.appendChild(tl);
      l.appendChild(el("div","sub","Maliyet "+mk(usd(r.cb))));
      l.appendChild(el("div","sub "+cls(r.dp),usd(r.c)+"  ("+sgn(r.dp)+num(Math.abs(r.dp),2)+"%)"+extTag(r.x)));
      if(r.x&&r.x.extp)l.appendChild(el("div","sub","Kapanış "+usd(r.x.close)));
      var dv=mode==="day"?r.d:r.pnl, dpct=mode==="day"?r.dp:r.pct;
      rr.appendChild(el("div","val",mk(usd(r.v))));
      rr.appendChild(el("div","sub "+cls(dv),sgn(dv)+mk(usd(Math.abs(dv)))));
      rr.appendChild(el("div","sub "+cls(dv),"%"+sgn(dpct)+num(Math.abs(dpct),2)));
      card.appendChild(l); card.appendChild(rr);
      var lvb=levelBar(r.t,r.c); if(lvb)card.appendChild(lvb);
      var lv0=(P.position_levels||{})[r.t]||{}; if(lv0.stop_loss!=null&&r.c<=lv0.stop_loss)card.classList.add("broken");
      if(hasInfo(r.t)){card.style.cursor="pointer";
        card.addEventListener("click",function(){openAnaliz(r.t)})}
      list.appendChild(card);
    });
    if(!rows.length&&TX.emptyPortfolio)list.appendChild(el("div","empty",TX.emptyPortfolio));
    $("cash").textContent=mk(usd(cash))+(total?"  ·  %"+num(cash/total*100,1):"");
    renderStatus();
    if(CFG.perfFromRows)renderPerf(rows,total,cost);
    if(window.Vault&&Vault.unlocked()&&!$("lockBtn")){var lb=el("a","","🔒 Kilitle");lb.id="lockBtn";lb.href="#";
      lb.style.cssText="display:block;margin-top:6px;color:inherit;opacity:.7;text-decoration:underline";
      lb.onclick=function(e){e.preventDefault();Vault.forget()};$("foot").parentNode.insertBefore(lb,$("foot").nextSibling)}
  }
  $("seg").addEventListener("click",function(e){
    var m=e.target.getAttribute&&e.target.getAttribute("data-m"); if(!m||!P)return;
    mode=m; [].forEach.call($("seg").children,function(b){b.classList.toggle("on",b.getAttribute("data-m")===m)});
    renderPortfolio();
  });

  /* ---------- pozisyonlar: hesap bazında adet / maliyet / değer (şifreli dosyalar tarayıcıda açılır) ---------- */
  var POZ=null, pozLoading=null;
  var RAW="https://raw.githubusercontent.com/ridvanylmz-code/portfolio-midas/main/";
  function pozRows(pos,quotes,costKey){
    var out=[];
    Object.keys(pos||{}).forEach(function(t){
      var p=pos[t]||{}, s=+p.shares||0; if(!s)return;
      var cb=p[costKey]==null?null:+p[costKey], x=quotes[t]||{}, px=+x.c||+p.last||0;
      out.push({t:t,s:s,cb:cb,v:px?s*px:null});
    });
    return out.sort(function(a,b){return (b.v||0)-(a.v||0)});
  }
  /* IBKR: Flex 'Open Positions' (defter.json → ibkr_pos_detail; eski kayıtta yalnız adet: ibkr_positions) */
  function ibkrRows(d,quotes){
    if(!d)return null; var det=d.ibkr_pos_detail, q=d.ibkr_positions, pos={};
    if(det)Object.keys(det).forEach(function(t){pos[t]={shares:det[t].shares,cost:det[t].cost,last:det[t].mark}});
    else if(q)Object.keys(q).forEach(function(t){pos[t]={shares:q[t],cost:null}});
    else return null;
    return pozRows(pos,quotes,"cost");
  }
  function loadPoz(){
    if(POZ||pozLoading||!P)return;
    var j=function(u){return fetch(u+"?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.ok?r.json():null})
      .catch(function(){return null}).then(function(o){return o&&window.Vault?Vault.open(o):o})};
    var us=CFG.market==="us", kok=us?"":"../";      /* öteki piyasanın dosyaları kök dizine göre okunur */
    pozLoading=Promise.all([us?P:j(kok+"data/portfolio.json"),us?Q:j(kok+"data/quotes.json"),us?j("bist/data/portfolio.json"):P,us?j("bist/data/quotes.json"):Q,j(RAW+"defter/info_portfolio.json"),j(kok+"defter/data/defter.json")]).then(function(r){
      var uq=(r[1]&&r[1].quotes)||{}, bq=(r[3]&&r[3].quotes)||{};
      var A1=[{n:"Midas-USD",rows:r[0]?pozRows(r[0].portfolio,uq,"cost_basis"):null},{n:"IBKR",rows:ibkrRows(r[5],uq)}],
          A2=[{n:"Midas-TR",rows:r[2]?pozRows(r[2].portfolio,bq,"cost_basis"):null},{n:"Info-TR",rows:r[4]?pozRows(r[4].positions,bq,"cost"):null}];
      POZ=us?A1.concat(A2):A2.concat(A1);
      pozLoading=null; renderPoz();
    });
  }
  function renderPoz(){
    var box=$("pozBody"); box.textContent="";
    POZ.forEach(function(g){
      var h=el("div","sec",g.n); if(g.rows)h.appendChild(el("span","badge",String(g.rows.length))); box.appendChild(h);
      if(!g.rows){box.appendChild(el("div","empty","Veri okunamadı"));return}
      if(!g.rows.length){box.appendChild(el("div","empty","Pozisyon yok"));return}
      var wrap=el("div","box"), tb=el("table","ptbl"), hr=el("tr"), tot=0, miss=false;
      ["Hisse","Adet","Maliyet","Değer"].forEach(function(k){hr.appendChild(el("th","",k))}); tb.appendChild(hr);
      g.rows.forEach(function(r){
        var tr=el("tr"); tr.appendChild(el("td","",r.t));
        tr.appendChild(el("td","",mk(num(r.s,r.s%1?2:0))));
        tr.appendChild(el("td","",r.cb==null?"–":mk(num(r.cb,2))));
        tr.appendChild(el("td","",r.v==null?"fiyat yok":mk(num(r.v,2))));
        if(r.v==null)miss=true; else tot+=r.v; tb.appendChild(tr);
      });
      var tt=el("tr","tot"); tt.appendChild(el("td","","Toplam")); tt.appendChild(el("td")); tt.appendChild(el("td"));
      tt.appendChild(el("td","",mk(num(tot,2))+(miss?"*":""))); tb.appendChild(tt);
      wrap.appendChild(tb); box.appendChild(wrap);
    });
  }

  /* ---------- takip ---------- */
  function renderWatch(){
    var q=(Q&&Q.quotes)||{}, wl=(P.watchlist||[]).slice(), box=$("wl"); box.textContent="";
    if(!wl.length){box.appendChild(el("div","empty","Takip listesi boş"));return}
    var MS=(M&&M.stocks)||{};
    wl.sort(function(a,b){return ((MS[b]&&MS[b].rs&&MS[b].rs.score)||-999)-((MS[a]&&MS[a].rs&&MS[a].rs.score)||-999)});
    wl.forEach(function(t){
      var x=q[t]||{}, row=el("div","wl2"), has=hasInfo(t), s=MS[t], d=(A&&A.tickers&&A.tickers[t])||{};
      var a=el("div","a"), b=el("b","",t); if(has)b.appendChild(el("small","","analiz ›"));
      a.appendChild(b);
      a.appendChild(el("span", x.c?cls(+x.dp||0):"sub", x.c?(usd(+x.c)+"  "+sgn(+x.dp||0)+num(Math.abs(+x.dp||0),2)+"%"+extTag(x)):"–"));
      row.appendChild(a);
      var line=el("div","b"), ch=trendChip(t); if(ch)line.appendChild(ch);
      if(CFG.stateChips&&s&&s.trend){var tp0=s.trend.points; line.appendChild(el("span","chipx "+(tp0>=5?"up":tp0<=2?"dn":"warn"),"Günlük "+tp0+"/7"))}
      var bits=[];
      if(s&&s.rs&&s.rs.score!=null)bits.push("RS "+(s.rs.score>0?"+":"−")+num(Math.abs(s.rs.score),1));
      if(s&&s.verdict)bits.push(s.verdict);
      // adil değer (analist hedefi) ve bilanço tarihi analiz dosyasından
      var tp=d.fundamental&&d.fundamental.target_price, tgt=(typeof tp==="number"&&tp>0)?tp:0;
      if(!tgt&&CFG.targetFromText){var fv=(d.fundamental&&d.fundamental.fair_value)||"", m1=fv.match(/hedefi \$([\d.]+,?\d*)/);  // sayısal alan yoksa metinden
        if(m1)tgt=+m1[1].replace(/\./g,"").replace(",",".")||0}
      if(tgt>0&&x.c)bits.push("hedefe %"+(tgt>=x.c?"+":"−")+num(Math.abs(tgt/x.c*100-100),0));
      // bilanço: önce market.json earn_next (aşağıda); yoksa analiz metninden
      if(!(s&&s.earn_next)){
      var er=((d.fundamental&&d.fundamental.metrics)||[]).filter(function(k){return /bilanço/i.test(k[0])})[0];
      if(er){var MON={Oca:0,"Şub":1,Mar:2,Nis:3,May:4,Haz:5,Tem:6,"Ağu":7,Eyl:8,Eki:9,Kas:10,Ara:11},mm=String(er[1]).match(/(\d{1,2}) (\S{3}) (\d{4})/);
        if(mm&&MON[mm[2]]!==undefined){var dd=Math.ceil((new Date(+mm[3],MON[mm[2]],+mm[1])-new Date())/864e5);if(dd>=0)bits.push("bilanço "+dd+" gün")}}
      }
      var zz=(P.buy_zones||{})[t]; if(zz!=null){if(typeof zz==="number")zz={below:zz};
        bits.push("🎯 alarm "+(zz.below!=null?"≤"+usd(+zz.below):"")+(zz.above!=null?" ≥"+usd(+zz.above):""))}
      if(s&&s.earn_next){var ed=Math.ceil((new Date(s.earn_next+"T12:00:00Z")-new Date())/864e5);if(ed>=0&&ed<=7)bits.push("📅 bilanço "+ed+" gün")}
      if(s&&s.ema20&&s.close)bits.push(CFG.plain?(s.close>=s.ema20?"20 günlük çizginin üstünde (geri çekilmede giriş "+num(s.ema20,2)+")":"giriş için 20 günlük çizgi ("+num(s.ema20,2)+") üstü kapanış")
        :(s.close>=s.ema20?"EMA20 üstünde (geri çekilmede giriş "+num(s.ema20,2)+")":"giriş için EMA20 ("+num(s.ema20,2)+") üstü kapanış"));
      line.appendChild(document.createTextNode(bits.join(" · ")));
      row.appendChild(line);
      if(has){row.style.cursor="pointer";row.addEventListener("click",function(){openAnaliz(t)})}
      box.appendChild(row);
    });
  }

  /* ---------- haber satırı (Analiz → Haber) ---------- */
  function newsItem(n){
    if(typeof n==="string"){var m=n.match(/^([^:]{3,16}):\s*([\s\S]+)$/); n=m?{date:m[1],title:m[2]}:{title:n}}   /* ABD haberleri "23 Ara: ..." düz metindir */
    n.title=n.title?String(n.title).replace(/^./,function(c){return c.toLocaleUpperCase("tr-TR")}):"";
    var a=el("a","news"); a.textContent="";
    var url=(n.url||""); if(url.indexOf("https://")===0){a.href=url;a.target="_blank";a.rel="noopener noreferrer"}
    a.appendChild(el("div","",n.title||""));
    a.appendChild(el("div","d",(n.date||"")+(n.src?" · "+n.src:"")));
    return a;
  }
  /* ---------- analiz ---------- */
  /* 'Göstergeler ne anlatır?' sözlüğü: ABD (EMA/SMA/Supertrend) ve sade dil (BIST) */
  var GLOSS_US=[["EMA / SMA","Hareketli ortalama. Fiyat ortalamanın üstündeyse o zaman diliminde alıcılar baskın. Kısa ortalamanın uzunu yukarı kesmesi trend dönüşü işaretidir."],
       ["RSI","0-100 arası ivme. 70 üstü aşırı alım, 30 altı aşırı satım; 50 üstü alıcı, altı satıcı baskısı."],
       ["MACD","İki ortalama farkı. Sinyal çizgisinin üstüne çıkması ivmenin yukarı döndüğünü gösterir."],
       ["ADX","Trendin gücü (yönü değil). 20 altı trend yok, 25 üstü güçlü trend."],
       ["Supertrend","ATR'ye göre çizilen iz süren çizgi. Fiyat çizginin altına inince yön düşüşe döner; geçici stop gibi okunur."],
       ["ATR stop","Hissenin günlük ortalama oynaklığına (ATR) göre stop: günlük kapanışın 2×ATR aşağısı. Takip eden stop yalnız kapanışla ve yalnız yukarı taşınır."],
       ["Elliott","Fiyatın 5 itki + 3 düzeltme dalgası yaptığı varsayımı. Kural tabanlı tahmindir, kesin sayım değildir; tek başına al/sat sinyali değildir."],
       ["Zaman dilimi uyumu","Haftalık ve günlük yön trendi, 4s ve 15dk giriş zamanlamasını gösterir. Hepsi aynı yöndeyse sinyal güçlüdür."]
  ];
  var GLOSS_PLAIN=[["Ortalama çizgileri","Fiyatın son N günün ortalamasına göre konumu. Fiyat çizginin üstündeyse o zaman diliminde alıcılar baskın; kısa çizginin uzunu yukarı kesmesi trend dönüşü işaretidir."],
       ["RSI","0-100 arası ivme. 70 üstü aşırı alım, 30 altı aşırı satım; 50 üstü alıcı, altı satıcı baskısı."],
       ["MACD","İki ortalama farkı. Sinyal çizgisinin üstüne çıkması ivmenin yukarı döndüğünü gösterir."],
       ["ADX","Trendin gücü (yönü değil). 20 altı trend yok, 25 üstü güçlü trend."],
       ["15dk Tamam yada Devam","Fiyatı izleyen çizgi. Fiyat çizginin altına inince 'Tamam', üstüne çıkınca 'Devam'; geçici stop gibi okunur."],
       ["ATR stop","Hissenin günlük ortalama oynaklığına (ATR) göre stop: günlük kapanışın 2×ATR aşağısı. Takip eden stop yalnız kapanışla ve yalnız yukarı taşınır."],
       ["Elliott","Fiyatın 5 itki + 3 düzeltme dalgası yaptığı varsayımı. Kural tabanlı tahmindir, kesin sayım değildir; tek başına al/sat sinyali değildir."],
       ["Zaman dilimi uyumu","Haftalık ve günlük yön trendi, 4S ve 15dk giriş zamanlamasını gösterir. Hepsi aynı yöndeyse sinyal güçlüdür."]
  ];
  function openAnaliz(t){cur=t;showTab("analiz",sub)}
  function renderAnaliz(){
    var T=(A&&A.tickers)||{}, chips=$("chips"), body=$("abody");
    var hl=Object.keys((P&&P.portfolio)||{}), wl=((P&&P.watchlist)||[]).filter(function(t){return hl.indexOf(t)<0});
    var keys=hl.concat(wl);
    chips.textContent=""; body.textContent="";
    $("anote").textContent=A&&A.note?A.note+(A.updated?" (Yazılı analiz: "+A.updated+")":""):"";
    if(!keys.length){body.appendChild(el("div","empty","Henüz elde tutulan ya da takip edilen hisse yok"));return}
    if(!cur||keys.indexOf(cur)<0)cur=keys[0];
    [["Elimde",hl],["Takip",wl]].forEach(function(g){
      if(!g[1].length)return;
      var grp=el("div","chipg"); grp.appendChild(el("span","chipl",g[0]));
      g[1].forEach(function(t){
        var c=el("button","chip"+(t===cur?" on":""),t);
        c.addEventListener("click",function(){cur=t;renderAnaliz()});
        grp.appendChild(c);
      });
      chips.appendChild(grp);
    });
    $("finviz").style.display=sub==="haber"?"":"none";
    var d=T[cur]||{}, q=((Q&&Q.quotes)||{})[cur]||{}, box=el("div","body");
    var krn=sub==="temel"&&KRN&&KRN.symbols&&KRN.symbols[cur]&&window.KarneView;
    var noText=!T[cur]&&sub!=="teknik"&&!krn;

    if(sub==="temel"&&OLY&&window.OlayView)OlayView.render(box,cur,OLY,new Date().toLocaleDateString("en-CA",{timeZone:MKT.tz}));
    if(sub==="temel"&&BEK&&window.BeklentiView)BeklentiView.render(box,cur,BEK,CFG.cur);
    if(sub!=="teknik"&&PEND.a){
      box.appendChild(el("div","empty","Yükleniyor…"));
    }else if(noText){
      box.appendChild(el("div","sub","Bu hisse için henüz yazılı analiz yok (sadece Teknik sekmesinde veri var)."));
    }else if(sub==="momentum"){
      var m=d.momentum||{};
      box.appendChild(el("div","big "+momCls(m.status),m.status||"–"));
      box.appendChild(el("div","",mc(m.text||"")));
      if(typeof d.momentum_date==="string"&&/^\d{4}-\d{2}-\d{2}/.test(d.momentum_date)){var md=el("div","sub","Analiz tarihi: "+dayTxt(d.momentum_date.slice(0,10)));md.style.marginTop="8px";box.appendChild(md)}
    }else if(sub==="teknik"){
      if(q.c){
        var chg=usd(+q.c)+" ("+sgn(+q.dp||0)+num(Math.abs(+q.dp||0),2)+"%)", tq=q.t?" · "+fmtT(+q.t*1000):"";
        if(q.extp){
          addKV(box,(q.extp==="pre"?"Ön piyasa fiyatı":"Kapanış sonrası fiyat")+(q.ext&&q.ext.t?" · "+fmtT(new Date(q.ext.t).getTime()):""),chg,cls(+q.dp||0));
          addKV(box,"Kapanış"+tq,usd(+q.close));
        }else addKV(box,"Son fiyat"+tq,chg,cls(+q.dp||0));
        addKV(box,"Gün aralığı",usd(+q.l)+" – "+usd(+q.h));
      }
      if(techPending())box.appendChild(el("div","empty","Yükleniyor…"));
      else if(window.TechView){
        var tc={M:M,BARS:BARS,INTRA:INTRA,TREND:CFG.urls.trend?TRENDD:INTRA,P:P,tz:MKT.tz};
        for(var tk in (CFG.tech||{}))tc[tk]=CFG.tech[tk];
        TechView.render(box,cur,tc);
      }
      function det(title,open){var x=document.createElement("details");x.className="tx-d";if(open)x.open=true;x.appendChild(el("summary","",title));box.appendChild(x);return x}
      if((d.technical||[]).length){
        var td=techDate(d), old=td&&td.days>7;  // 7 günden eski yazılı teknik blok kapalı ve "ESKİ" işaretli
        var wn=det(old?TX.written+" — ESKİ ("+td.txt+")":TX.written+" ("+(td?td.txt:(A&&A.updated||""))+")");
        if(old)wn.firstChild.style.color="var(--warn)";
        var ul=el("ul"); d.technical.forEach(function(s){ul.appendChild(el("li","",mc(s)))}); wn.appendChild(ul);
      }
      var raw=det(TX.intraTitle);
      renderIntraday(raw,cur);
      var gl=det("Göstergeler ne anlatır?");
      (CFG.plain?GLOSS_PLAIN:GLOSS_US)
      .forEach(function(k){var r=el("div","kv");r.appendChild(el("span","",k[0]));r.appendChild(el("span","",k[1]));r.lastChild.style.fontWeight="400";gl.appendChild(r)});
    }else if(sub==="temel"){
      var dis=box;
      if(krn){
        var ms0=M&&M.stocks&&M.stocks[cur];
        KarneView.render(box,cur,KRN,{trend:ms0&&ms0.trend});
        if(KYS&&window.KiyasView)KiyasView.render(box,cur,KYS,CFG.cur==="₺");
        var dt=document.createElement("details"); dt.className="tx-d"; dt.appendChild(el("summary","","Tüm rakamlar, hedef ve dilüsyon")); box.appendChild(dt); box=dt;
      }
      ((d.fundamental&&d.fundamental.metrics)||[]).forEach(function(kv){
        var k=el("div","kv"); k.appendChild(el("span","",kv[0])); k.appendChild(el("span","",kv[1])); box.appendChild(k)});
      if(d.fundamental&&d.fundamental.fair_value){
        var f=el("div","kv"); f.appendChild(el("span","","Adil değer")); var fvt=d.fundamental.fair_value, tpv=d.fundamental.target_price;
        if(typeof tpv==="number"&&tpv>0&&+q.c>0){var gp=(tpv/+q.c-1)*100; fvt+=" (güncel fiyata göre %"+sgn(gp)+num(Math.abs(gp),0)+")"}
        f.appendChild(el("span","",fvt)); box.appendChild(f)}
      if(d.dilution){
        var r=el("div","kv"); r.appendChild(el("span","","Sermaye artırımı riski (12 ay)"));
        r.appendChild(el("span",riskCls(d.dilution.risk),d.dilution.risk)); box.appendChild(r);
        var tx=el("div","sub",d.dilution.text||""); tx.style.marginTop="8px"; box.appendChild(tx)}
      finvizRows(box,cur);
      box=dis;
    }else if(sub==="haber"){
      box.style.padding="0"; box.style.overflow="hidden";
      var items=d.news||[]; if(!items.length)box.appendChild(el("div","empty","Haber yok"));
      items.forEach(function(n){box.appendChild(newsItem(n))});
    }
    body.appendChild(box);
    if(krn){var kt=KarneView.tablo(KRN,keys,cur,function(t){cur=t;renderAnaliz();window.scrollTo(0,0)}); if(kt)body.appendChild(kt)}
  }

  /* ---------- short, içeriden işlem, analist notu (docs/data/finviz.json; yalnız CFG.finviz olan sayfada) ---------- */
  function fvMoney(v){return v>=999500?num(v/1e6,1)+" mn $":num(v/1e3,0)+" bin $"}
  function fvAge(iso){return Math.floor((Date.now()-new Date(iso.length>10?iso:iso+"T00:00:00Z").getTime())/864e5)}
  var FVK={short:"Short",iceriden:"İçeriden",analist:"Analist"}, fvAll=false;
  function renderFinviz(){
    var b=$("finviz"); if(!b)return; b.textContent="";
    if(!FV||!FV.tickers)return;
    var hl=Object.keys((P&&P.portfolio)||{}), all=hl.concat(((P&&P.watchlist)||[]).filter(function(t){return hl.indexOf(t)<0}));
    var sh=all.filter(function(t){var x=FV.tickers[t];return x&&(hl.indexOf(t)>=0||x.short>=20)}).sort(function(x,y){return FV.tickers[y].short-FV.tickers[x].short});
    var ev=(FV.olaylar||[]).filter(function(o){return all.indexOf(o.t)>=0&&fvAge(o.tarih)<=30});
    if(!sh.length&&!ev.length)return;
    b.appendChild(el("div","sec","Short ve içeriden işlem"));
    var bx=el("div","box");
    if(sh.length){
      var w=el("div","fvs");
      sh.forEach(function(t){var x=FV.tickers[t],c=el("button","fvc"+(x.short>=20?" hi":""));
        c.type="button"; c.appendChild(el("b","",t)); c.appendChild(document.createTextNode(" %"+num(x.short,1)));
        c.addEventListener("click",function(){sub="temel";openAnaliz(t)}); w.appendChild(c)});
      bx.appendChild(el("div","fvl","Açığa satılan pay oranı (%20 ve üstü yüksek)")); bx.appendChild(w);
    }
    (fvAll?ev:ev.slice(0,6)).forEach(function(o){
      var d=el("div","wl link"), l=el("div"); l.appendChild(el("b","",o.t)); l.appendChild(el("div","sub",o.metin));
      var k=el("div","sub",FVK[o.tur]||""); k.style.textAlign="right"; k.style.flex="0 0 auto"; k.style.marginLeft="12px";
      k.className="sub "+(o.yon>0?"up":o.yon<0?"dn":"warn"); k.appendChild(el("div","sub",dayTxt(o.tarih)));
      d.appendChild(l); d.appendChild(k); d.addEventListener("click",function(){sub="temel";openAnaliz(o.t)}); bx.appendChild(d)});
    if(!ev.length)bx.appendChild(el("div","empty","Son 30 günde önemli hareket yok"));
    if(ev.length>6){var m=el("button","fvm",fvAll?"Daha az göster":"Tümünü göster ("+ev.length+")"); m.type="button";
      m.addEventListener("click",function(){fvAll=!fvAll;renderFinviz()}); bx.appendChild(m)}
    b.appendChild(bx);
    var old=fvAge(FV.updated)>4;
    b.appendChild(el("div","note"+(old?" stale":""),(old?"ESKİ VERİ · ":"")+"Finviz, "+fmtT(new Date(FV.updated).getTime())+". Bilgi amaçlı; stop ve alım kuralını değiştirmez."));
  }
  function finvizRows(box,t){
    var x=FV&&FV.tickers&&FV.tickers[t]; if(!x)return;
    addKV(box,"Short oranı"+(x.stale?" (eski)":""),"%"+num(x.short,1)+(x.short_gun?" · kapatma "+num(x.short_gun,1)+" gün":""),x.short>=20?"warn":"");
    addKV(box,"İçeriden (90 gün)",x.iceriden_var?(x.al90||x.sat90?"alım "+fvMoney(x.al90)+" · satış "+fvMoney(x.sat90):"işlem yok"):"kayıt yok",x.al90>x.sat90?"up":x.sat90>x.al90?"dn":"");
    var n=(x.analist||[])[0]; if(n)addKV(box,"Son analist notu",dayTxt(n.tarih)+" "+n.kurum+": "+n.not+(n.hedef?" ("+n.hedef+")":""));
  }

  /* ---------- başlat ---------- */
  function loadRaw(u){return fetch(u+"?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.ok?r.json():null}).catch(function(){return null})}
  /* Performans kartı. perfFromRows (BIST): toplam/maliyet renderPortfolio satırlarından; ABD: kendisi hesaplar (kotasyon yoksa maliyet fiyatı). */
  function renderPerf(rows,total,cost){
    if(!window.PerfView||!P||!H)return;
    if(!CFG.perfFromRows){
      var q=(Q&&Q.quotes)||{}, v=0, c=0;
      Object.keys(P.portfolio||{}).forEach(function(t){var p=P.portfolio[t],px=+(q[t]&&q[t].c)||p.cost_basis;v+=p.shares*px;c+=p.shares*p.cost_basis});
      total=v+(+P.cash||0); cost=c;
    }
    try{PerfView.render($("perfBox"),{H:H,P:P,Q:Q,hide:hide,total:total,cost:cost,cur:CFG.cur,
      today:new Date().toLocaleDateString("en-CA",{timeZone:MKT.tz})})}
    catch(e){$("perfBox").textContent="Performans hatası: "+e.message}
  }
  function renderKarar(){
    if(!window.KararView||!SLOG||!H||!P||!$("kararBox"))return;
    function c(b){return {SL:SLOG,ISL:ISL,pazar:CFG.market,H:H,P:P,Q:Q,BARS:BARS,cur:CFG.cur,hide:hide,bolum:b}}
    try{KararView.render($("kararBox"),c("acik"));KararView.render($("gecmisBox"),c("gecmis"));
      var g={}; KararView.topla(SLOG,KararView.kitaplar(ISL,CFG.market,H,P),Q,BARS).acik.forEach(function(o){g[o.s.hisse]=1}); rozet(Object.keys(g).length)}
    catch(e){$("kararBox").textContent="Karar takibi hatası: "+e.message}
  }
  function renderSector(){
    if(PEND.m)return;
    if(!window.SectorView)return;
    var ctx={M:M,N:NOTES,A:A,P:P,Q:Q,BARS:BARS,KRN:KRN,SIRA:SIRA,hide:hide,bench:CFG.sector.bench,cur:CFG.cur,picksNote:CFG.sector.picksNote};
    ctx.view=ALT.piyasa; ctx.yenile=renderSector; var GP=SectorView.paylas()?null:P;   /* paylaşım modunda portföye özel her şey gizli */
    try{SectorView.render($("sbody"),ctx)}catch(e){$("sbody").textContent="Piyasa görünümü hatası: "+e.message}
    try{SectorView.strip($("riskStrip"),GP,Q,M,hide,ctx);SectorView.risk($("riskBody"),ctx)}catch(e){$("riskBody").textContent="Risk hesabı hatası: "+e.message}
    if(window.YeniView&&$("yeniBody"))try{
      var ys=[]; if(GP&&H&&SLOG&&window.KararView)ys=KararView.topla(SLOG,KararView.kitaplar(ISL,CFG.market,H,P),Q,BARS).acik.map(function(o){return {t:o.s.hisse,tam:o.s.kalan===0}});
      YeniView.render($("yeniBody"),{M:M,P:GP,Q:Q,BEK:BEK,KYS:KYS,bench:CFG.sector.bench,cur:CFG.cur,book:GP&&M&&M.regime?SectorView.book(P,Q,M):null,sat:ys})}catch(e){$("yeniBody").textContent="Yeni hisse hatası: "+e.message}
    [["taramaBody","tarama"],["takvimBody","takvim"]].forEach(function(x){var b=$(x[0]); b.textContent="";
      try{TaramaView.render(b,{M:M,P:GP,KRN:KRN,BEK:BEK,bench:CFG.sector.bench,cur:CFG.cur,bolum:x[1]})}catch(e){b.textContent="Tarama hatası: "+e.message}});
  }
  /* Kayıt › İşlem gir: form bağlantısı, defter, haftalık plan ve son işlemler */
  function renderIslem(){
    var b=$("islemBody"); if(!b)return; b.textContent="";
    [[CFG.islemHref,"✍️ İşlem gir","Al, sat, para yatır ya da çek; toplu giriş de var","#5aa9ff"],[CFG.defterHref,"📒 Portföy defteri","Dört hesabın günlük kaydı","#3ee08f"],[CFG.teknikHref,"📐 Haftalık plan","Bütün seviyeler ve emirler","#ff9f43"]].forEach(function(x){
      if(!x[0])return; var a=el("a","btnl",x[1]); a.href=x[0]; a.style.color=x[3]; a.appendChild(el("small","",x[2])); b.appendChild(a)});
    var T=((H&&H.transactions)||[]).filter(function(x){return !x.undone&&(x.action==="buy"||x.action==="sell")&&x.date}).slice().sort(function(p,q){return p.date<q.date?1:-1}).slice(0,10);
    if(!T.length)return;
    b.appendChild(el("div","sec","Son işlemler")); var w=el("div","box");
    T.forEach(function(x){var r=el("div","wl"), l=el("div"); l.appendChild(el("b","",x.ticker)); l.appendChild(el("div","sub",dayTxt(x.date.slice(0,10))+" · "+usd(+x.price))); r.appendChild(l);
      r.appendChild(el("span",x.action==="buy"?"up":"dn",(x.action==="buy"?"Alış ":"Satış ")+mk(num(+x.shares,x.shares%1?2:0)+" adet"))); w.appendChild(r)}); b.appendChild(w);
    b.appendChild(el("div","note","Midas hesabının formdan girilen işlemleri."));
  }
  altCiz();
  function renderAll(){renderIslem();renderFinviz();renderPortfolio();renderWatch();renderAnaliz();renderSector();renderKarar();if(!CFG.perfFromRows)renderPerf()}
  /* İsteğe bağlı dosyalar arka planda yüklenir: gelmeyen dosya sayfayı bozmaz, gelen dosya ilgili görünümü yeniler. */
  function bg(p,key,set){
    p.then(set,function(){}).catch(function(){}).then(function(){PEND[key]=false;try{renderAll()}catch(e){}});
  }
  Promise.all([load("portfolio.json"),load("quotes.json")]).then(function(r){
    P=r[0];Q=r[1];
    if(Q&&Q.quotes)Object.keys(Q.quotes).forEach(function(t){Q.quotes[t]=eff(Q.quotes[t])});
    renderAll();
    if(window.Rain&&window.__rainDone){window.__rainDone();window.__rainDone=null}
    if(!git(location.hash))showTab("portfoy");
    setInterval(renderStatus,60000);
    bg(load("history.json",true),"h",function(j){H=j});
    bg(loadRaw(CFG.urls.market),"m",function(j){M=j});
    bg(load("analysis.json",true),"a",function(j){A=j});
    bg(loadRaw(CFG.urls.intra),"i",function(j){INTRA=j});
    bg(loadRaw(CFG.urls.bars),"b",function(j){BARS=j});
    if(CFG.urls.trend)bg(loadRaw(CFG.urls.trend),"t",function(j){TRENDD=j});
    if(CFG.finviz)bg(load("finviz.json",true),"f",function(j){FV=j});
    if(window.BeklentiView)bg(load("beklenti.json",true),"bk",function(j){BEK=j});
    if(window.KiyasView)bg(load("kiyas.json",true),"ky",function(j){KYS=j});
    if(window.IsiView)bg(load("sektor_sira.json",true),"sr",function(j){SIRA=j});
    if(CFG.karne)bg(load("karne.json",true),"k",function(j){KRN=j});
    if(window.OlayView)bg(load("olaylar.json",true),"ol",function(j){OLY=j});
    bg(load((CFG.defterHref||"defter/index.html").replace("index.html","")+"data/islem.json",true,1),"is",function(j){ISL=j});
    bg(load("sinyal_log.json",true),"sl",function(j){SLOG=j});
    bg(load("sector_notes.json",true),"n",function(j){NOTES=j});
  }).catch(function(e){
    $("pnl").textContent="veri alınamadı";
    $("msg").appendChild(el("div","err","Veri okunamadı: "+e.message));
  });
})();
