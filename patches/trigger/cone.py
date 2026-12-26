"""Extrai cones e posições físicas das palavras INIT, em offsets do BIN v2.7."""
import csv
from pathlib import Path
from trigger26 import samples,level,mode,state,ffs,lut,fx,reg
from fabric import book, tilemap, raw
from apply import HERE, BASE_SHA, digest

tiles = {(r['x'],r['y']):r for r in tilemap() if r['kind']=='plb'}
rules = book('plb')['memory']
blob = next(Path('firmware').glob('2D15P*.bin')).read_bytes()
assert digest(blob) == BASE_SHA
seen = set(samples+level+mode+[state,'0','1','?']+[reg[1,b] for b in range(5)]+[reg[2,7]])
data=[]
registers=[]
def visit(node):
    if node in seen:
        return
    seen.add(node)
    if node in ffs:
        row=ffs[node]
        registers.append(row)
        visit(row['d'])
    elif node in fx:
        assert node == 'x5y57.FX0'
        for src in [fx[node]['MI'],'x5y57.F0','x5y57.F1']:
            visit(src)
    else:
        row=lut[node]
        assert row['cy']==row['ram']=='0'
        x,y,j = map(int,(row['x'],row['y'],row['n']))
        s,i = divmod(j,2)
        tile=tiles[x,y]
        for bank in ('F','G') if s>=2 else ('',):
            key=f'{s}.LUT{bank}{i}'
            init=int(row['initg' if bank=='G' else 'initf'],16)
            for bit,offset in enumerate(rules[key]):
                frame=tile['frame']+offset//54
                col=raw(tile['bit']+offset%54)
                addr=0x6c000+136+frame*494+col//8
                mask=128>>(col%8)
                value=(init>>bit)&1
                assert bool(blob[addr]&mask)==value
                data.append([node,key,bit,frame,col,hex(addr),hex(mask),value])
        for p in 'ABCD'+('E' if row['lut5']=='1' else ''):
            visit(row[p])

for q in [state,'x10y57.Q2','x10y57.Q3','x26y53.Q1','x27y59.Q6']:
    seen.add(q)
    registers.append(ffs[q])
    visit(ffs[q]['d'])
with (Path("reconstruction/v07/trigger_samples.csv")).open() as fp:
    for row in csv.DictReader(fp):
        seen.update([row["sel0"],row["sel1"],"x7y46.Q7"])
for q in samples:
    registers.append(ffs[q])
    visit(ffs[q]['d'])
with (HERE/'init.csv').open('w') as fp:
    w=csv.writer(fp)
    w.writerow('node bank bit frame raw_bit bin_offset mask value'.split())
    w.writerows(data)
with (HERE/'registers.csv').open('w') as fp:
    w=csv.DictWriter(fp,fieldnames=registers[0].keys())
    w.writeheader()
    w.writerows(registers)
print(len(data),'bits em',len(data)//16,'palavras INIT,',len(registers),'FFs')
