"""Photo survey for KiCad 10. Run after register29 and routes29."""
from register29 import *
import pcbnew as p,base64,uuid,sys
tag='2D15P_R29'
folder=root/'kicad'/tag
folder.mkdir(exist_ok=True)
if list(folder.glob('*.lck')): raise SystemExit('Projeto R29 aberto')
path=folder/tag
lib=folder/'FNIRSI.pretty';lib.mkdir(exist_ok=True)
(folder/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "FNIRSI")(type "KiCad")(uri "${KIPRJMOD}/FNIRSI.pretty")(options "")(descr "Levantamento 2D15P")))\n')
old=root/'kicad/FNIRSI_2D15P/FNIRSI_2D15P'
pro=json.loads(old.with_suffix('.kicad_pro').read_text().replace('FNIRSI_2D15P',tag).replace('00000000-0000-0000-0000-000000000000',str(uuid.uuid5(uuid.NAMESPACE_URL,'2D15P_R29/root'))))
pro['meta']['filename']=tag+'.kicad_pro'
path.with_suffix('.kicad_pro').write_text(json.dumps(pro,indent=2))
prl=json.loads(old.with_suffix('.kicad_prl').read_text())
prl['meta']['filename']=tag+'.kicad_prl'
prl['board']['visible_layers']='ffffffff_ffffffff_fffff17f_ffffffff'
prl['board']['active_layer']=0
path.with_suffix('.kicad_prl').write_text(json.dumps(prl,indent=2))
board=p.BOARD();board.SetUserDefinedLayerCount(6)
for i,s in enumerate(['Foto.Frente','Foto.Verso','Vias.Possiveis','Trechos.Frente','Trechos.Verso','Mecanica']):
 board.SetLayerName(p.User_1+i*2,s)
def xy(x,y):return p.VECTOR2I(round(x*1e6),round(y*1e6))
def draw(layer,a,c,width=.1,circle=False):
 d=p.PCB_SHAPE(board);d.SetShape(p.SHAPE_T_CIRCLE if circle else p.SHAPE_T_SEGMENT)
 d.SetLayer(layer);d.SetStart(xy(*a));d.SetEnd(xy(*c));d.SetWidth(p.FromMM(width));board.Add(d)
def rect(layer,x,y,w,h):
 corners=[(x+i*w/2,y+j*h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
 for v,u in zip(corners,corners[1:]):draw(layer,v,u,.14)
def label(msg,x,y,h=.8,layer=p.F_SilkS):
 t=p.PCB_TEXT(board);t.SetLayer(layer);t.SetText(msg);t.SetTextSize(xy(h*.87,h));t.SetTextThickness(p.FromMM(h*.16));t.SetPosition(xy(x,y))
 if layer in (p.B_Fab,p.B_SilkS):t.SetMirrored(True)
 board.Add(t)
outline=[(46,37),(379,37),(379,116),(861,116),(861,77),(967,77),(967,157),(990,157),(990,198),(968,198),(968,285),(999,320),(999,378),(1012,401),(1012,486),(979,486),(979,546),(545,546),(545,521)]
outline += [(530+15*np.cos(t),521-15*np.sin(t)) for t in np.linspace(.15,np.pi,22)]
outline += [(515,546),(180,546),(156,537),(126,537),(126,526),(104,526),(69,484),(69,346),(48,346),(48,199),(32,199),(32,119),(46,119)]
outline=(np.array(outline)/5.2+[48,38]).round(3)
for a,c in zip(outline,np.roll(outline,-1,axis=0)):draw(p.Edge_Cuts,a,c,.05)
for n,(x,y) in zip(names[13:],aligned(0,f)[13:]):
 r={'N':1.45,'MID':1.4,'NE_2':1.2,'SW_2':.7,'NE_1':.7,'REF1':1,'REF2':1}.get(n,1.3)
 draw(p.User_6,(x,y),(x+r,y),.13,True)
for x,y,*_ in np.loadtxt(out/'candidatas.csv',delimiter=',',skiprows=1):
 draw(p.User_3,(x,y),(x+.22,y),.065,True)
for face,pts in json.loads((out/'trechos.json').read_text()):
 for a,c in zip(pts,pts[1:]):draw(p.User_4 if face=='F' else p.User_5,a,c,.105)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'2D15P_R29/'+s))
parts={}
def local(name,pads):
 mod=p.FOOTPRINT(board);mod.SetFPID(p.LIB_ID('FNIRSI',name));mod.SetValue(name);mod.SetReference('REF**')
 mod.SetAttributes(p.FP_THROUGH_HOLE)
 for num,x,y,diam,drill in pads:
    d=p.PAD(mod);d.SetNumber(str(num));d.SetShape(p.PAD_SHAPE_RECT if num==1 and name.startswith('Debug') else p.PAD_SHAPE_CIRCLE)
    d.SetAttribute(p.PAD_ATTRIB_PTH);d.SetLayerSet(p.PAD.PTHMask());d.SetSize(xy(diam,diam));d.SetDrillSize(xy(drill,drill));d.SetPosition(xy(x,y));mod.Add(d)
 p.GetPluginForPath("/usr/share/kicad/footprints/Package_SO.pretty").FootprintSave(str(lib),mod)
 return 'FNIRSI:'+name
def put(ref,value,which,x,y,angle=0,back=False,pins=None):
 nick,name=which.split(':');where=lib if nick=='FNIRSI' else Path('/usr/share/kicad/footprints')/(nick+'.pretty')
 fp=p.FootprintLoad(str(where),name)
 assert fp,which
 fp.SetFPID(p.LIB_ID(nick,name));fp.SetReference(ref);fp.SetValue(value);fp.SetPath(p.KIID_PATH('/'+uid('root')+'/'+uid(ref)))
 fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
 fp.SetPosition(xy(x,y));fp.SetOrientationDegrees(angle)
 board.Add(fp)
 if back:fp.Flip(fp.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
 for num,net in (pins or {}).items():
    item=p.NETINFO_ITEM(board,net);board.Add(item);fp.FindPadByNumber(str(num)).SetNet(item)
 parts[ref]=dict(value=value,fp=which,x=round(x,4),y=round(y,4),side='B' if back else 'F',angle=angle,pads=list(dict.fromkeys(q.GetNumber() for q in fp.Pads() if q.GetNumber())),nets=pins or {},uuid=uid(ref))
 return fp
for ref,key,idx,step,offset_y in [('J2','SWD',[0,1,2,3],1,-1.66),('J3','UART',[6,5,4],-1,1.65),('J1','JTAG',list(range(12,6,-1)),-1,1.7)]:
 which=local('Debug_'+key,[(i+1,i*2.54*step,0,1.76,1) for i in range(len(idx))])
 fp=put(ref,key,which,*target[idx[0]],pins={str(i+1):names[n].replace('.','_') for i,n in enumerate(idx)})
 for i,n in enumerate(idx):
    x,y=target[n];label(names[n].split('.')[1],x,y+offset_y,.81)
    assert (fp.FindPadByNumber(str(i+1)).GetPosition()-xy(x,y)).EuclideanNorm()<2
 label(ref+' '+key,max(target[idx,0])+4.25,y,.81)
which=local('BNC_5P_est',[(1,0,0,2,1)]+[(i+2,x,y,2.95,1.65) for i,(x,y) in enumerate([(-3.25,-3.25),(3.25,-3.25),(3.25,3.25),(-3.25,3.25)])])
for i,x in enumerate([163.25,189.3,215.65]):
 put('J'+str(107+i),['DDS','CH1','CH2'][i],which,x,129.9,back=True)
 rect(p.B_SilkS,x,129.9,12.5,12.5);label(['J107  DDS','J108  CH1','J109  CH2'][i],x,138,1,p.B_SilkS)
q='Package_QFP:LQFP-';so='Package_SO:';sot='Package_TO_SOT_SMD:SOT-23-6'
for ref,val,foot,x,y,a,h in [
 ('U1','EG4S20BG256','Package_BGA:BGA-256_17.0x17.0mm_Layout16x16_P1.0mm_Ball0.5mm_Pad0.4mm_NSMD',143.78,98.84,-135,1.6),
 ('U2','W9864G6KH-6',so+'TSOP-II-54_22.2x10.16mm_P0.8mm',118.34,85.59,-90,1.4),
 ('U3','Synwit VET? ',q+'100_14x14mm_P0.5mm',99.40,110.83,180,1.5),
 ('U4','ADC A',q+'48_7x7mm_P0.5mm',159.76,82.76,45,1),
 ('U5','ADC B',q+'48_7x7mm_P0.5mm',160.41,115.55,-45,1),
 ('U6','W25Q128',so+'SOIC-8_5.3x5.3mm_P1.27mm',86.25,126.9,-90,.86),
 ('Y1','25 MHz','Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',126.35,96.91,0,0),
 ('Y2','12 MHz','Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',105.25,96.8,0,0),
 ('U211','NXA',sot,182.27,86.22,90,0),('U212','NXA',sot,212.03,85.8,90,0),
 ('U213','LDHNA',sot,98.15,129.8,0,0)]:
 put(ref,val.strip(),foot,x,y,a)
 if h:label(ref,x,y,h,p.F_Fab if ref=="U1" else p.F_SilkS)
put('R101','22R','Resistor_SMD:R_0603_1608Metric',130.05,96.2)
for n,x,y in [(101,113.04,129.87),(102,124.68,127.96),(205,193.99,93.54),(206,222.46,94.03)]:
 put('U'+str(n),'74HC595' if n<200 else '74HC4051',so+'TSSOP-16_4.4x5mm_P0.65mm',x,y,90);label('U'+str(n),x,y,.81)
for ref,m,x,y in [('J4',40,150.34,71.36),('J104',6,131.2,72.05)]:
 # Each mechanical tab is independent until a measurement shows otherwise.
 base=f'Hirose_FH12-{m}S-0.5SH_1x{m:02}-1MP_P0.50mm_Horizontal'
 raw=(Path('/usr/share/kicad/footprints/Connector_FFC-FPC.pretty')/(base+'.kicad_mod')).read_text()
 assert raw.count('(pad "MP"')==2
 variant=f'FPC_{m}_MP12'
 raw=raw.replace(base,variant,1).replace('(pad "MP"','(pad "MP1"',1).replace('(pad "MP"','(pad "MP2"',1)
 (lib/(variant+'.kicad_mod')).write_text(raw)
 put(ref,'TFT' if m==40 else 'FPC6','FNIRSI:'+variant,x,y-1.85,180)
 label(ref,x,y-2,.8)
def survey_smd(name,pads,w,h):
 content=f'(footprint "{name}" (version 20240108) (generator pcbnew) (layer "F.Cu") (attr smd) (fp_rect (start {-w} {-h}) (end {w} {h}) (stroke (width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
 for k,x,y,a,b in pads:
    shape='circle' if a==b else 'rect'
    layers='"F.Cu" "F.Mask"' if len(pads)==1 else '"F.Cu" "F.Mask" "F.Paste"'
    content+=f'(pad "{k}" smd {shape} (at {x} {y}) (size {a} {b})(layers {layers}))'
 (lib/(name+'.kicad_mod')).write_text(content+')')
 return 'FNIRSI:'+name
array=survey_smd('Array_4x0402',[(k+1 if side==-1 else 8-k,side*.51,(k-1.5)*.5,.48,.34) for side in [-1,1] for k in range(4)],.82,1.01)
tp=survey_smd('Test_D1',[(1,0,0,1,1)],.6,.6)
points=list(csv.DictReader((out.parent/'guia26/pontos.csv').open()))
for i,ang in enumerate([45,45,90,0],1):
 group=[r for r in points if r['id'].startswith('R'+str(i)) and r['grupo'] in ('U4','U5')]
 for j in range(2):
    pts=aligned(0,np.array([[r['x_px'],r['y_px']] for r in group[8*j:8*j+8]],float))
    put('RN'+str(i*2-1+j),'4R',array,*pts.mean(axis=0),ang)
for i,(s,x,y) in enumerate([('+5V',166.05,61.6),('-5V',172.67,66.95),('REF',174.0,68.0)],1):
 put('TP'+str(i),s,tp,x,y,pins={'1':'TP_'+s})
for i,(x,y) in enumerate([(105,71),(181,71),(105,132),(181,132),(105,194),(181,194),(269,194),(176,251),(269,251),(181,307),(269,307),(261,389)],1):
 x=x/5.2+48;y=y/5.2+38;rect(p.B_Fab,x,y,4.3,5);label('S'+str(i),x,y,.78,p.B_Fab)
for i,(x,y) in enumerate([(263,97),(119,469),(342,481),(461,481)],1):
 x=x/5.2+48;y=y/5.2+38;rect(p.B_Fab,x,y,12,12);label('ENC'+str(i),x,y,1.2,p.B_Fab)
for i,x in enumerate([185.65,215.45]):
 rect(p.F_Fab,x,118,11,8.2);label('K20'+str(1+i),x,118,1,p.F_Fab)
 rect(p.F_SilkS,184.65+29.8*i,108.1,29.6,55.4)
 label("AFE  "+str(i+1),184.65+i*29.8,82.25,1)
 label("K20"+str(i+1)+"    HFD4",x,118,1)
label("U1    EG4S20",143.9,84.1,1.05)
label("SWD    +    UART",90,86,1)
label("U3    LQFP100",99,121,1)
for i,x in enumerate([163.25,189.3,215.65]):label(["DDS","IN 1","IN 2"][i],x,138,1.4)
for y in (67.75,74.75):draw(p.User_6,(229.35,y),(230.25,y),.15,True)
label('J105 ?',230,71,1,p.User_6)
label('2D15P   /   MAIN     R29',79.8,77,1.14)
label('LEVANTAMENTO    /    SEM VALIDACAO ELETRICA',148,34,1.2,p.Dwgs_User)
(out/'componentes.json').write_text(json.dumps(dict(root=uid('root'),parts=parts),indent=2))
# Read the native netlist. Singletons stay unresolved without adding any copper.
import subprocess,xml.etree.ElementTree as ET
subprocess.run([sys.executable,str(root/'tools/schema29.py')],check=True)
for typ,which in [('sym',folder/'FNIRSI.kicad_sym'),('sch',path.with_suffix('.kicad_sch'))]:
 subprocess.run(['kicad-cli',typ,'upgrade','--force',str(which)],check=True)
xml=out/'terminais.xml'
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(path.with_suffix('.kicad_sch'))],check=True)
with (out/'pendencias.csv').open('w') as file:
 w=csv.writer(file);w.writerow('ref terminal funcao rede x_mm y_mm destino_medido ohms'.split())
 for node in ET.parse(xml).findall('nets/net'):
    name=node.get('name')
    assert len(node.findall('node'))==1
    t=node.find('node');ref=t.get('ref');num=t.get('pin')
    if name.startswith('unconnected-'):
        item=p.NETINFO_ITEM(board,name);board.Add(item)
    fp=board.FindFootprintByReference(ref)
    for pad in fp.Pads():
        if pad.GetNumber()!=num:continue
        if name.startswith('unconnected-'):pad.SetNet(item)
        assert pad.GetNetname()==name
        pos=pad.GetPosition();w.writerow([ref,num,t.get('pinfunction',''),name,pos.x/1e6,pos.y/1e6,'',''])
pcb=path.with_suffix('.kicad_pcb')
p.SaveBoard(str(pcb),board)
if '--quick' not in sys.argv:
 data=pcb.read_text().rstrip()[:-1]
 for j,face in enumerate('FB',1):
    png=base64.b64encode((out/(face+'.png')).read_bytes()).decode()
    data+=f'(image (at 148 92) (layer "User.{j}") (scale 1) (data "'+png+'"))\n'
 pcb.write_text(data+')\n')
 check=p.LoadBoard(str(pcb))
 for d in check.GetDrawings():
    if d.GetClass()=='PCB_REFERENCE_IMAGE':print('photo mm',d.GetBoundingBox().GetWidth()/1e6)
print(len(parts),'footprints')
