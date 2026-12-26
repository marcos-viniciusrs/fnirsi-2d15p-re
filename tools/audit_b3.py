"""Replay L019 with the recovered LUTs, including feedback through the FFs."""
import csv
import json
from collections import Counter
from sim_validate import load_v07_netlist, eval_subcircuit, OUT_V07

ffs, _, lut, mux, cells = load_v07_netlist()
with (OUT_V07/'iobs.csv').open() as f:
    pin, = [r for r in csv.DictReader(f) if r['tile']=='x40y2' and r['pin']=='A0']
out = pin['signal']
chain = [cells[2,y,n] for y in (60,61) for n in range(4,8)]
assert all(r['cy']=='1' for r in chain)
qs = [r[k] for r in chain for k in ('A','B')][1:-1]
assert len(set(qs)) == 14
for q in qs+[out]:
    ff = ffs[q]
    assert (ff['edge'],ff['ce'],ff['sr'],ff['latch'],ff['shift']) == ('rise','1','0','0','0')
    assert ff['clock'] in ('M_3_4_21','L_10_15_28')
ds = [ffs[q]['d'] for q in qs+[out]]
def transition(n, b):
    state = {q:(n>>i)&1 for i,q in enumerate(qs)}
    state[out] = b
    v = eval_subcircuit(ds,state,lut,mux,cells,[(2,60,61)])
    return sum(v[d]<<i for i,d in enumerate(ds[:-1])), v[ds[-1]]

def orbit():
    seen = {}
    s = (0,0)
    while s not in seen:
        seen[s] = len(seen)
        s = transition(*s)
    return list(seen)[seen[s]:]

cycle = orbit()
edges = [(n,b) for n,b in cycle if transition(n,b)[1]!=b]
print(len(cycle),Counter(b for n,b in cycle),edges[:10])
print(qs)
table = [[transition(n,b) for b in (0,1)] for n in range(1<<14)]
print(Counter((a[1],b[1]) for a,b in table))
print([(i,a,b) for i,(a,b) in enumerate(table) if a[1] or not b[1] or a[0]!=(i+1)%16384][:20])
assert all(a[0]==b[0] for a,b in table)
assert len(cycle)==10000 and edges==[(4999,0),(0,1)]
assert all(a[0]==(0 if i==9999 else (i+1)%16384) for i,(a,b) in enumerate(table))
assert all((a[1],b[1])==((0,0) if i==0 else (1,1) if i==4999 else (0,1))
           for i,(a,b) in enumerate(table))
with (OUT_V07/'b3_next.hex').open('w') as f:
    for pair in table:
        for n,b in pair:
            f.write(f'{2*n+b:04x}\n')
with (OUT_V07/'b3.json').open('w') as f:
    json.dump(dict(output=pin,lsb_first=qs,d=ds,period=len(cycle),levels=Counter(b for n,b in cycle),
                   transitions_before_edge=edges,assumptions=['CLK6 paired','unresolved ? = 1','E codes from sim_validate']),f,indent=2)
