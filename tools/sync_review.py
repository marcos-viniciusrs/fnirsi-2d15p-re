"""Refresh the reviewed v07 database and viewer from validated CSVs."""
import csv, html, re, sqlite3
from pathlib import Path
from subsystems import OUT, ROOT

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

w = read(OUT/'spi_write_regs.csv')
r = read(OUT/'spi_crosscheck.csv')
m = {x['address']:x for x in read(ROOT/'reports/registradores.csv')}
assert len(w)==68 and sum(int(x['width']) for x in w)==459
assert sum(x['status']=='seletor W' for x in r)==68
missing = [x for x in read(OUT/'ffs.csv') if x['d']=='?']
assert len(missing)==9
with (OUT/'ff_open.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=missing[0])
    writer.writeheader()
    writer.writerows(missing)

def refresh(s):
    return re.sub(r'\b62(?=W | (?:regs W|Regs Escrita|SPI write|write regs|endereços, 384))','68',s).replace('384 FFs','459 FFs').replace('8 buffered nets x2y16.F5..x5y59.F4 feeding every SPI write register','SHIFT_Q direct and buffered paths').replace('Registradores SPI decodificados','Escritas mapeadas e leituras MCU')

with sqlite3.connect(ROOT/'database/fnirsi_2d15p.sqlite') as db:
    sql=db.execute
    for x in w:
        a=x['addr']
        values=(int(x['width']),x['bits'],x['mode'],x['ce_or_sel'],x['ffs'],'W',m[a]['meaning'],m[a]['formula'],'alta','spi_truth_v07+MCU')
        if not sql("UPDATE registers SET width_fpga=?,bits_fpga=?,fpga_mode=?,fpga_selector=?,fpga_ffs_or_srcs=?,mcu_dir=?,mcu_meaning=?,mcu_formula=?,confidence=?,origin=? WHERE addr=? AND direction='W'",(*values,a)).rowcount:
            sql('INSERT INTO registers VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',(a,'W',*values))
    sql("UPDATE FFs SET confidence='aberta' WHERE d='?'")
    sql("UPDATE registers SET width_fpga=NULL,bits_fpga=NULL,confidence='parcial' WHERE direction='R' AND fpga_mode='TX_MUX_PEVAL'")
    sql("UPDATE evidence SET topic='B3 divisor',source='tools/audit_b3.py',confidence='modelo',summary='CLK6 / 10000, 5001 high. J105 and frequency unverified.' WHERE ev_id=22")
    sql("UPDATE evidence SET topic='MI open',confidence='aberta',summary='11997/12006 D mapped. Nine unresolved. tri1 is a simulation default.' WHERE ev_id=23")
    for cat,n,item,why in [('FF_MI_SOURCE',9,'ff_open.csv','MI without recovered driver'),('B3_CLOCK_PIN',1,'B3 / J105','Clock and board connection open'),('SPI_W_OPEN',5,'0C 0D 17 97 9B','No single-address direct capture'),('SPI_R_ZERO',5,'2C 2D 39 3A 90','TX expression zero')]:
        if not sql('SELECT 1 FROM unresolved_resources WHERE category=?',(cat,)).fetchone():
            sql('INSERT INTO unresolved_resources(category,item,count,reason,impact) VALUES(?,?,?,?,?)',(cat,item,n,why,'reports/revisao.md'))
    for table,col in [('buses','dst'),('buses','notes'),('functional_blocks','summary')]:
        for i,t in sql(f'SELECT rowid,{col} FROM {table}').fetchall():
            if t and t!=refresh(t): sql(f'UPDATE {table} SET {col}=? WHERE rowid=?',(refresh(t),i))
    for name,data in [('spi_position',read(OUT/'spi_position.csv')),('spi_write_truth',read(OUT/'spi_write_truth.csv')),('spi_crosscheck',r)]:
        sql(f'CREATE TABLE IF NOT EXISTS {name} ('+','.join(k+' TEXT' for k in data[0])+')')
        sql(f'DELETE FROM {name}')
        db.executemany(f'INSERT INTO {name} VALUES ('+','.join('?' for k in data[0])+')',[tuple(x.values()) for x in data])
    assert sql("SELECT count(*),sum(width_fpga) FROM registers WHERE direction='W'").fetchone()==(68,459)
    path=ROOT/'reports/cobertura.md'
    def count(match):
        name=match[1]
        return f'- `{name}`: **{sql(f"SELECT count(*) FROM {name}").fetchone()[0]:,}** registros'
    path.write_text(re.sub(r'^- `(\w+)`: .* registros$',count,path.read_text(),flags=re.M))

for p in [ROOT/'reports/tabela_barramentos.md',OUT/'buses.csv',OUT/'clocks.csv',ROOT/'diagrams/2D15P_arquitetura_hierarquica.svg',ROOT/'diagrams/visualizador_2D15P.html']:
    s=refresh(p.read_bytes().decode())
    if p.suffix=='.html':
        keys='addr width bits mode ce_or_sel x_mean y_mean sink_count mcu_meaning'.split()
        body=''.join('<tr>'+''.join('<td>'+html.escape(x[k])+'</td>' for k in keys)+'</tr>' for x in w)
        start=s.index('<tbody>',s.index('<h2>Registradores SPI de Escrita'))+7
        s=s[:start]+body+s[s.index('</tbody>',start):]
    p.write_bytes(s.encode())
print('SQLite, SPI, FF, HTML, SVG OK')
