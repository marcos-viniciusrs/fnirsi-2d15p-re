"""Native KiCad schematic for unresolved component terminals. No implicit NC declarations."""
from pathlib import Path
import csv,json,uuid
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'pcb_analysis/registro29/componentes.json').read_text())
parts=data['parts'];sid=data['root'];tag='2D15P_R29';folder=root/'kicad'/tag
if list(folder.glob('*.lck')):raise SystemExit('Projeto R29 aberto')
mcu={r['pad']:r['port'] or r['datasheet'] for r in csv.DictReader((root/'reconstruction/mcu/u3_lqfp100.csv').open())}
positions={'U1':(65,50),'U3':(160,50),'U2':(160,210),'U6':(160,310),'Y2':(160,344),'Y1':(65,391),'R101':(160,383),'U4':(250,50),'U5':(250,134),'J4':(250,220),'J104':(250,302)}
for i in range(8):positions['RN'+str(i+1)]=(225+(i%2)*62,332+20*(i//2))
for i,ref in enumerate('U101 U102 U205 U206 U211 U212 U213'.split()):positions[ref]=(365,50+i*43)
for i,ref in enumerate('J1 J2 J3 J107 J108 J109 TP1 TP2 TP3'.split()):positions[ref]=(495,50+i*35)
assert set(parts)==set(positions)
def uid(s):return '(uuid "'+str(uuid.uuid5(uuid.NAMESPACE_URL,sid+s))+'")'
def fx(size=1.1,more=''):return f'(effects (font (size {size} {size})) {more})'
def prop(n,v,x,y,hide=False):
 return f'(property "{n}" "{v}" (at {x} {y} 0) '+fx(1.27,'hide' if hide else '')+')'
drawing='';lib=''
def text(s,x,y,h=1.45):
 global drawing
 drawing+=f'(text "{s}" (at {x} {y} 0) '+fx(h,'(justify left)')+uid(s)+')\n'
text('FNIRSI    /    2D15P     •     MAIN V1.0        |        Mapa de terminais     R29',20,19,3)
for x,s in zip([21,119,209,320,430],['01    FPGA e clock','02    MCU e memória','03    Aquisição e tela','04    Controle e seleção','05    Depuração e portas']):text(s,x,32,2)
text('VET7/6 é hipótese para U3.',120,187)
text('U2 sem controlador atribuído.',120,193)
text('Ordem dos canais em aberto.',210,201)
text('RN1–4 perto de U4. RN5–8 perto de U5.',211,315,1.22)
text('NXA indica a marcação do encapsulamento.',320,340)
text('Validar a função antes de associar ao trigger.',320,347)
text('Terminais abertos aguardam medição de continuidade.',320,360)
text('J1, J2 e J3 usam referências locais de sinal.',320,367)
text('As duas faces usam a mesma ilha passante.',320,374)
text('Levantamento parcial   /   Sem liberação para fabricação',320,385,1.55)
for ref,(xx,yy) in positions.items():
 c=parts[ref];x,y=[round(v/1.27)*1.27 for v in (xx,yy)]
 pads=c['pads'];n=(len(pads)+1)//2
 width=15.24 if ref.startswith('RN') else 22.86
 z=width+5.08
 title='Mapa_'+ref
 fields=prop('Reference',ref,0,7.62)+prop('Value',c['value'],0,4.45)+prop('Footprint',c['fp'],0,0,True)
 lib+=f'(symbol "FNIRSI:{title}" (pin_names (offset 1.27)) (in_bom yes)(on_board yes) {fields} (symbol "{title}_1_1" (rectangle (start {-width} 2.54) (end {width} {-n*2.54})(stroke (width 0.254)(type default))(fill(type background)))'
 fields=prop('Reference',ref,x,y-7.62)+prop('Value',c['value'],x,y-4.45)+prop('Footprint',c['fp'],x,y,True)
 drawing+=f'(symbol (lib_id "FNIRSI:{title}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{c["uuid"]}"){fields}'
 labels=''
 for i,pad in enumerate(pads):
    left=i<n;off=-z if left else z;row=i if left else len(pads)-i-1
    a=0 if left else 180
    net=c['nets'].get(pad)
    name=net or (mcu[pad] if ref=='U3' else pad if ref=='U1' else '~')
    if ref in ('U101','U102'):name='QB QC QD QE QF QG QH GND QH_out SRCLR SRCLK RCLK OE SER QA VCC'.split()[i]
    if ref in ('U205','U206'):name='Y4 Y6 Z Y7 Y5 EN VEE GND C B A Y3 Y0 Y1 Y2 VCC'.split()[i]
    if ref=='U6':name='CS IO1 IO2 GND IO0 CLK IO3 VCC'.split()[i]
    lib+=f'(pin passive line (at {off} {-row*2.54} {a})(length 5.08)(name "{name}" {fx()})(number "{pad}" {fx()}))'
    drawing+=f'(pin "{pad}" '+uid(ref+'p'+pad)+')'
    if net:
        tx=x+off;ty=y+row*2.54;lx=tx+(-7.62 if left else 7.62)
        labels+=f'(wire (pts(xy {tx} {ty})(xy {lx} {ty}))(stroke(width 0)(type default))'+uid(net+'wire')+')'
        labels+=f'(global_label "{net}" (shape passive)(at {lx} {ty} {180-a}) '+fx(1.0,'(justify '+('right' if left else 'left')+')')+uid(net)+')'
 lib+='))\n'
 drawing+=f'(instances(project "{tag}" (path "/{sid}" (reference "{ref}")(unit 1)))))'+labels+'\n'
(folder/'FNIRSI.kicad_sym').write_text('(kicad_symbol_lib (version 20231120)(generator kicad_symbol_editor)'+lib.replace('FNIRSI:Mapa_', 'Mapa_')+')')
(folder/'sym-lib-table').write_text('(sym_lib_table (version 7)(lib (name "FNIRSI")(type "KiCad")(uri "${KIPRJMOD}/FNIRSI.kicad_sym")(options "")(descr "Mapa de terminais")))\n')
(folder/(tag+'.kicad_sch')).write_text(f'(kicad_sch (version 20231120)(generator eeschema)(uuid "{sid}")(paper "A2")(title_block(title "2D15P   /   Mapa de terminais")(rev "29"))(lib_symbols '+lib+')'+drawing+'(sheet_instances(path "/" (page "1"))))')
