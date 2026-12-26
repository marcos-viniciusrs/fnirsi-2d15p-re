"""Offline SVG coordinate viewer for the two registered rasters."""
from pathlib import Path
import csv,json
d=Path(__file__).resolve().parents[1]/'pcb_analysis/registro29'
def read(name):return list(csv.DictReader((d/(name+'.csv')).open()))
payload=dict(guide=read('guia_kicad'),pads=read('pendencias'),vias=read('candidatas'),traces=json.loads((d/'trechos.json').read_text()),control=read('controle'))
(d/'comparar.html').write_text('''<!doctype html><html lang="pt-BR"><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>2D15P · Comparador de faces</title>
<style>
*{box-sizing:border-box}body{background:#101824;color:#ebf2ff;font:15px system-ui;margin:2% auto;width:94%;max-width:1560px}
header,nav,footer,section{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:.8em 0}h1{font-size:1.5rem;margin:0 auto 0 0}small,footer{color:#b7c9de}a{color:#77dfec}
button,select{background:#21344a;color:inherit;border:1px solid #52677c;border-radius:6px;padding:.5em .8em;font:inherit;cursor:pointer}button:hover,button.active{color:#101824;background:#7be7da}
input{accent-color:#72dfdc;vertical-align:middle}input[type=range]{width:17vw}label{white-space:nowrap}svg{width:100%;height:58vh;display:block;background:#080e16;cursor:crosshair;border:1px solid #33465c;touch-action:none}output{font:14px monospace;color:#80eee4;margin-left:auto}b{color:#fed274}
</style>
<header><h1>2D15P &nbsp; / &nbsp; Frente e verso</h1><small>R29 • 00569 + 00811 espelhado • 20 px/mm</small><a href="controle.csv">Desvios</a><a href="mapa.pdf">Esquema</a><a href="rotas.csv">Rotas</a></header>
<nav><button onclick="go(0)">Placa</button><button onclick="go(1)">J2 SWD + J3 UART</button><button onclick="go(2)">J1 JTAG</button><select id="parts" aria-label="Componente"></select><select id="pins" aria-label="Pino"></select><output id="xy">Passe o cursor sobre a placa</output></nav>
<svg id="stage" xmlns="http://www.w3.org/2000/svg"><image href="F.png" width="4000" height="2160"/><image id="back" href="B.png" width="4000" height="2160" opacity=".5"/><g id="layers"/></svg>
<section><button onclick="mix(0)">Frente</button><input type=range id="alpha" aria-label="Opacidade do verso" oninput="mix(this.value)"><button onclick="mix(100)">Verso</button><button onclick="mix(50)">50 / 50</button>
<label><input type=checkbox id="marks" checked>Centros</label>
<label><input type=checkbox id="routes">Trechos</label><label><input type=checkbox id="vias">Vias possíveis</label>
<label><input type=checkbox id="padmap">Ilhas</label><label><input type=checkbox id="guide">Guia 26</label><label><input type=checkbox id="grid">Malha 2,54 mm</label></section>
<footer><span id="info"></span>Use a roda para ampliar e arraste para mover. Clique em uma ilha para consultar o terminal.</footer>
<footer>Os 13 centros foram ajustados à malha. Desvio máximo antes da correção local de 0,071 mm nos conectores. Máximo de 0,197 mm em três furos independentes. <b>Os trechos não comprovam continuidade.</b></footer>
<script>
const D='''+json.dumps(payload,ensure_ascii=False)+''';
const $=s=>document.getElementById(s),stage=$('stage'),parts=$('parts'),pins=$('pins');
let box,chosen=null,drag=null,mode=0;
const X=v=>(v-48)*20,Y=v=>(v-38)*20;
function mix(n){$('alpha').value=n;$('back').setAttribute('opacity',n/100)}
function show(){stage.setAttribute('viewBox',box.join(' '))}
function go(n){mode=n;box=[[0,0,4000,2160],[616,934,503,302],[1500,1480,435,250]][n];chosen=null;parts.value='';pins.innerHTML='';show();draw()}
function draw(){
 let s='',r=(x,y,a,c,w=1.6)=>s+='<circle cx="'+x+'" cy="'+y+'" r="'+a+'" stroke="'+c+'" stroke-width="'+w+'" fill="none"/>';
 if($('grid').checked){let p=D.control[mode==2?7:0];for(let i=-90;i<90;i++){let x=X(p.front_mm_x)+i*50.8,y=Y(p.front_mm_y)+i*50.8;s+='<path d="M'+x+' 0V2160 M0 '+y+'H4000" stroke="#91d8ff" opacity=".45" fill="none"/>'}}
 if($('routes').checked)for(let [f,pts] of D.traces)s+='<polyline points="'+pts.map(([x,y])=>X(x)+','+Y(y)).join(' ')+'" fill="none" stroke="'+(f=='F'?'#ffcb57':'#63ecee')+'" stroke-width="2"/>';
 if($('vias').checked)for(let p of D.vias)r(X(p.x),Y(p.y),5,'#a0ff77');
 if($("guide").checked)for(let p of D.guide)r(X(p.foto_x),Y(p.foto_y),3,"#ffffff");
 if($('padmap').checked)for(let p of D.pads)r(X(p.x_mm),Y(p.y_mm),4,'#ff9fea');
 if($('marks').checked)for(let [i,p] of D.control.entries()){
 let x=X(p.front_mm_x),y=Y(p.front_mm_y),c=['#ffcb57','#82f7df','#c2d4ec','#ff75af','#78ddff','#cd9eff','#c2d4ec','#ffcb57','#7bf6ad','#7fd8ff','#ff75af','#be9fff','#c2d4ec'][i];
 if(i>=13){r(x,y,17,'#ffcb57',2);r(X(p.back_mm_x),Y(p.back_mm_y),17,'#65f7ff',2);continue}
 r(x,y,19,c,2.2);r(x,y,2,c,1.2);
 s+='<text x="'+x+'" y="'+(y+(i<4?-27:38))+'" text-anchor="middle" font-family="monospace" font-weight="bold" font-size="14" paint-order="stroke" stroke="#091322" stroke-width="4" fill="'+c+'">'+p.id.split('.')[1]+'</text>'}
 let hit=chosen&&D.guide.find(g=>g.ref==chosen.ref&&g.pad==chosen.terminal);if(chosen)r(X(chosen.x_mm),Y(chosen.y_mm),13,'#ff4646',3);
 $('layers').innerHTML=s;
 $('info').textContent=chosen?chosen.ref+' · '+chosen.terminal+'   '+chosen.rede+'   ('+Number(chosen.x_mm).toFixed(3)+', '+Number(chosen.y_mm).toFixed(3)+' mm)'+(hit?' · Guia '+hit.id:''):'Amarelo nas trilhas da frente e ciano no verso.';
}
for(let t of document.querySelectorAll('input[type=checkbox]'))t.onchange=draw;
parts.add(new Option('Componente',''));for(let ref of [...new Set(D.pads.map(p=>p.ref))].sort((a,b)=>a.localeCompare(b,'pt',{numeric:true})))parts.add(new Option(ref,ref))
function select(ref,num){
 if(!ref)return go(0);parts.value=ref;let a=D.pads.filter(p=>p.ref==ref).sort((a,b)=>a.terminal.localeCompare(b.terminal,'pt',{numeric:true}));
 pins.innerHTML='';for(let p of a)pins.add(new Option(p.terminal,p.terminal));pins.value=num||a[0].terminal;
 chosen=a.find(p=>p.terminal==pins.value);let x=X(chosen.x_mm),y=Y(chosen.y_mm);mode=ref=='J1'?2:1;
 box=[x-295,y-180,590,360];show();draw()
}
parts.onchange=()=>select(parts.value);pins.onchange=()=>select(parts.value,pins.value);
function point(e){return new DOMPoint(e.clientX,e.clientY).matrixTransform(stage.getScreenCTM().inverse())}
stage.onwheel=e=>{e.preventDefault();let {x,y}=point(e),q=e.deltaY>0?1.2:1/1.2;if(box[2]*q<75||box[2]*q>5000)return;box=[x+(box[0]-x)*q,y+(box[1]-y)*q,box[2]*q,box[3]*q];show()};
stage.onpointerdown=e=>{stage.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,...box]};
stage.onpointermove=e=>{let p=point(e);$('xy').textContent=(48+p.x/20).toFixed(2)+' × '+(38+p.y/20).toFixed(2)+' mm';if(drag){let z=stage.getScreenCTM().a;box[0]=drag[2]-(e.clientX-drag[0])/z;box[1]=drag[3]-(e.clientY-drag[1])/z;show()}};
stage.onpointerup=e=>{if(drag&&Math.hypot(e.clientX-drag[0],e.clientY-drag[1])<4){let p=point(e),d=17,b;for(let a of D.pads){let l=Math.hypot(p.x-X(a.x_mm),p.y-Y(a.y_mm));if(l<d){d=l;b=a}}if(b)select(b.ref,b.terminal)}drag=null};
stage.onpointercancel=()=>drag=null;go(Number(location.hash.slice(1))||0)
</script></html>''')
import subprocess
subprocess.run(['node','--check'],input=(d/'comparar.html').read_text().split('<script>')[1].split('</script>')[0],text=True,check=True)
