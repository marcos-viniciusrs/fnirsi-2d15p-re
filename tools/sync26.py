"""Synchronize the revised evidence into the current derived artifacts."""
from pathlib import Path
import re,sqlite3,csv,html
from sim_validate import ROOT,OUT_V07
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def table(data):
    return '<tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in row)+'</tr>' for row in data)+'</tbody>'
def correct(s):
    for a,b in [('U4 Dual-8b ADC Port','U5? Dual-8b ADC Port'),('U5 Dual-8b ADC Port','U4? Dual-8b ADC Port'),('U4 · ADC Dual-8b CH1','U5 · ADC Dual-8b CH1'),('U5 · ADC Dual-8b CH2','U4 · ADC Dual-8b CH2'),('606 refs 0x80xxxxxx -> SDRAM U2','0x80000000 • SDRAM lógica'),('SDRAMC 39p -> SWM341ZET6 (8MB CAS3)','Controlador em aberto'),('Trilhas 4K -> MCU U3 (SWM341)','Controlador em aberto'),('Conectada ao MCU U3 (SWM341)','Controlador em aberto'),('NÃO conectada aos pinos de U1','Medir P38 CLK e P19 CS'),('SWM341ZET6 (LQFP-144, 110 pinos)','SWM341/34S? (LQFP100)'),('SWM341ZET6 (LQFP-144)','SWM341/34S? (LQFP100)'),('SWM341ZET6 LQFP-144','SWM341/34S? LQFP100'),('SWM341ZET6','SWM341/34S?'),('LQFP-144','LQFP100'),('36p/lado','25p/lado'),('External W9864G6KH-6 (U2) is wired to MCU U3 (SWM341), NOT U1 FPGA.','External U2 controller unresolved. SDRAMC registers do not establish a PCB route.'),('Nível: 0x05 · Pos. 32b: 0x1A..0x1D','CLK3 · 0x05 nível · 02[5:4] borda'),('Status: 0x60/0x61 · Min/Max: 0x42..49','CLK0 · CE /1 a /1.000.000'),('Vias F↔B confirmadas','Vias F↔B candidatas'),('B12,C10,C11,A11...A5,B6,A3,B5','32 IOBs ADC • esferas estimadas')]:
        s=s.replace(a,b)
    return s
buses=rows(OUT_V07/'buses.csv')
for r in buses:
    if r['bus'].startswith('ADC_CH'):
        r['src']=correct(r['src'])
        r['confidence']='grupo lógico / CI candidato'
    if r['bus']=='EXT_SDRAM_U2_MCU':
        r.update(direction='?',src='?',clock='?',evidence='Synwit 1.35 §5.8',confidence='aberta',notes='Controlador de U2 ainda desconhecido')
with (OUT_V07/'buses.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=buses[0])
    w.writeheader()
    w.writerows(buses)
path=ROOT/'reports/tabela_barramentos.md'
path.write_text(path.read_text().splitlines(True)[0]+'\n'+'\n'.join(path.read_text().splitlines()[2:4])+'\n'+''.join('| '+' | '.join(r.values())+' |\n' for r in buses))
pending={
'P02':['SDRAM U2','Ligação direta a U3','38 sinais SDR sem terminal','Synwit §5.8','Controlador em aberto','aberta','Testar P38 e P19'],
'P03':['ADCs','CH1/CH2','32 entradas em quatro grupos','iobs.csv','U5/CH1 e U4/CH2 candidatos','parcial','Medir redes de resistores'],
'P06':['Saídas 595','16 sinais','PC8, PC5 e PC4','00569','Teste U3 P100, P1 e P2','parcial','Conferir seletores 4051'],
'P08':['MCU U3','Modelo exato','25 terminais por lado','00569 e 00899','LQFP100, família SWM341/34S candidata','alta para contagem','72 portas lógicas coincidem']}
p=ROOT/'reports/pendencias_reavaliadas.md'
lines=p.read_text().splitlines()
for i,line in enumerate(lines):
    if line.startswith('| P') and line[2:5] in pending:
        lines[i]='| '+' | '.join([line[2:5],*pending[line[2:5]]])+' |'
    if line.startswith('| MCU `U3`'):lines[i]='| MCU U3 | SWM341 | LQFP100 | 25 por lado, 72 correspondências lógicas |'
    if line.startswith('| Projeto KiCad'):lines[i]='| KiCad | Inicial | Estimativas | Footprints revisados. Grupos lógicos separados do cobre |'
p.write_text(correct('\n'.join(lines))+'\n')
pend=[line.strip('| ').split(' | ') for line in lines if re.match(r'^\| P\d\d ',line)]
assert len(pend)==12 and all(len(x)==8 for x in pend)
p=ROOT/'pcb_analysis/Inventario_2D15P_v2.csv'
with p.open(encoding='utf-8-sig') as f: inventory=list(csv.DictReader(f,delimiter=';'))
for r in inventory:
    if r['Placa']=='Principal' and r['Ref'] in ('U4','U5'):
        r['Evidencia']='QFP48 foto / canal candidato'
        r['Observacao']='Dois grupos de oito entradas por canal na FPGA. Ordem e continuidade em aberto.'
with p.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=inventory[0],delimiter=';')
    w.writeheader()
    w.writerows(inventory)
with sqlite3.connect(ROOT/'database/fnirsi_2d15p.sqlite') as db:
    sql=db.execute
    for x in pend:
        sql('INSERT OR REPLACE INTO pendencies_review VALUES(?,?,?,?,?,?,?,?)',x)
    for x in inventory:
        if x['Placa']=='Principal' and x['Ref'] in ('U2','U3','U4','U5','U101','U102','U211','U212'):
            sql('UPDATE pcb_components SET Identificacao=?, "Rotacao graus"=?, Footprint=?, Pads=?, Evidencia=?, Observacao=? WHERE Placa=? AND Ref=?',[x[k] for k in ('Identificacao','Rotacao graus','Footprint','Pads','Evidencia','Observacao','Placa','Ref')])
    for r in buses:
        sql('UPDATE buses SET width=?,direction=?,src=?,dst=?,clock=?,evidence=?,confidence=?,notes=? WHERE bus_name=?',list(r.values())[1:]+[r['bus']])
    for ch,ref in [('1','U5'),('2','U4')]:
        sql("UPDATE functional_blocks SET summary=? || substr(summary,3),confidence='parcial' WHERE block_id=? AND summary NOT LIKE 'U_? %'",(ref+'?', 'BLK_ADC_CH'+ch))
    sql("UPDATE functional_blocks SET clock_domain='CLK0 and CLK3',summary='CLK0 CE L125, CLK3 threshold 05, mode 02[5:4], select 02[3], event x27y59.Q6' WHERE block_id='BLK_ACQ_TRG'")
    for name in ('trigger_samples','acquisition_dividers','adc_inputs'):
        data=rows(OUT_V07/(name+'.csv'))
        sql('CREATE TABLE IF NOT EXISTS '+name+' ('+','.join(k+' TEXT' for k in data[0])+')')
        sql('DELETE FROM '+name)
        db.executemany('INSERT INTO '+name+' VALUES ('+','.join('?' for k in data[0])+')',[tuple(x.values()) for x in data])
    assert sql('pragma quick_check').fetchone()==('ok',)
    print('U3',sql("select Pads from pcb_components where Ref='U3' and Placa='Principal'").fetchall())
    p=ROOT/'reports/cobertura.md'
    p.write_text(re.sub(r'^- `(\w+)`: .* registros$',lambda m:'- `'+m[1]+'`: **'+format(sql('SELECT count(*) FROM '+m[1]).fetchone()[0],',')+'** registros',p.read_text(),flags=re.M))
for fn in ['diagrams/2D15P_arquitetura_hierarquica.svg','verilog/fnirsi_2d15p_v07_top.v','diagrams/visualizador_2D15P.html','tools/build_diagrams.py']:
    p=ROOT/fn
    s=p.read_text()
    if fn.endswith('html'):
        s=re.sub(r'<li><b>MCU U3 = .*?</li>','<li><b>U3 · LQFP100</b> 72 portas de 110 entradas do mux correspondem a pads VET7/6. U2 permanece sem controlador identificado.</li>',s)
        s=re.sub('(<th>bus</th>.*?</thead>)<tbody>.*?</tbody>',lambda m:m[1]+table([r.values() for r in buses]),s)
        s=re.sub('(<th>ID</th><th>Pendência.*?</thead>)<tbody>.*?</tbody>',lambda m:m[1]+table([[x[i] for i in [0,1,2,4,5,6]] for x in pend]),s)
        s=re.sub('(<thead><tr><th>Pino MCU.*?</thead>)[\n ]*<tbody>.*?</tbody>',lambda m:'<thead><tr><th>Pad U3</th><th>Nome VET7/6</th><th>Porta</th><th>Mux lógico</th><th>Dir. GPIO</th></tr></thead>'+table([r.values() for r in rows(ROOT/'reconstruction/mcu/u3_lqfp100.csv')]),s)
        s=s.replace('563 itens',str(len(inventory))+' itens')
        if 'guia26/guia.html' not in s:s=s.replace('<main>','<main><p><a style="color:#0284c7" href="../pcb_analysis/guia26/guia.html">Abrir guia fotográfico de continuidade</a></p>')
    p.write_text(correct(s))
from integrate_db_exports import export_graphml_and_dot
export_graphml_and_dot(db.execute('select * from functional_blocks').fetchall(),buses)
