"""Re-test original pairs without assigning continuity from proximity."""
from register29 import *
from pcb_extract_overlays import detect_vias,RECT,OVL
from scipy.spatial import cKDTree
from PIL import Image
import ast
src=ast.parse((root/'tools/pcb_extract_overlays.py').read_text())
groups=sorted((x.lineno,ast.literal_eval(ast.Tuple(elts=x.args))) for x in ast.walk(src) if isinstance(x,ast.Call) and getattr(x.func,'id','')=='make_bundle')
reasons=['ADC via RN1/2, ordem e canal pendentes']*2+['ADC via RN3/4, ordem e canal pendentes']*2+['DAC lógico, terminais da escada pendentes','nó da soma não identificado','saída e BNC sem continuidade','40 contatos, ordem RGB pendente','Y1 deslocado, série a medir','retirada associação SDRAM externa a U3','Y2 sem confirmação dos terminais','SPI flash sem mapa físico']+['BNC e relé sem continuidade','atenuador incompleto','ordem do mux e amplificador pendente','canal físico do ADC em aberto']*2+['SPI lógico sem ligação física','RGB inferido sem pinagem','cascata e saídas a medir','JTAG com seis ilhas, destino sob BGA']
with (out/'rotas.csv').open('w') as file:
 w=csv.writer(file);w.writerow('linha grupo indice status_antigo x0 y0 x1 y1 decisao motivo'.split());count=0
 for (line,(a,c,n,s,k,t)),r in zip(groups,reasons,strict=True):
    delta=np.subtract(c,a);normal=np.array([-delta[1],delta[0]])/np.linalg.norm(delta)
    for i in range(n):
        offset=(i-(n-1)/2)*s*normal
        w.writerow([line,t,i+1,k,*np.round(a+offset,4),*np.round(c+offset,4),'retirar reta sintética',r]);count+=1
print(len(groups),'groups',count,'lines')
prev=json.loads((RECT/'transforms.json').read_text())
orig=[];new=[]
for j,(fname,key) in enumerate(zip(['pcb_front_rectified','pcb_back_rectified_mirrored'],['front_00569','back_00811_mirrored'])):
 x=np.array(detect_vias(Image.open(RECT/(fname+'.png')).convert('RGB')))[:,:2]
 orig.append(x);new.append(aligned(j,project(np.linalg.inv(prev[key]['H_px_to_mm']),x)))
old=np.loadtxt(OVL/'vias_matched.csv',delimiter=',',skiprows=1)
d,ix=cKDTree(orig[1]).query(orig[0]);used=set();pairs=[]
for i,(v,j) in enumerate(zip(d,ix)):
 if v<1.25 and j not in used:
    used.add(j);pairs.append((i,j))
assert len(old)==len(pairs)
for (i,j),v in zip(pairs,old):
 assert np.linalg.norm((orig[0][i]+orig[1][j])/2-v[:2])<.008
dist,idx=cKDTree(new[1]).query(new[0]);rev=cKDTree(new[0]).query(new[1])[1]
photos=[np.asarray(Image.open(out/(x+'.png')).convert('L'),float) for x in 'FB']
dy,dx=np.mgrid[-9:10,-9:10];rad=np.hypot(dx,dy)
def score(j,xy):
 x,y=np.rint((xy-[48,38])*20).astype(int)
 a=photos[j][y-9:y+10,x-9:x+10]
 return round(float(np.percentile(a[rad<=4],85)-np.percentile(a[rad>=7],80)),1)
def check(i,j):
 return idx[i]==j and rev[j]==i and dist[i]<=.18 and min(score(0,new[0][i]),score(1,new[1][j]))>=25
with (out/'pares.csv').open('w') as file:
 w=csv.writer(file);w.writerow('id x_ant y_ant erro_ant xf yf xb yb erro_mm mantido'.split());keep=0
 for n,((i,j),v) in enumerate(zip(pairs,old)):
    ok=int(check(i,j));keep+=ok
    w.writerow([n+1,*v,*np.round([*new[0][i],*new[1][j],np.linalg.norm(new[0][i]-new[1][j])],4),ok])
with (out/'candidatas.csv').open('w') as file:
 w=csv.writer(file);w.writerow('x y erro_mm contraste_F contraste_B'.split());total=0
 for i,j in enumerate(idx):
    if check(i,j):
        w.writerow([*np.round((new[0][i]+new[1][j])/2,4),round(dist[i],4),score(0,new[0][i]),score(1,new[1][j])]);total+=1
print('old',len(old),'retained',keep,'new total',total)
# Visible fragments only, pixel polylines relative to detail windows of rectified photos
paths=[]
def trace(face,origin,*pts):
 paths.append([face,((np.array(pts)+origin)/20+[48,38]).round(3).tolist()])
def rear(*pts):trace('B',[570,780],*pts)
rear((218,333),(218,435))
rear((268,333),(268,448))
rear((217,282),(217,250),(248,218),(354,218))
rear((309,214),(309,135),(385,59))
rear((372,310),(392,310),(424,278),(424,172))
rear((387,354),(387,336),(414,310),(510,310))
rear((282,401),(296,387),(367,387))
rear((282,416),(331,416))
rear((192,415),(192,306),(201,297))
rear((184,431),(184,231),(171,220),(150,220))
for pts in [
 [(88,313),(288,313),(365,236)],[(85,320),(296,320),(376,240)],[(85,327),(319,327),(390,256)],[(84,334),(339,334),(406,267)],[(85,341),(365,341),(418,288)],[(85,348),(382,348),(434,296)],[(91,355),(405,355),(449,311)],[(90,362),(428,362),(464,326)]]:
 trace('F',[1330,1010],*pts)
for pts in [[(102,292),(238,156),(238,23)],[(104,302),(247,159),(247,27)],[(109,309),(255,163),(255,25)],[(115,315),(266,164)],[(123,320),(276,167)]]:
 trace('B',[1320,1260],*pts)
for pts in [[(142,84),(368,84)],[(29,100),(348,100),(355,94),(447,94)],[(82,108),(540,106)],[(81,116),(512,115)],[(83,132),(298,132)],[(268,161),(482,159),(490,154)],[(12,175),(320,173)],[(3,192),(322,190),(476,188),(491,174)],[(96,252),(113,235),(141,235)]]:
 trace('F',[620,764],*pts)
(out/'trechos.json').write_text(json.dumps(paths,indent=1))
print(len(paths),'fragments')
