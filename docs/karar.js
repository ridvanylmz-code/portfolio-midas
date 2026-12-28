/* Karar takibi: satış sinyali (data/sinyal_log.json) ile şifreli işlem kaydını telefonda eşler.
   "Sinyal geldi mi, uygulandı mı, beklemek ne getirdi?" + çıkış kalitesi. Hesap yalnız tarayıcıda; hiçbir şey dışarı gitmez.
   ES5; tüm metin textContent ile yazılır. */
(function(){
  "use strict";
  var TF={"4s":["4 saatlik stop","en fazla 1 porsiyon kalsın"],"1H":["Haftalık stop","tamamen çık"],cekirdek:["Çekirdek stop","1 porsiyon sat"]};
  var AY=["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"], AZ=10;
  var PORSIYON={us:1200,bist:20000};   /* 1 porsiyonun varsayılan para karşılığı ($ / TL); teknik/haftalik.py PORSIYON ile aynı */
  function varsayilan(k,f){var x=PORSIYON[k]/f; return !(x>0)?0:k==="us"&&x<10?Math.round(x*100)/100:Math.max(1,Math.round(x))}
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function n(x,d){return (+x).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function pc(x,d){return (x>=0?"+":"−")+"%"+n(Math.abs(x),d===undefined?1:d)}
  function gun(i){return (+i.slice(8,10))+" "+AY[+i.slice(5,7)-1]}
  function fark(a,b){return Math.round((Date.parse(b+"T12:00:00Z")-Date.parse(a+"T12:00:00Z"))/864e5)}
  function ort(a){return a.length?a.reduce(function(s,x){return s+x},0)/a.length:null}
  function porsOku(){try{return JSON.parse(localStorage.getItem("pm_pors")||"{}")||{}}catch(e){return {}}}
  function porsYaz(t,v){var o=porsOku(); if(v>0)o[t]=v; else delete o[t]; try{localStorage.setItem("pm_pors",JSON.stringify(o))}catch(e){}}
  function islemler(H,t){return ((H&&H.transactions)||[]).filter(function(x){return !x.undone&&(x.action==="buy"||x.action==="sell")&&(!t||x.ticker===t)&&+x.shares>0})}

  /* Hesap defterleri: islem.json (4 hesabın işlemleri) → [{acc,ad,H,P}]. Eldeki adet = kayıtlardan net + bilinen fark. */
  var HESAP={us:[["midas_usd","Midas-USD"],["ibkr","IBKR"]],bist:[["midas_tr","Midas-TR"],["info_tr","Info-TR"]]};
  function kitaplar(ISL,pazar,H,P){
    if(!ISL||!ISL.rows)return [{acc:"",ad:"",H:H,P:P,k:pazar}];
    var boy=(ISL.porsiyon||{})[pazar==="us"?"abd":"bist"]||{};   /* sabit boylar (şifreli kutu): "HİSSE" Midas, "info_tr:HİSSE" öteki hesap */
    function boyu(acc){var o={}, m=acc.indexOf("midas")===0; Object.keys(boy).forEach(function(b){var i=b.indexOf(":"); if(i<0?m:b.slice(0,i)===acc)o[b.slice(i+1)]=boy[b]}); return o}
    return HESAP[pazar].map(function(a){var tx=[],net={},pf={};
      ISL.rows.forEach(function(r){if(r.acc!==a[0]||!r.sym||!(+r.qty>0)||["open","buy","sell"].indexOf(r.act)<0)return;
        net[r.sym]=(net[r.sym]||0)+(r.act==="sell"?-r.qty:+r.qty); if(r.act!=="open")tx.push({action:r.act,ticker:r.sym,date:r.d,shares:+r.qty,price:+r.px})});
      (ISL.recon||[]).forEach(function(r){if(r.acc===a[0])net[r.sym]=+r.held});
      /* islem.json gece yazılır; o günden sonra formdan girilen Midas işlemleri history.json'dan eklenir (aynı işlem iki kez sayılmaz) */
      if(a[0].indexOf("midas")===0){var var_=tx.slice(), son=ISL.rows.reduce(function(m,y){return y.acc===a[0]&&y.d>m?y.d:m},""), ac={}; ISL.rows.forEach(function(y){if(y.acc===a[0]&&y.act==="open"&&!(ac[y.sym]>y.d))ac[y.sym]=y.d});
        islemler(H).forEach(function(y){if(!y.date||y.date<son||y.date<=ac[y.ticker])return;   /* açılış satırı o güne kadarki alımları içerir */
          for(var i=0;i<var_.length;i++){var z=var_[i]; if(z.ticker===y.ticker&&z.action===y.action&&Math.abs(z.shares-y.shares)<1e-6&&Math.abs(z.price-y.price)<1e-6&&Math.abs(fark(z.date,y.date))<=1){var_.splice(i,1);return}}
          tx.push(y); net[y.ticker]=(net[y.ticker]||0)+(y.action==="sell"?-y.shares:+y.shares)})}
      Object.keys(net).forEach(function(t){if(net[t]>1e-6)pf[t]={shares:net[t]}});
      return {acc:a[0],ad:a[1],k:pazar,boy:boyu(a[0]),H:{transactions:tx},P:{portfolio:pf}}});
  }
  function sonFiyat(Q,BARS,t){var q=((Q&&Q.quotes)||{})[t], b=((BARS&&BARS.bars)||{})[t]; return +(q&&q.c)||(b&&b.length?+b[b.length-1][4]:0)||null}

  /* Tek sinyalin durumu. Haftalık ve çekirdek stop kapanışta oluşur: aynı günün satışı sinyalden öncedir. */
  function durum(s,H,P,Q,pors,acc,BARS,boy,pz){
    var gece=s.tf==="1H"||s.tf==="cekirdek", T=islemler(H,s.hisse).filter(function(x){return gece?x.date>s.tarih:x.date>=s.tarih});
    var cur=+((P&&P.portfolio&&P.portfolio[s.hisse])||{}).shares||0, al=0, sat=0;
    T.forEach(function(x){if(x.action==="buy")al+=+x.shares; else sat+=+x.shares});
    var s0=cur-al+sat; if(!(s0>1e-6))return null;                       /* sinyal günü elde değildi */
    var p=+pors[(acc?acc+":":"")+s.hisse]||+(boy||{})[s.hisse]||varsayilan(pz,s.fiyat), tahmin=!p&&s.kalan!==0; if(!p)p=s0/4;      /* boy: telefondaki kutu → elle verilmiş → 1.200 $ / 20.000 TL (sinyal fiyatından) → eldekinin dörtte biri */
    var kal=s.kalan===null||s.kalan===undefined?Math.max(0,s0-p):Math.min(s0,s.kalan*p), hedef=s0-kal;
    var px=sonFiyat(Q,BARS,s.hisse), o={s:s,acc:acc||"",s0:s0,hedef:hedef,tahmin:tahmin,px:px,p:p,satilan:Math.min(sat,hedef)};
    if(!(hedef>1e-6)){o.d="uygun";return o}
    var k=0,tut=0,son=null; T.filter(function(x){return x.action==="sell"}).sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:0}).forEach(function(x){
      if(k>=hedef-1e-9)return; var q=Math.min(+x.shares,hedef-k); k+=q; tut+=q*+x.price; son=x.date});
    o.alim=T.some(function(x){return x.action==="buy"&&(!s.donus||x.date<s.donus.tarih)});
    if(k>=hedef*0.98){o.d="uygulandi"; o.gun=fark(s.tarih,son); o.fiyat=tut/k; o.tarih=son}
    else if(s.donus){o.d=s.donus.tarih===s.tarih?"anlik":"dondu"; o.fiyat=s.donus.fiyat; o.gun=fark(s.tarih,s.donus.tarih)}
    else{o.d=k>0?"kismen":"bekliyor"; o.fiyat=px; o.gun=fark(s.tarih,o.bugun=new Date().toLocaleDateString("en-CA"))}
    o.etki=o.fiyat?(o.fiyat/s.fiyat-1)*100:null;
    return o;
  }
  /* Hangi açık sinyal daha ağır: "tamamen çık" her zaman önce; sonra HÂLÂ satılacak miktar (satılan düşülür); eşitse eski olan */
  function agir(o,e){
    var x=o.s.kalan===0, y=e.s.kalan===0; if(x!==y)return x;
    var f=(o.hedef-o.satilan)-(e.hedef-e.satilan); return Math.abs(f)>1e-6?f>0:o.s.bar<e.s.bar;
  }
  function hesap(SL,H,P,Q,pors){return topla(SL,[{acc:"",ad:"",H:H,P:P}],Q,null,pors)}
  function topla(SL,K,Q,BARS,pors){
    pors=pors||porsOku(); var D=[], by={}, acik, sonBar=(SL&&SL.son_bar)||"";
    K.forEach(function(k){((SL&&SL.sinyaller)||[]).forEach(function(s){if(s.tf==="1s")return;   /* 1 saatlik kademe 28.12.2026'dan beri yalnız uyarı */
      var o=durum(s,k.H,k.P,Q,pors,k.acc,BARS,k.boy,k.k); if(o){o.ad=k.ad;o.yeni=s.tarih>=sonBar;D.push(o)}})});
    D.forEach(function(o){if(o.d!=="bekliyor"&&o.d!=="kismen")return; var t=o.acc+":"+o.s.hisse, e=by[t];   /* hisse başına en ağır sinyal */
      if(!e||agir(o,e))by[t]=o});
    acik=Object.keys(by).map(function(t){return by[t]}).sort(function(a,b){return (a.s.kalan===0?0:1)-(b.s.kalan===0?0:1)||(a.s.bar<b.s.bar?-1:1)});
    var uy=D.filter(function(o){return o.d==="uygulandi"}), kac=D.filter(function(o){return o.d==="dondu"}), gec=acik.filter(function(o){return !o.yeni}), top=uy.length+kac.length+gec.length;
    return {hepsi:D,acik:acik,uygulanan:uy,donen:kac,toplam:top,baslangic:SL&&SL.baslangic,
      oran:top?uy.length/top*100:null,gun:ort(uy.map(function(o){return o.gun})),
      etki:ort(uy.concat(kac,gec).map(function(o){return o.etki}).filter(function(x){return x!==null}))};
  }

  /* Çıkış kalitesi: günlük mumu olan satışlar. mfe = eldeyken görülen en yüksek kazanç, sonra = satıştan 10 işlem günü sonrası. */
  function cikis(H,BARS){
    var B=(BARS&&BARS.bars)||{}, out=[], say=0, poz={};
    islemler(H).slice().sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:0}).forEach(function(x){
      var t=x.ticker, q=poz[t]||(poz[t]={k:0,bas:x.date}); if(x.action==="buy"){if(q.k<1e-6)q.bas=x.date;q.k+=+x.shares;return}
      say++; q.k=Math.max(0,q.k-x.shares); var c=+x.cost_basis_after, b=B[t]; if(!b||!(c>0))return;
      var ic=b.filter(function(r){return r[0]>=q.bas&&r[0]<=x.date}); if(!ic.length||b[0][0]>q.bas)return;   /* giriş mumlardan eskiyse ölçülmez */
      var mfe=Math.max.apply(null,ic.map(function(r){return r[2]})), mae=Math.min.apply(null,ic.map(function(r){return r[3]})), so=b.filter(function(r){return r[0]>x.date});
      out.push({t:t,tarih:x.date,sonuc:(x.price/c-1)*100,mfe:(mfe/c-1)*100,mae:(mae/c-1)*100,sonra:so.length>=10?(so[9][4]/x.price-1)*100:null})});
    var kar=out.filter(function(o){return o.sonuc>0&&o.mfe>0}), sn=out.filter(function(o){return o.sonra!==null});
    return {say:say,olculen:out,yakalama:ort(kar.map(function(o){return Math.min(100,o.sonuc/o.mfe*100)})),karN:kar.length,
      eriyen:out.filter(function(o){return o.sonuc<=0&&o.mfe>=8}).length,sonra:ort(sn.map(function(o){return o.sonra})),sonraN:sn.length};
  }

  function css(){
    if(document.getElementById("krr-css"))return; var s=document.createElement("style"); s.id="krr-css";
    s.textContent=".krr>.krr-m{margin-top:8px}.krr{background:rgba(17,21,31,.82);border:1px solid var(--line,#1d2330);border-radius:16px;padding:14px;margin:10px 0}"+
      ".krr-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:18px;font-weight:700}.krr-m{color:var(--mut,#7d8798);font-size:12.5px;font-weight:400}"+
      ".krr-a{border:1px solid rgba(255,92,108,.45);background:rgba(255,92,108,.07);border-radius:12px;padding:11px 12px;margin-top:10px}.krr-a.y{border-color:rgba(245,185,66,.4);background:rgba(245,185,66,.06)}"+
      ".krr-a .u{display:flex;justify-content:space-between;gap:10px;font-weight:700}.krr-a .m{font-size:13px;margin-top:4px}"+
      ".krr-p{display:flex;align-items:center;gap:8px;margin-top:8px;font-size:13px;color:var(--mut,#7d8798)}.krr-p input{width:84px;min-height:36px;background:#0d111a;color:var(--txt,#e8ecf4);border:1px solid #2a3348;border-radius:9px;padding:4px 9px;font:inherit;font-size:16px}"+
      ".krr-k{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}.krr-k>div{background:#151b28;border-radius:12px;padding:10px;font-size:12.5px;color:var(--mut,#7d8798)}.krr-k b{display:block;font-size:16px;color:var(--txt,#e8ecf4);margin-top:2px}"+
      ".krr-k b.up{color:var(--up)}.krr-k b.dn{color:var(--dn)}.krr-d{margin-top:10px}.krr-d summary{cursor:pointer;color:var(--acc,#5aa9ff);font-weight:600;font-size:13.5px;padding:6px 0}"+
      ".krr-r{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-top:1px solid var(--line,#1d2330);font-size:13px}.krr-r span:last-child{text-align:right}";
    document.head.appendChild(s);
  }
  function etkiTxt(o){return o.etki===null?"fiyat yok":"beklemek "+pc(o.etki)}
  function emir(o,hide){
    var s=o.s, a=n(o.hedef-o.satilan,(o.hedef-o.satilan)%1?1:0);
    return s.kalan===0?"Tamamen çık"+(hide?"":" ("+a+" adet)"):(TF[s.tf]||[s.tf,""])[1].replace(/^./,function(c){return c.toLocaleUpperCase("tr-TR")})+(hide?"":" (satılacak "+(o.tahmin?"≈":"")+a+" adet)");
  }
  function satir(o,r,ctx,yenile){
    var s=o.s, d=el("div","krr-a"+(s.kalan===0?"":" y")), u=el("div","u"); u.appendChild(el("span","",s.hisse+" · "+(TF[s.tf]||[s.tf])[0]+(o.ad?" · "+o.ad:"")));
    u.appendChild(el("span",o.etki<0?"dn":o.etki>0?"up":"",o.yeni?"YENİ":o.etki===null?"–":pc(o.etki))); d.appendChild(u);
    d.appendChild(el("div","m",emir(o,ctx.hide)));
    var bekl=o.yeni?"ilk seansta uygulanacak":o.gun+" gündür açık";
    d.appendChild(el("div","m krr-m",gun(s.tarih)+" kapanışı "+ctx.cur+n(s.fiyat,2)+", çizgi "+ctx.cur+n(s.seviye,2)+" · "+(o.d==="kismen"?"bir kısmı satıldı, ":"")+bekl));
    if(o.alim)d.appendChild(el("div","m warn","⚠ Bu sinyal açıkken alım yapıldı"));
    if(s.kalan!==0&&!ctx.hide){var p=el("label","krr-p","1\u00a0porsiyon\u00a0="), i=document.createElement("input"); i.type="number"; i.inputMode="decimal"; i.min="0"; i.step="any"; i.placeholder=n(o.p,o.p%1?1:0);
      var pk=(o.acc?o.acc+":":"")+s.hisse, v=porsOku()[pk]; if(v)i.value=v; i.addEventListener("change",function(){porsYaz(pk,+i.value);yenile()}); p.appendChild(i); p.appendChild(document.createTextNode(v?"adet (senin girdiğin)":"adet (varsayılan, istersen değiştir)")); d.appendChild(p)}
    return d;
  }
  /* ctx: {SL,H,P,Q,BARS,cur,hide,bolum}: bolum "acik" → yalnız bekleyen satışlar (yoksa kutu boş), "gecmis" → oranlar ve geçmiş, boş → hepsi */
  function render(box,ctx){
    if(!box)return; box.textContent=""; if(!ctx.SL||!ctx.H||!ctx.P)return; css();
    var r=topla(ctx.SL,kitaplar(ctx.ISL,ctx.pazar,ctx.H,ctx.P),ctx.Q,ctx.BARS), c=el("div","krr"), h=el("div","krr-h"), pop=el("div"), b=el("span","","Karar takibi"); h.appendChild(b);
    h.appendChild(el("span","krr-m",r.baslangic?gun(r.baslangic)+"’tan beri":"")); c.appendChild(h); if(window.Info)Info.tip(b,"karar",null,pop); c.appendChild(pop);
    var yenile=function(){render(box,ctx)};
    if(ctx.bolum==="acik"){if(!r.acik.length)return; b.textContent="Bekleyen satış"; if(b.parentNode.querySelector&&window.Info)Info.tip(b,"karar",null,pop); r.acik.forEach(function(o){c.appendChild(satir(o,r,ctx,yenile))}); box.appendChild(c); return}
    if(ctx.bolum==="gecmis"){if(r.acik.length)c.appendChild(el("div","krr-m warn",r.acik.length+" satış bekliyor; Portföy sekmesinde."))}
    else if(r.acik.length)r.acik.forEach(function(o){c.appendChild(satir(o,r,ctx,yenile))}); else c.appendChild(el("div","krr-m","Bekleyen satış sinyali yok."));
    var k=el("div","krr-k"), top=r.toplam;
    function kv(a,v,cl){var x=el("div","",a); x.appendChild(el("b",cl||"",v)); k.appendChild(x)}
    kv("Uygulanan sinyal",r.uygulanan.length+" / "+top); kv("Ortalama uygulama süresi",r.gun===null?"–":n(r.gun,1)+" gün");
    kv("Beklemenin ort. etkisi",r.etki===null?"–":pc(r.etki),r.etki<0?"dn":r.etki>0?"up":""); kv("Uygulanmadan dönen",String(r.donen.length)); c.appendChild(k);
    if(top<AZ)c.appendChild(el("div","krr-m","Kayıt az ("+top+" sinyal); bu oranlardan henüz sonuç çıkarma."));
    var gec=r.uygulanan.concat(r.donen).sort(function(a,x){return a.s.bar<x.s.bar?1:-1}).slice(0,20);
    if(gec.length){var d=el("details","krr-d"); d.appendChild(el("summary","","Geçmiş sinyaller ("+gec.length+")"));
      gec.forEach(function(o){var w=el("div","krr-r"); w.appendChild(el("span","",gun(o.s.tarih)+" · "+o.s.hisse+(o.ad?" ("+o.ad+")":"")+" · "+(TF[o.s.tf]||[o.s.tf])[0]));
        w.appendChild(el("span",o.d==="uygulandi"?"up":"warn",(o.d==="uygulandi"?"uygulandı, "+(o.gun?o.gun+" gün sonra":"aynı gün"):"uygulanmadı, çizgi üstüne döndü")+" · "+etkiTxt(o))); d.appendChild(w)}); c.appendChild(d)}
    var x=cikis(ctx.H,ctx.BARS);
    if(x.olculen.length){var e=el("details","krr-d"); e.appendChild(el("summary","","Çıkış kalitesi ("+x.olculen.length+" / "+x.say+" satış ölçüldü)")); var kk=el("div","krr-k"), eski=k; k=kk;
      kv("Kârlı satışta zirvenin yakalanan kısmı",x.yakalama===null?"–":"%"+n(x.yakalama,0)+" ("+x.karN+" satış)");
      kv("%8+ kârdayken zararla kapanan",String(x.eriyen),x.eriyen?"dn":""); kv("Satıştan 10 gün sonra fiyat",x.sonra===null?"–":pc(x.sonra)+" ("+x.sonraN+" satış)");
      kv("En kötü düşüş (ort.)",pc(ort(x.olculen.map(function(o){return Math.min(0,o.mae)})))); k=eski; e.appendChild(kk);
      e.appendChild(el("div","krr-m","Yalnız günlük fiyatı elimizde olan hisseler ölçülür. Satıştan sonra fiyat hep yükseliyorsa erken satıyorsun demektir.")); c.appendChild(e)}
    box.appendChild(c);
  }
  window.KararView={render:render,hesap:hesap,topla:topla,kitaplar:kitaplar,cikis:cikis,emir:emir,TF:TF};
})();
