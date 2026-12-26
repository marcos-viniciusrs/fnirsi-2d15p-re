"""Extract the 20-bit divider and the shared write enables from v07."""
from trigger26 import *
from sim_validate import eval_subcircuit
from functools import lru_cache
count=[cells[12,y,n][p] for y in range(56,59) for n in range(4,8) for p in 'AB'][1:21]
assert len(set(count))==20
for q in count:
    r=ffs[q]
    assert (r['sr'],r['sync'],r['reset'],r['ce'])==('x14y57.F2','1','0','1')
controls='x17y52.Q2 x10y56.Q4 x17y52.Q3 x17y52.Q1 x17y52.Q0'.split()
for i,q in enumerate(controls):
    assert ffs[ffs[q]['d']]['d']==reg[1,i]
N=1<<20
full=(1<<N)-1
def plane(i):
    step=1<<i
    if step<8:return int.from_bytes(bytes([sum(((j>>i)&1)<<j for j in range(8))])*(N//8),'little')
    return int.from_bytes((bytes(step//8)+b'\xff'*(step//8))*(N//(step*2)),'little')
base={q:plane(i) for i,q in enumerate(count)}
def calculate(code,unknown):
    signals={**base,'?':unknown,'0':0,'1':full}
    signals.update({q:full*((code>>i)&1) for i,q in enumerate(controls)})
    @lru_cache(None)
    def ev(q):
        if q in signals:return signals[q]
        r=lut[q]
        assert r['cy']==r['sel_mi']==r['sel_e']=='0',r
        if r['ram']=='1':assert [r[k] for k in 'ABCD']==controls[:4]
        pins=[ev(r[k]) for k in 'ABCD']
        def gate(key):
            v=[full*((int(r[key],16)>>i)&1) for i in range(16)]
            for x in pins:v=[a^((a^b)&x) for a,b in zip(v[::2],v[1::2])]
            return v[0]
        x=gate('initf')
        if r['lut5']=='1':x^=(x^gate('initg'))&ev(r['E'])
        return x
    assert ev('x11y57.F7')==1
    return ev('x13y56.F7')
if __name__=='__main__':
    with (OUT_V07/'acquisition_dividers.csv').open('w',newline='') as file:
        w=csv.writer(file)
        w.writerow(['reg01_low5','reset_states','first_reset','period_clk0','clk3_override_if_reg02_bit7_zero'])
        for code in range(32):
            mask=calculate(code,full)
            assert calculate(code,0)==mask
            period=(mask&-mask).bit_length() or N
            w.writerow([code,mask.bit_count(),period-1 if mask else '',period,int(code>=22)])
            print(code,period,mask.bit_count())
    # No assignment from DISRAM input letter to a package D bit is assumed.
    import re, collections
    with (OUT_V07/'iobs.csv').open() as file:
        ios={r['signal']:r for r in csv.DictReader(file) if r['group'].startswith('ADC_')}
    groups=collections.defaultdict(set)
    seen=set()
    with (OUT_V07/'adc_inputs.csv').open('w',newline='') as file:
        w=csv.writer(file)
        w.writerow(['adc_group','io','estimate','site','input_pin','read_abcd','write_abcd','control_e'])
        for (x,y,n),r in cells.items():
            if n!=5 or r['ram']!='1':continue
            for k in 'ABCD':
                if r[k] not in ios:continue
                io=ios[r[k]]
                assert r[k] not in seen
                seen.add(r[k])
                rd,wr=cells[x,y,0],cells[x,y,4]
                args=[' '.join(le[j] for j in 'ABCD') for le in (rd,wr)]+[wr['E']]
                groups[io['group']].add(tuple(args))
                w.writerow([io['group'],r[k],io['ball_estimate'],f'x{x}y{y}',k+'5',*args])
    assert len(seen)==len(ios)==32 and len(groups)==4 and all(len(s)==1 for s in groups.values())
    print('32 unique ADC inputs, four DISRAM groups. Shared CE:',sum(r['ce']=='x11y57.F7' for r in ffs.values()))
    # Test counter carry at actual terminal counts, single bits and overflow.
    with (OUT_V07/'acquisition_dividers.csv').open() as file:
        periods=[int(r['period_clk0']) for r in csv.DictReader(file)]
    ds=[ffs[q]['d'] for q in count]
    for n in [0,N-1]+[p-1 for p in periods]+[1<<i for i in range(20)]:
        v=eval_subcircuit(ds,{q:(n>>i)&1 for i,q in enumerate(count)},lut,fx,cells,[(12,56,58)])
        assert sum(v[d]<<i for i,d in enumerate(ds))==(n+1)%N
    print('PASS L125 increment 54 probes')
