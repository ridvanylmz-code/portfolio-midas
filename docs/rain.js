/* Matrix yağmuru (defter, mini uygulamalar, Bugün). Tek tuval, tek döngü.
   Rain.intro(opts) -> done(): done çağrılınca en az minMs dolana dek güçlü kalır, sonra bgOpacity'ye söner.
   Sönünce keep:true ise düşük hızda arka planda sürer, değilse durur. Rain.setKeep(bool[,opacity]) çalışırken açar/kapatır. */
(function(){
  var DEF={minMs:1600,opacity:.55,bgOpacity:.07,keep:false,z:0,
    glyphs:"0123456789$₺%▲▼+-.XU100SPXMIDASIBKRINFOUSDTRY",color:"#1f9e5a",hi:"#c8ffe0"};
  var FS=14,FAST=70,SLOW=140,FADE=1200;
  var O=null,c=null,x=null,cols=0,drops=[],glyph=[],timer=0,fadeT=0,t0=0,phase="off";  /* off | strong | fade | bg */
  function reduced(){try{return matchMedia("(prefers-reduced-motion: reduce)").matches}catch(e){return false}}
  function ensure(){
    if(!c){
      c=document.getElementById("rain");
      if(!c){c=document.createElement("canvas");c.id="rain";document.body.appendChild(c)}
      c.setAttribute("aria-hidden","true");x=c.getContext("2d");
    }
    c.style.cssText="position:fixed;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:"+O.z+";opacity:0";
    size();
  }
  function size(){
    if(!c)return;
    c.width=innerWidth;c.height=innerHeight;cols=Math.ceil(c.width/FS);drops=[];
    for(var i=0;i<cols;i++)drops[i]=(Math.random()*.6-.1)*c.height/FS;   /* ilk karede yağmur ekrana yayılmış başlar */
  }
  function draw(){
    x.fillStyle="rgba(4,7,5,.18)";x.fillRect(0,0,c.width,c.height);
    x.font=FS+"px ui-monospace,Menlo,monospace";
    for(var i=0;i<cols;i++){
      x.fillStyle=Math.random()<.04?O.hi:O.color;
      x.fillText(glyph[(Math.random()*glyph.length)|0],i*FS,drops[i]*FS);
      if(drops[i]*FS>c.height&&Math.random()>.975)drops[i]=0;
      drops[i]++;
    }
  }
  function tick(){
    timer=0;
    if(phase==="off"||document.hidden)return;   /* gizliyken döngü durur; visibilitychange yeniden başlatır */
    draw();
    timer=setTimeout(tick,phase==="bg"?SLOW:FAST);
  }
  function go(){if(!timer&&phase!=="off"&&!document.hidden)tick()}
  function stop(){phase="off";clearTimeout(timer);timer=0;clearTimeout(fadeT);if(c)c.style.opacity=0}
  function fade(){
    if(phase!=="strong")return;
    phase="fade";c.style.transition="opacity "+FADE+"ms";c.style.opacity=O.keep?O.bgOpacity:0;
    fadeT=setTimeout(function(){if(O.keep)phase="bg";else stop()},FADE+50);
  }
  document.addEventListener("visibilitychange",go);
  addEventListener("resize",size);

  window.Rain={
    intro:function(opts){
      var k;O={};opts=opts||{};for(k in DEF)O[k]=opts[k]!==undefined?opts[k]:DEF[k];
      if(reduced()){phase="off";return function(){}}
      stop();glyph=O.glyphs.split("");ensure();
      c.style.transition="none";c.style.opacity=O.opacity;t0=Date.now();phase="strong";go();
      var called=false;
      return function(){
        if(called)return;called=true;
        var w=O.minMs-(Date.now()-t0);
        if(w>0)fadeT=setTimeout(fade,w);else fade();
      };
    },
    setKeep:function(on,bg){
      if(reduced())return;
      if(!O){O={};for(var k in DEF)O[k]=DEF[k];glyph=O.glyphs.split("")}
      O.keep=!!on;if(bg!==undefined)O.bgOpacity=bg;
      if(phase==="strong")return;                    /* giriş sürüyor: sönünce keep uygulanır */
      if(phase==="fade")clearTimeout(fadeT);
      if(on){
        if(phase==="off"){ensure();phase="bg";c.style.transition="none";c.style.opacity=O.bgOpacity;go()}
        else{phase="bg";c.style.transition="opacity "+FADE+"ms";c.style.opacity=O.bgOpacity;go()}
      }else if(phase!=="off"){
        phase="fade";c.style.transition="opacity "+FADE+"ms";c.style.opacity=0;
        fadeT=setTimeout(stop,FADE+50);
      }
    }
  };
})();
