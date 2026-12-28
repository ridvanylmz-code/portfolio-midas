/* "Yeni hisse" (Fırsat › Yeni hisse): alım yolunu altı adımda kendisi kontrol eder, takılınan yeri ve kalan adayları gösterir.
   DENEME (Rıdvan 28.12.2026: "beğenmezsek kaldırırız"). Kaldırmak için: bu dosya, menu.js "yeni" satırı, iki tg.html'deki bölüm ve script, app.js YeniView satırları, tests/test_yeni.py.
   Eleme sınanmış bir al kuralı DEĞİLDİR; yalnız kullanıcının kurallarını ve var olan verileri sıraya dizer. Hesap tarayıcıda yapılır. ES5, textContent. */
(function(){
  "use strict";
  var PORSIYON={us:1200,bist:20000}, RISK=1, TEMA=30, HISSE=20, EN_COK=5;    /* karar.js ve risk.js ile aynı */
  var SORU=["kârlılık","büyüme","sağlamlık","gidişat","fiyat"];
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
  function n(x,d){return x===null||x===undefined||isNaN(+x)?"–":(+x).toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d})}
  function guclu(g){return !!g&&/^(Ol|Erken)/.test(g.verdict||"")&&!g.stale}

  /* Bir taraman satırı → {ele: neden|null, uyari: [], risk, uzak}. b: SectorView.book çıktısı ya da null (portföy kilitli) */
  function incele(q,x,b){
    var bist=x.bench!=="SPY", e=q.engel||[], o={q:q,ele:null,adim:3,uyari:[]}, bk=(((x.BEK||{}).symbols)||{})[q.t], tut=((x.P||{}).portfolio)||{}, zayif;
    function ele(a,m){o.ele=m;o.adim=a;return o}
    if(tut[q.t])return ele(3,"zaten elinde");
    if(e.indexOf("sektor")>=0){if(!bist)return ele(3,"sektörü zayıf"); o.uyari.push("sektörü uzun vadede zayıf")}
    if(e.indexOf("uzamis")>=0)return ele(3,"fazla yükselmiş");
    if(e.indexOf("bilanco")>=0)return ele(3,"bilançoya 2 iş günü ya da daha az var");
    if(e.indexOf("sulanma")>=0)return ele(4,"sermaye artırımı riski yüksek");
    if(e.indexOf("kalite")>=0)return ele(4,"karnesinde en az 3 zayıf");
    if(bk&&bk.yon==="asagi"&&!bk.az)return ele(4,"kâr tahmini düşüyor");
    if(!q.soru)o.uyari.push("karnesi henüz yok");
    else{zayif=q.soru.map(function(s,i){return s==="zayif"?SORU[i]:null}).filter(Boolean); if(zayif.length)o.uyari.push("karnede zayıf: "+zayif.join(", "))}
    if(!q.sulanma||q.sulanma==="Doğrulanamadı")o.uyari.push("sermaye artırımı riski taranmadı"); else if(q.sulanma==="Orta")o.uyari.push("sermaye artırımı riski orta");
    if(!bk||!bk.yon)o.uyari.push("analist tahmini yok");
    if(!(q.stop_atr>0)||q.stop_atr>=q.close)return ele(5,"stop hesaplanamadı");
    o.uzak=(1-q.stop_atr/q.close)*100;
    if(b&&b.eq>0){
      var ps=PORSIYON[bist?"bist":"us"], S=((x.M||{}).stocks)||{}, tv=0; o.risk=ps*o.uzak/b.eq;
      b.rows.forEach(function(r){var s=S[r.t]||{}; if(s.group===q.g)tv+=r.v});
      if(o.risk>RISK)return ele(5,"stopta kayıp portföyün %"+n(o.risk,1)+" kadarı, sınır %"+RISK);
      if((tv+ps)/b.eq*100>TEMA)return ele(5,(q.gn||q.g)+" teması %"+TEMA+"'u aşar");
      if(ps/b.eq*100>HISSE)return ele(5,"bir porsiyon portföyün %"+HISSE+"'sini aşar");
    }
    return o;
  }

  /* x: {M,P,Q,BEK,bench,book,sat:[{t,tam}],kapali} → {adimlar:[{ad,cls,d,alt}], aday:[], elenen:[], dur: ilk takılan adım metni|null} */
  function hesapla(x){
    var M=x.M||{}, b=x.book||null, r=M.regime||{}, k=r.kural||{}, A=[], bist=x.bench!=="SPY", sat=x.sat||[], alt=(r.cash_target||[])[0];
    /* 0 izin */
    if(!b)A.push({ad:"Alabilir miyim?",cls:"warn",d:"Portföy kilitli",alt:"Nakit ve bekleyen satış kontrol edilemedi."});
    else{
      var satV=0; sat.forEach(function(s){if(s.tam)b.rows.forEach(function(q){if(q.t===s.t)satV+=q.v})});
      var sonra=b.eq?(b.cash+satV)/b.eq*100:0, nakitAz=alt!=null&&b.cashPct<=alt, L=[];
      if(sat.length)L.push("Bekleyen satış: "+sat.map(function(s){return s.t+(s.tam?" (tamamen çık)":"")}).join(", ")+".");
      if(nakitAz)L.push("Nakit %"+n(b.cashPct,0)+", alt sınır %"+n(alt,0)+"."+(satV&&sonra>alt?" Tam çıkışları yaparsan nakit %"+n(sonra,0)+" olur.":""));
      A.push({ad:"Alabilir miyim?",cls:sat.length||nakitAz?"dn":"up",d:sat.length?"Önce satış":nakitAz?"Nakit yetersiz":"Evet",alt:L.join(" ")||"Bekleyen satış yok, nakit %"+n(b.cashPct,0)+"."});
    }
    /* 1 ortam */
    A.push({ad:"Ortam uygun mu?",cls:k.kod==="risk-off"?"dn":k.kod==="risk-on"?"up":"warn",d:k.ad||"Veri yok",alt:k.kod==="risk-off"?"Risk-off: yeni alım yok.":k.kod==="risk-on"?"Alıma uygun.":k.kod?"Alım olabilir, küçük ve seçici ol.":"Rejim okunamadı."});
    /* 2 sektör */
    var G=(M.groups||[]), iyi=G.filter(guclu).sort(function(p,q){return ((q.rs||{}).score||0)-((p.rs||{}).score||0)});
    A.push({ad:"Hangi sektör güçlü?",cls:iyi.length?"up":"dn",d:iyi.length?iyi.length+" / "+G.length:"Hiçbiri",alt:iyi.length?iyi.slice(0,5).map(function(g){return g.name}).join(", ")+". Güç tek başına alım nedeni değil.":"Güçlü sektör yok; beklemek de bir karardır."});
    /* 3-5 */
    var Z=(M.tarama&&M.tarama.liste)||[], ad={}, D=Z.map(function(q){return incele(q,x,b)});
    iyi.forEach(function(g){ad[g.sym]=/^Erken/.test(g.verdict)?"sektörü toparlanıyor":"sektörü güçlü"});
    function kalan(a){return D.filter(function(o){return !o.ele||o.adim>a}).length}
    var c3=kalan(3), c4=kalan(4), aday=D.filter(function(o){return !o.ele});
    aday.forEach(function(o){o.guclu=!!ad[o.q.g];o.etiket=ad[o.q.g]||""});
    aday.sort(function(p,q){return (q.guclu-p.guclu)||(p.uyari.length-q.uyari.length)||(q.q.rs-p.q.rs)});
    A.push({ad:"Kim güçlü?",cls:c3?"up":"dn",d:c3+" hisse",alt:Z.length?"Trendi güçlü ve endeksi geçen "+Z.length+" hisseden, eleklere takılmayanlar.":"Tarama verisi yok."});
    A.push({ad:"Şirket sağlam mı?",cls:c4?"up":"dn",d:c4+" hisse",alt:"Karne, sermaye artırımı riski ve kâr tahmini."});
    A.push({ad:"Riski taşıyabilir miyim?",cls:aday.length?"up":"dn",d:aday.length+" hisse",alt:b?"Bir porsiyonda stop çalışırsa kayıp en çok %"+RISK+"; tema en çok %"+TEMA+".":"Portföy kilitli olduğu için yalnız stop mesafesine bakıldı."});
    var dur=A.slice(0,2).filter(function(a){return a.cls==="dn"})[0]||null;
    if(!dur&&bist&&!iyi.length)dur=A[2];
    return {adimlar:A,aday:aday,elenen:D.filter(function(o){return o.ele&&o.ele!=="zaten elinde"}),dur:dur};
  }

  function css(){
    if(document.getElementById("yeni-css"))return; var s=document.createElement("style"); s.id="yeni-css";
    s.textContent=".yn-a{display:grid;grid-template-columns:24px 1fr auto;gap:2px 10px;padding:12px 0;border-bottom:1px solid var(--line);align-items:baseline}.yn-a:last-child{border-bottom:0}.yn-n{color:var(--mut);font-variant-numeric:tabular-nums}.yn-b{font-weight:600}.yn-d{font-weight:600;text-align:right}.yn-t{grid-column:2/4;color:var(--mut);font-size:13px;line-height:1.4}"+
      ".yn-e summary{cursor:pointer;color:#5aa9ff;font-weight:600;font-size:14px;padding:12px 0}";
    document.head.appendChild(s);
  }
  function satir(c,sol,kucuk,sag,cls,alt){var r=el("div","sx-row"),h=el("div","sx-r1"),m=el("div","sx-nm",sol);r.style.cursor="default";if(kucuk)m.appendChild(el("small","",kucuk));h.appendChild(m);if(sag)h.appendChild(el("span","sx-v "+(cls||""),sag));r.appendChild(h);(alt||[]).forEach(function(a){if(a)r.appendChild(el("div","sx-r2 "+(a[1]||""),a[0]))});c.appendChild(r)}
  function render(box,x){
    css(); box.textContent=""; var R=hesapla(x), bist=x.bench!=="SPY", c=el("div","sx-card");
    c.appendChild(el("div","sx-t",R.dur?"Şu an yeni alım yok":R.aday.length?"Yol açık: "+Math.min(R.aday.length,EN_COK)+" aday incelenebilir":"Kurallara uyan aday yok"));
    c.appendChild(el("div","sx-s",R.dur?"Takılan adım: "+R.dur.ad.replace(/\?$/,"")+".":R.aday.length?"En çok 2 tanesini seç.":"Zorlamaya gerek yok, haftaya yeniden bak."));
    R.adimlar.forEach(function(a,i){var r=el("div","yn-a"); r.appendChild(el("span","yn-n",i)); r.appendChild(el("span","yn-b",a.ad)); r.appendChild(el("span","yn-d "+a.cls,a.d)); r.appendChild(el("div","yn-t",a.alt)); c.appendChild(r)});
    box.appendChild(c);
    if(R.aday.length){
      var d=el("div","sx-card"); d.appendChild(el("div","sx-t",R.dur?"Yol açılınca bakılacaklar":"Adaylar")); d.appendChild(el("div","sx-s","Güçlü ya da toparlanan sektördekiler önde. Bu sıralama sınanmadı, al önerisi değildir."));
      R.aday.slice(0,EN_COK).forEach(function(o){var q=o.q, k=(((x.KYS||{}).symbols)||{})[q.t], bk=(((x.BEK||{}).symbols)||{})[q.t], on=0, ge=0, y=k?Object.keys(k.olcu):[];
        y.forEach(function(z){var p=k.olcu[z][2]; if(p!==null){if(p>=67)on++;if(p<=33)ge++}});
        satir(d,q.t,String(q.name||"").slice(0,26),o.etiket,o.guclu?"up":"",[
          [(q.gn||q.g)+" · "+x.cur+n(q.close,2)],
          ["Stop "+n(q.stop_atr,2)+", %"+n(o.uzak,1)+" aşağıda"+(o.risk!==undefined?" · bir porsiyonun riski: portföyün %"+n(o.risk,2):"")],
          bk&&bk.yon?["Kâr tahmini "+({yukari:"yükseliyor",asagi:"düşüyor",karisik:"karışık",yatay:"değişmedi"})[bk.yon]+(k?" · sektörüne göre "+on+" ölçüde önde, "+ge+" ölçüde geride":"")]:null,
          o.uyari.length?["Dikkat: "+o.uyari.join(" · "),"warn"]:null])});
      if(R.aday.length>EN_COK)d.appendChild(el("div","sx-r2","Kalan "+(R.aday.length-EN_COK)+" hisse: "+R.aday.slice(EN_COK).map(function(o){return o.q.t}).join(", ")));
      d.appendChild(el("div","sx-note","Almadan önce tamamla: “Bunu … için alıyorum, … fiyatının altında kapanırsa çıkarım.” Tamamlayamıyorsan alma.")); box.appendChild(d)}
    if(R.elenen.length){
      var e=el("div","sx-card"), t=el("details","yn-e"); t.appendChild(el("summary","","Elenenler ve nedeni ("+R.elenen.length+")"));
      R.elenen.forEach(function(o){satir(t,o.q.t,o.q.gn||o.q.g,o.ele,"")}); e.appendChild(t); box.appendChild(e)}
    box.appendChild(el("div","sx-s","Fiyatlar son taramadan; stop, oynaklığa göre hesaplanan öneridir. Nakit yalnız Midas hesabının."+(bist?" BIST'te sektör yalnız uyarıdır.":"")));
  }
  window.YeniView={hesapla:hesapla,incele:incele,render:render,PORSIYON:PORSIYON};
})();
