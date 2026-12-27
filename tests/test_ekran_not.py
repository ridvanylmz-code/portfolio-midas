"""docs/*.js: tanımsız değişken yayına çıkmasın (27.12.2026: sector.js'te BENCH yazım hatası sekmeyi bozmuştu)."""
import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
KOD = r"""
var fs=require('fs');function E(){this.style={};this.children=this.childNodes=[];this.classList={add:function(){},toggle:function(){},remove:function(){},contains:function(){return false}};this.textContent='';}
E.prototype.appendChild=function(x){this.children.push(x);this.firstChild=this.firstChild||x;this.lastChild=x;return x};E.prototype.setAttribute=function(){};E.prototype.addEventListener=function(){};E.prototype.insertBefore=E.prototype.appendChild;
E.prototype.querySelector=function(){return null};
var doc={createElement:function(){return new E()},createElementNS:function(){return new E()},createTextNode:function(){return new E()},getElementById:function(){return null},head:new E(),body:new E()};
global.window=global;global.document=doc;global.localStorage={getItem:function(){return null},setItem:function(){}};
require(process.argv[1]);
var g={sym:'XLK',name:'Teknoloji',kind:'sektör',rs:{score:1,w:1,m1:1,m3:1,m6:1},trend:{points:5,label:'Yükseliş',checks:[]},quadrant:'Lider',verdict:'Ol',close:1};
var M={updated:'2026-12-27T00:00:00Z',groups:[g,Object.assign({},g,{sym:'SMH',kind:'tema'})],stocks:{},picks:{},benchmarks:{SPY:{name:'S',close:1,perf:{},trend:g.trend},XU100:{name:'X',close:1,perf:{},trend:g.trend}},
 regime:{label:'Nötr',cash_target:[20,40],cash_hedef:30,score:4,max:7,checks:[],kural:{kod:'nötr',ad:'Nötr',hedef:30}}};
function txt(e){return (e.textContent||'')+' '+(e.children||[]).map(txt).join(' ')}
['SPY','XU100'].forEach(function(b){['rejim','sira'].forEach(function(v){SectorView.render(new E(),{M:M,N:{},P:null,Q:{quotes:{}},A:null,hide:false,bench:b,cur:'$',view:v})});var x=new E();SectorView.render(x,{M:M,N:{},P:{portfolio:{},cash:1,watchlist:[]},Q:{quotes:{}},A:null,hide:false,bench:b,cur:'$',view:'sektor'});console.log(txt(x).indexOf(b==='SPY'?'1999–2026':'2008–2026')>0)});
"""


@pytest.mark.skipif(NODE is None, reason="node yok")
def test_sektor_ekrani_iki_piyasada_cizilir():
    r = subprocess.run([NODE, "-e", KOD, str(Path(__file__).resolve().parent.parent / "docs" / "sector.js")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-800:]
    assert r.stdout.split() == ["true", "true"]
