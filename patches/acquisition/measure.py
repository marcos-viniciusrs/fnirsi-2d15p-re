"""Relaciona bits do TX com as cadeias de incremento e suas habilitações."""
import sys,json,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from trigger26 import ffs,lut,fx,cells,OUT_V07
from sim_validate import eval_subcircuit
from collections import Counter
tx=json.loads((OUT_V07/'spi_tx_expressions.json').read_text())['expressions']
chains={'L160':(17,35),'L177':(19,33),'L211':(22,37),'L225':(25,37)}
bits={}
for name,(x,y) in chains.items():
    for i in range(32):
        j=i+1
        key=f'x{x}y{y+j//8}.F{4+j%8//2}'
        q=lut[key]['AB'[j%2]]
        if q in lut and lut[q]['initf'] in ('AAAA','CCCC'):q=lut[q]['A' if lut[q]['initf']=='AAAA' else 'B']
        assert q in ffs
        bits[q]=name,i
stages=json.loads((OUT_V07/'spi_tx_expressions.json').read_text())['stages']
fall=[next(k for k,r in ffs.items()if r['d']==q and r['edge']=='fall')for q in stages]
select=['x28y38.Q3','x28y38.Q2','x28y37.Q0']
order=[]
state={k:0 for k in select}
for i in range(8):
    assert sum(state[k]<<j for j,k in enumerate(select))==i
    out=[]
    for pos in range(8):
        values={k:int(j==pos) for j,k in enumerate(fall)}
        values.update(state)
        out.append(eval_subcircuit(['x34y32.F7'],values,lut,fx,cells,[])['x34y32.F7'])
    assert sum(out)==1
    order.append(out.index(1))
    v=eval_subcircuit([ffs[q]['d'] for q in select],state,lut,fx,cells,[])
    state={q:v[ffs[q]['d']]for q in select}
assert not any(state.values())
print('Ordem TX',order)
rows=[]
for start in [0x28,0x35]:
    for addr in range(start,start+4):
        for slot,idx in enumerate(order):
            expr=tx[f'0x{addr:02X}'][idx]
            bit=7-slot
            inv=0
            while isinstance(expr,list)and expr[0]=='not':
                inv^=1
                expr=expr[1]
            chain=[]
            while expr in ffs and expr not in bits and expr not in chain:
                chain.append(expr)
                expr=ffs[expr]['d']
            name,index=bits.get(expr,('?',-1))
            rows.append([hex(addr),bit,name,index,expr,inv,ffs.get(expr,{}).get('ce'),ffs.get(expr,{}).get('sr'),' '.join(chain)])
with Path(__file__).with_name('measure.csv').open('w')as f:
    w=csv.writer(f)
    w.writerow(['cmd','tx_bit','counter','counter_bit','q','invert','ce','sr','pipeline'])
    w.writerows(rows)
print(Counter((r[0],r[2])for r in rows))
for r in rows:
    assert r[2]!='?' and r[5]==0
    assert r[3]==(3-(int(r[0],16)-0x28)%13%2)*8+r[1],r
print('64 bits em ordem MSB-first, quatro meios-contadores')
