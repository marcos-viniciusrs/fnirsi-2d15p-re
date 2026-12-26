from register29 import *
import pcbnew as p,re,subprocess
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from collections import Counter
board=p.LoadBoard(str(root/'kicad/2D15P_R29/2D15P_R29.kicad_pcb'))
images=[d for d in board.GetDrawings() if d.GetClass()=='PCB_REFERENCE_IMAGE']
assert len(images)==2 and {d.GetLayer() for d in images}=={p.User_1,p.User_2}
for im in images:
 bb=im.GetBoundingBox()
 assert abs(bb.GetWidth()/1e6-200)<.01 and abs(bb.GetHeight()/1e6-108)<.01
 assert abs(bb.GetCenter().x/1e6-148)<.01 and abs(bb.GetCenter().y/1e6-92)<.01
assert all(phrase in (root/'logs/29-parity.drc').read_text() for phrase in ['Found 0 DRC violations','Found 0 unconnected pads','Found 0 Footprint errors'])
errors=Counter(re.findall(r'^\[(\w+)\]',(root/'logs/29.erc').read_text(),re.M))
assert errors=={'pin_not_connected':735,'isolated_pin_label':16},errors
assert not len(board.GetTracks())
pads=list(board.GetPads());assert len(pads)==len(set(d.GetNetname() for d in pads))==751
def pos(d):return np.array([d.GetPosition().x,d.GetPosition().y])/1e6
for name,t in zip(names,target):
 d,=[d for d in pads if d.GetNetname()==name.replace('.','_')]
 assert d.IsOnLayer(p.F_Cu) and d.IsOnLayer(p.B_Cu) and d.GetAttribute()==p.PAD_ATTRIB_PTH
 assert np.linalg.norm(pos(d)-t)<.000002
print('KiCad 10 PASS: two registered photos, 13 PTH, 35 footprints, no parity conflicts. ERC',errors)
guide=list(csv.DictReader((out.parent/'guia26/pontos.csv').open()))
m=aligned(0,[[float(r['x_px']),float(r['y_px'])] for r in guide])
def ref(r):
 g=r['grupo'];name=r['id']
 if g=='CAL':return 'J105?'
 if g in ('U4','U5'):return g if not name.startswith('R') else 'RN'+str(2*int(name[1])-int(int(name[-1])<5))
 if g=='CTRL':return 'U'+str((101 if name.startswith('595') else 205)+int(' D ' in name))
 if g=='NXA':return 'U21'+('1' if ' E ' in name else '2')
 return {'LCD':'J4','RAM':'U2','MCU':'U3'}[g]
checked=[]
for label in sorted(set(map(ref,guide))):
 group=[i for i,r in enumerate(guide) if ref(r)==label]
 ds=[d for d in pads if d.GetParentFootprint().GetReference()==label and not d.GetNumber().startswith('MP')]
 if not ds:
    assert label=='J105?'
    for i in group:checked.append([guide[i]['id'],label,'',*np.round(m[i],4),'','',''])
    continue
 dist=cdist(m[group],[pos(d) for d in ds])
 rows,cols=linear_sum_assignment(dist)
 for i,j in zip(rows,cols):
    name=guide[group[i]]['id'];num=ds[j].GetNumber()
    if '-P' in name or ' P' in name:assert num==name.split('P')[-1],(name,num)
    if label=='J4':assert int(num)==41-int(name[1:])
    if ' S' in name:assert int(num)==11-int(name[-1])
    checked.append([name,label,num,*np.round(m[group[i]],4),*pos(ds[j]),round(dist[i,j],4)])
 print(label,len(rows),'max mm',round(dist[rows,cols].max(),3))
assert len(checked)==390
with (out/'guia_kicad.csv').open('w') as file:
 w=csv.writer(file);w.writerow('id ref pad foto_x foto_y pad_x pad_y delta_mm'.split());w.writerows(checked)
print('Guide vs physical islands: 388, two CAL without pad. Max distance',max(r[-1] for r in checked if r[-1]!=''))
for ref in ('U3','U4','U5'):
 a=np.array([r[3:7] for r in checked if r[1]==ref])
 errors=[]
 for side in np.array_split(a,4):
    v=side[-1,2:]-side[0,2:];v/=np.linalg.norm(v)
    errors.extend(abs((side[:,:2]-side[:,2:])@v))
 print(ref,'max along pad row',round(max(errors),4))
 assert max(errors)<.25
