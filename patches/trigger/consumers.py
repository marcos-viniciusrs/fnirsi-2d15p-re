"""Confere a lógica imediata do evento e as condições de captura de 21 bits."""
import csv,sys,itertools,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from trigger26 import lut,ffs,fx,cells,OUT_V07
from sim_validate import eval_subcircuit
event='x27y59.Q6'
cap='x26y53.F0'
reset='x25y57.F6'
targets=[cap,'x25y57.F4','x26y56.F1',reset]
state_bits=['x25y57.Q3','x25y56.Q0','x25y56.Q1','x26y55.Q3','x26y57.Q1','x27y56.Q6','x28y56.Q4',event]
bank=[r for r in lut.values() if r['D']==cap]
assert len(bank)==21
for r in bank:
    assert r['initf']=='F0CC' and r['B']==r['q']
    assert ffs[r['q']]['d']==r['f'] and ffs[r['q']]['sr']==reset and ffs[r['q']]['sync']=='1'
with Path(__file__).with_name('capture.csv').open('w') as f:
    w=csv.writer(f)
    w.writerow(['q','source','capture','clear','clk'])
    w.writerows((r['q'],r['C'],cap,reset,ffs[r['q']]['clock'])for r in bank)
count=0
for values in itertools.product([0,1],repeat=8):
    st=dict(zip(state_bits,values))
    q3,q0,q1,g,h,l,b,e=values
    res=eval_subcircuit(targets,st,lut,fx,cells,[])
    clear=int(not q0 and b and not l and not h and not q1 and g and not q3)
    expected=[e and not(q3 or q0 or q1 or h or l) and g,
              not e and not h and clear,
              not h and (b or e),clear]
    assert [res[x]for x in targets]==expected,(st,res,expected)
    count+=1
print('F0CC',len(bank),'FF, estados',count)
tx=json.loads((OUT_V07/'spi_tx_expressions.json').read_text())['expressions']
for key,exprs in tx.items():
    if key not in ['0x90','0x91','0x92','0x93']:continue
    for idx,exp in enumerate(exprs):
        while isinstance(exp,list) and exp[0]=='not':exp=exp[1]
        if not isinstance(exp,str):continue
        chain=[]
        while exp in ffs and exp not in chain:
            chain.append(exp)
            exp=ffs[exp]['d']
        if any(r['q'] in chain for r in bank):print(key,idx,chain)
