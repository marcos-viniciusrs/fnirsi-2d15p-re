// Technical SVG overlay in the native coordinate system of frame_00569.
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
const dir='pcb_analysis/guia26/', frame=fs.readFileSync('repositories/frames/frame_00569.png').toString('base64')
const points=[],labels=[],pairs=[],C=['#25e8ff','#ffbd38','#f48bff','#a5ff6d','#f8fafc','#ff69ac','#ffca45','#52fbab']
function pad(g,id,x,y,c,txt,dx=0,dy=0){
 points.push({g,id,x:+x.toFixed(1),y:+y.toFixed(1),c,txt,dx,dy})
}
function row(g,p,a,b,n,c,dx,dy,start=1){
 for(let i=0;i<n;i++)pad(g,p+(i+start),a[0]+(b[0]-a[0])*i/(n-1),a[1]+(b[1]-a[1])*i/(n-1),c,i+start,dx,dy)
}
function tag(g,x,y,text,c=4){labels.push({g,x,y,text,c})}
function pair(g,x,y,u,v){pairs.push({g,x,y,u,v})}
const sides=[
 [[1673,701,1736,641],[1779,648,1841,706],[1776,806,1837,745],[1672,747,1736,805]],
 [[1664,1203,1724,1147],[1772,1146,1827,1206],[1762,1301,1822,1245],[1663,1246,1723,1302]]]
for(let i=0;i<2;i++){
 const g='U'+(i+4)
 sides[i].forEach(([x,y,X,Y],j)=>{
 const [dx,dy]=[[8,8],[-8,8],[-8,-8],[8,-8]][j]
 row(g,g+'-'+['NO','NE','SE','SO'][j],[x,y],[X,Y],12,0,dx,dy)
 })
}
function array(g,id,a,b,dx,dy){
 for(let i=0;i<8;i++){
 const t=(i+(i>3?.36:0))/7.36,x=a[0]+(b[0]-a[0])*t,y=a[1]+(b[1]-a[1])*t
 pad(g,id+'a'+(i+1),x,y,1,i+1,-dx*.63,-dy*.63)
 pad(g,id+'b'+(i+1),x+dx,y+dy,3,'')
 }
}
array('U4','R1',[1623,626],[1665,670],-12,12)
array('U4','R2',[1812,816],[1854,857],-12,12)
array('U5','R3',[1799,1152],[1857,1152],0,-16)
array('U5','R4',[1666,1282],[1666,1336],-16,0)
pair('U4',1702,673,1652,654);pair('U4',1808,776,1830,835)
pair('U5',1801,1176,1825,1153);pair('U5',1695,1274,1667,1307)
tag('U4',1756,725,'U4',0);tag('U5',1745,1224,'U5',0)
tag('U4',1607,603,'R1',1);tag('U4',1866,829,'R2',1)
tag('U5',1830,1106,'R3',1);tag('U5',1623,1310,'R4',1)
for(const [g,x,y] of [['595 E',979,1468],['595 D',1157,1443]]){
 for(let i=0;i<7;i++)pad('CTRL',g+' P'+(i+1),x+10*i,y,0,i+1,0,11)
 for (const i of [2,4,5])pad('CTRL',g+' P'+(16-i),x+10*i,y-89,2,16-i,0,-10)
 pad('CTRL',g+' P15',x+10,y-89,0,15,0,-10)
 tag('CTRL',x+35,y-44,g,0)
}
for(const [x,y,index] of [[2253,855,'E'],[2699,871,'D']]){
 for(let i=0;i<3;i++)pad('CTRL','4051 '+index+' S'+i,x+10.3*(5+i),y,1,'S'+i,0,-12)
 tag('CTRL',x+33,y+49,'4051 '+index,1)
}
for(const [x,y,id] of [[2110,765,'E'],[2580,768,'D']]){
 pad('NXA','NXA '+id+' P5',x,y,2,'5',0,-12)
 pad('NXA','NXA '+id+' P1',x-15,y+42,0,'1',0,11)
 pad('NXA','NXA '+id+' P3',x+14,y+42,0,'3',0,11)
 tag('NXA',x,y-33,'NXA '+id,2)
}
row('LCD','T',[1456,537],[1768,542],40,0,0,13)
tag('LCD',1610,476,'FPC • T1–T40',0)
row('MCU','U3-P',[889,1025],[700,1023],25,1,0,-11,26)
row('MCU','U3-P',[710,1256],[897,1258],25,1,0,11,76)
row('MCU','U3-P',[670,1048],[676,1230],25,1,-11,0,51)
row('MCU','U3-P',[929,1232],[925,1051],25,1,11,0,1)
for(const p of points)if(p.g=='MCU'){
 if([1,2,100].includes(p.txt))p.c=2
 if([53,68,69,70].includes(p.txt))p.c=0
 if([26,27].includes(p.txt))p.c=3
}
row('RAM','U2-P',[1261,669],[927,664],27,1,0,-13)
row('RAM','U2-P',[932,845],[1261,850],27,1,0,13,28)
for(const p of points)if(p.g=='RAM'&&[16,17,18,19,37,38].includes(p.txt))p.c=0
tag('RAM',1096,755,'U2 • SDRAM',1)
tag('MCU',796,1140,'U3 • 25/lado',1)
tag('BGA',1495,965,'U1 • BGA',4)
tag('BGA',1495,1003,'oculto',4)
pad('CAL','J105? superior',2890,505,2,'A',-14,0)
pad('CAL','J105? inferior',2889,631,2,'B',-14,0)
tag('CAL',2900,457,'J105?',2)
const routes=[['U3-P100',14,5,'Dados'],['U3-P1',11,6,'Clock'],['U3-P2',12,7,'Latch']]
for(const [id,p,c] of routes){
 for(const pt of points) if(pt.id===id||pt.g==='CTRL'&&pt.id.startsWith('595 ')&&pt.id.endsWith(' P'+p))pt.c=c
}
const views=[
 ['Placa inteira',0,0,3044,1616,'Selecione um detalhe. Os traços ligam grupos de teste, sem afirmar continuidade.'],
 ['U4 · ADC superior',1560,565,380,330,'Teste NO com R1a e SE com R2a. Confira os dois lados de cada rede. A/B e ordem dos bits em aberto.'],
 ['U5 · ADC inferior',1555,1080,390,295,'Teste NE com R3a e SO com R4a. Os números são índices visuais, sem pareamento automático.'],
 ['U3 → 595',848,1140,456,384,'Hipóteses • rosa P100 → 14, amarelo P1 → 11, verde P2 → 12. Verifique ambos os chips. Linhas de teste, sem rota física.'],
 ['Saídas 595',929,1310,345,205,'Ciano • saídas P1–7 e P15 de cada 595. Procure correspondência nos seis seletores laranja dos 4051.'],
 ['Controle e NXA',1890,675,965,346,'Laranja • 4051 S0/S1/S2. Rosa • saída candidata P5 do NXA. Ciano • entradas P1 e P3.'],
 ['NXA esquerdo',2000,701,231,161,'Se TLV3501 DBV, P1 é IN−, P3 é IN+ e P5 é OUT. Destino de P5 aberto.'],
 ['NXA direito',2470,701,231,161,'Verifique a orientação NXA. A função do CI na captura não foi demonstrada.'],
 ['TFT',1398,410,433,177,'T1–T40 da esquerda para a direita. Teste vias e passivos próximos. A numeração do fabricante está aberta.'],
 ['U3',579,950,435,368,'P1 junto ao ponto branco. P100, P1 e P2 • 595. Ciano • SPI. P26/27 • cristal. Funções candidatas VET7/6.'],
 ['U2 • SDRAM',844,590,512,331,'Ciano • P16–19 WE, CAS, RAS, CS e P37–38 CKE, CLK. Localize vias dos sinais. Controlador aberto.'],
 ['Gancho lateral',2775,377,269,355,'A e B são contatos candidatos do gancho. O destino B3 sob U1 não é visível. Procure uma via acessível.']]
function guideLinks(){
return routes.map(([id,p,c,name],i)=>{
 let a=points.find(pt=>pt.id===id)
 return ['E','D'].map((side,k)=>{
 let b=points.find(pt=>pt.id==='595 '+side+' P'+p)
 let d='M '+a.x+' '+a.y+' L '+(948+i*11)+' '+(1316-i*12)+' H '+b.x+' V '+(b.y-15)
 return '<path d="'+d+'" fill="none" stroke="#071423" stroke-width="3.5"/><path d="'+d+'" fill="none" stroke="'+C[c]+'" stroke-width="1.8" stroke-dasharray="4 2"/>'
 }).reverse().join('')
}).join('')
}
function body(detail){
 const sz=detail?12:22
 return pairs.map(({x,y,u,v})=>`<path d="M${x} ${y} L${u} ${v}" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="4 4"/>`).join('')+
 points.map(({g,id,x,y,c,txt,dx,dy},i)=>`<g data-i="${i}"><title>${id}</title><circle cx="${x}" cy="${y}" r="3.1" fill="#071423" fill-opacity=".44" stroke="#00111c" stroke-width="2.4"/><circle cx="${x}" cy="${y}" r="3" fill="none" stroke="${C[c]}" stroke-width="1.4"/>${txt!==''&&detail?`<text x="${x+dx}" y="${y+dy+2}" font-size="5.1" stroke="#081524" stroke-width="1.8" paint-order="stroke" fill="${C[c]}">${txt}</text>`:''}</g>`).join('')+
 labels.filter(l=>detail||!['R1','R2','R3','R4'].includes(l.text)).map(({x,y,text,c})=>{const w=sz*(text.length*.65+.7);return `<g><rect x="${x-w/2}" y="${y-sz*.75}" width="${w}" height="${sz*1.5}" rx="4" fill="#061524" opacity=".94"/><text x="${x}" y="${y+sz*.34}" fill="${C[c]}" font-size="${sz}">${text}</text></g>`}).join('')
}
const photo=`<image width="3044" height="1616" xlink:href="data:image/png;base64,${frame}"/>`
function svg(v,detail){
 const [title,x,y,w,h]=v
 return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="${x} ${y} ${w} ${h}" font-family="DejaVu Sans" font-weight="bold" text-anchor="middle">${photo}<g id="layer"><g id="links" style="display:${v===views[3]?'inline':'none'}">${guideLinks()}</g>${body(detail)}</g></svg>`
}
fs.writeFileSync(dir+'pontos.csv','grupo,id,x_px,y_px,cor,destino_medido,ohms,observacao\n'+points.map(p=>[p.g,p.id,p.x,p.y,C[p.c],'','',''].join(',')).join('\n')+'\n')
for(let i=0;i<views.length;i++){
 const src=svg(views[i],i>0)
 if(!i)fs.writeFileSync(dir+'placa.svg',src)
 execFileSync('rsvg-convert',['-w',i?'2100':'3044','-o',dir+i+'.png'],{input:src})
}
const pins=fs.readFileSync('reconstruction/mcu/u3_lqfp100.csv','utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(','))
const file=`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>2D15P • guia de continuidade</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#091421;color:#eef6fc;font:16px/1.45 system-ui}main{max-width:1550px;margin:auto;padding:16px}h1{font-size:24px;margin:0 0 8px}small{color:#b4c8db}nav{display:flex;flex-wrap:wrap;gap:5px;margin:12px 0}button{cursor:pointer;color:inherit;background:#19324a;border:1px solid #365475;border-radius:6px;padding:8px 11px;font-weight:600}button.active{background:#85ebfa;color:#102237}#viewport{overflow:auto;max-height:69vh;background:#030b13;border-radius:8px}svg{display:block;width:100%;max-height:68vh}g[data-i]{cursor:crosshair}g[data-i]:hover circle,g.selected circle{fill:white;stroke:#f43}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:18px;margin:12px 0}article{padding:16px;background:#11263a;border-radius:10px}b{color:#25e8ff}strong{color:#ffbd38}em{color:#f48bff;font-style:normal}#info{border-left:4px solid #25e8ff;padding-left:10px;font-weight:600;margin:10px 0}p{margin:6px 0}a{color:#a5ff6d}#spot{color:#a5ff6d}button:focus{outline:2px solid #fff}
</style><main><small>2D15P_MAIN_V1.0　 /　 FRAME 00569　 /　 FRENTE</small><h1>Guia de continuidade da placa principal</h1>
<nav id="tabs"></nav><div id="info"></div>
<div id="viewport">${svg(views[0],true)}</div>
<nav><button id="hide">Ocultar marcações</button><button id="zoom">Ampliar 2×</button><button id="reset">Ajustar</button><span id="spot">Selecione um terminal para consultar o identificador.</span></nav>
<section><article><b>01　ADC → redes de resistores</b><p>Comece em um terminal ciano. Teste os oito contatos <strong>laranja</strong> da rede vizinha. Depois meça até o lado verde e registre a resistência. Os traços brancos indicam grupos candidatos.</p>NO, NE, SE e SO designam os lados da foto. A contagem avança da esquerda para a direita em cada lado. R1–R4 são apelidos locais. Números iguais não indicam ligação.</article>
<article><em>02　U3 → 595 → 4051</em><p>Teste os pares candidatos nos dois 595. <span style="color:#ff69ac">P100 → P14 (dados)</span>, <span style="color:#ffca45">P1 → P11 (clock)</span>, <span style="color:#52fbab">P2 → P12 (latch)</span>. E e D significam esquerda e direita.</p><p>Depois compare <b>P1–7 e P15</b> de cada 595 com <strong>P11 / P10 / P9</strong> dos 4051 (S0 / S1 / S2). Pode haver componentes intermediários.</p></article>
<article><strong>03　Outras pendências</strong><p>U3 P53, 68, 69 e 70 são candidatos MOSI, MISO, CS e SCLK. P26/27 ficam próximos ao cristal. T1–T40 são índices visuais do flex.</p><p>O BGA de U1 esconde os contatos. Não presuma que P5 dos NXA ou J105 cheguem à FPGA. Registre somente pares medidos. Este guia não indica onde soldar jumpers.</p></article></section>
<small>Use a placa desligada e desconectada. As cores mudam de significado conforme o detalhe. As posições são estimadas na foto original. O mapa não confirma o modelo exato de U3.</small></main>
<script>
const views=${JSON.stringify(views)},points=${JSON.stringify(points)},pins=${JSON.stringify(pins)}
const el=id=>document.getElementById(id),svg=document.querySelector('svg'),layer=el('layer')
function fit(){svg.style.width='100%';svg.style.maxHeight='68vh';el('viewport').scrollTo(0,0)}
function choose(i){
 el('links').style.display=i===3?'inline':'none';let [name,x,y,w,h,note]=views[i];svg.setAttribute('viewBox',[x,y,w,h].join(' '));el('info').textContent=note
 document.querySelectorAll('#tabs button').forEach((b,j)=>b.classList.toggle('active',i===j))
 layer.querySelectorAll('g[data-i] text').forEach(t=>t.style.display=i?'':'none')
 fit()
}
views.forEach((v,i)=>{let b=document.createElement('button');b.textContent=v[0];b.onclick=()=>choose(i);el('tabs').append(b)})
el('hide').onclick=()=>{layer.style.display=layer.style.display?'':'none';el('hide').textContent=layer.style.display?'Mostrar marcações':'Ocultar marcações'}
el('zoom').onclick=()=>{svg.style.width='200%';svg.style.maxHeight='none'}
el('reset').onclick=fit
svg.addEventListener('click',e=>{
 let g=e.target.closest('g[data-i]');if(!g)return
 let p=points[g.dataset.i];document.querySelectorAll('.selected').forEach(a=>a.classList.remove('selected'));g.classList.add('selected')
 el('spot').textContent=p.id+'  •  ('+p.x+', '+p.y+') px'+(p.g=='MCU'?'  •  '+pins[p.txt-1].slice(2).filter(Boolean).join(' '):'')
})
choose(0)
</script></html>`
fs.writeFileSync(dir+'guia.html',file)
