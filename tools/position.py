"""Recover the second CLK2 stage and check its magnitude limit against LUTs."""
from sim_validate import load_v07_netlist, eval_subcircuit, OUT_V07
import csv, random
ffs, _, lut, mux, cells = load_v07_netlist()
with (OUT_V07/'spi_write_truth.csv').open() as f:
    bank = {(int(r['addr'],16),int(r['bit'])):r['q'] for r in csv.DictReader(f)}
raw = [bank[0x1a+i//8,i%8] for i in range(32)]
enable = bank[9,4]
limit = 'x20y57.F6'
stage = {}
for q,r in ffs.items():
    if r['clock'] not in ('M_0_6_24_29','L_5_7_18') or q in bank.values(): continue
    if r['d']=='?':
        assert q=='x3y14.Q2'
        continue
    assert (r['ce'],r['edge'],r['shift'],r['latch'])==('1','rise','0','0')
    if r['d'] in raw:
        index = raw.index(r['d'])
        assert (r['sr'],r['sync'],r['reset'])==(limit,'1','0')
        op = 'clear_on_limit'
    else:
        assert r['sr']=='0'
        le=lut[r['d']]
        assert le['D']==limit
        index=raw.index(le['C'])
        op='hold_sign' if index==31 else 'or_limit'
    stage[index]=(q,r['d'],op)
assert set(stage)==set(range(32))
assert {i for i in stage if stage[i][2]=='or_limit'}=={0,1,2,6,7}
assert stage[31][2]=='hold_sign'
targets=[stage[i][1] for i in range(32)]
rng=random.Random(199)
samples=list(range(256))+[1<<i for i in range(8,31)]+[rng.getrandbits(31) for _ in range(256)]
for n in samples:
    for control in (0,1):
        for sign in (0,1):
            for prev in (0,1):
                state={q:(n>>i)&1 for i,q in enumerate(raw)}
                state.update({raw[31]:sign,stage[31][0]:prev,enable:control})
                v=eval_subcircuit(targets,state,lut,mux,cells,[])
                clamp=control and n>=199
                expected=199 if clamp else n
                assert v[limit]==clamp,(n,control)
                assert sum((0 if v.get(ffs[stage[i][0]]['sr'],0) else v[d])<<i for i,d in enumerate(targets[:31]))==expected
                assert v[targets[31]]==(prev if clamp else sign)
with (OUT_V07/'spi_position.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['bit','raw_q','stage_q','stage_d','operation'])
    for i in range(32): w.writerow([i,raw[i],*stage[i]])
print('CLK2: 459 captures + 32 position + 1 open. Position PASS',len(samples)*8,'cases',enable,limit)
