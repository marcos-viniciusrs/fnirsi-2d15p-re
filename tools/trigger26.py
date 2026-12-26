"""Evaluate the CLK3 trigger cone as 256-bit truth vectors (one bit per sample)."""
import csv
from sim_validate import load_v07_netlist,OUT_V07
ffs,_,lut,fx,cells=load_v07_netlist()
with (OUT_V07/'spi_write_truth.csv').open() as f:
    reg={(int(r['addr'],16),int(r['bit'])):r['q'] for r in csv.DictReader(f)}
samples='x6y55.Q6 x6y55.Q7 x7y55.Q0 x7y55.Q2 x4y56.Q6 x7y55.Q3 x7y55.Q1 x4y56.Q7'.split()
level=[reg[5,i] for i in range(8)]
mode=[reg[2,i] for i in (4,5)]
state='x5y57.Q0'
ones=(1<<256)-1
def logic(init,inputs):
    v=[ones*((int(init,16)>>i)&1) for i in range(16)]
    for x in inputs:v=[a^((a^b)&x) for a,b in zip(v[::2],v[1::2])]
    return v[0]
def run(m,t,prev):
    values={'?':ones,'0':0,'1':ones,state:prev*ones}
    values.update({q:ones*((t>>i)&1) for i,q in enumerate(level)})
    values.update({q:ones*((m>>i)&1) for i,q in enumerate(mode)})
    values.update(vectors)
    def ev(q):
        if q in values:return values[q]
        if q in ffs:
            r=ffs[q]
            assert r['clock'] in ('L_7_10_18','M_0_4_24') and r['ce']=='1' and r['sr']=='0'
            x=ev(r['d'])
        elif q in fx:
            r=fx[q]
            assert q=='x5y57.FX0' and r['fxmode']=='1'
            s=ev(r['MI'])
            x=(s&ev('x5y57.F1'))|(~s&ev('x5y57.F0'))
        else:
            r=lut[q]
            assert r['cy']==r['ram']==r['sel_mi']==r['sel_e']=='0'
            pins=[ev(r[k]) for k in 'ABCD']
            x=logic(r['initf'],pins)
            if r['lut5']=='1':
                x^=(x^logic(r['initg'],pins))&ev(r['E'])
        values[q]=x
        return x
    return ev(ffs[state]['d'])
vectors={q:sum(((n>>i)&1)<<n for n in range(256)) for i,q in enumerate(samples)}
if __name__=='__main__':
    from sim_validate import eval_subcircuit
    def check(sig,s):
        return eval_subcircuit([sig],s,lut,fx,cells,[])[sig]
    assert ffs['x10y57.Q2']['d']==state and ffs['x10y57.Q3']['d']=='x10y57.F3'
    with (OUT_V07/'trigger_samples.csv').open('w',newline='') as file:
        w=csv.writer(file)
        w.writerow(['bit','mux_ff','sel0','sel1','upstream0','upstream1'])
        for i,q in enumerate(samples):
            r=lut[ffs[q]['d']]
            assert r['initf']=='CFC0' and r['C']=='x7y46.Q7'
            assert ffs[ffs[r['C']]['d']]['d']==reg[2,3]
            a,b=r['D'],r['B']
            assert ffs[a]['ce']==ffs[b]['ce']=='x11y57.F7'
            for k in range(8):
                assert check(r['f'],{a:k&1,b:(k>>1)&1,r['C']:k>>2})==((k>>(k>>2))&1)
            w.writerow([i,q,a,b,ffs[a]['d'],ffs[b]['d']])
    with (OUT_V07/'trigger_vectors.hex').open('w') as file:
        for m in range(4):
            for t in range(256):
                for p in (0,1):
                    v=run(m,t,p)
                    assert v==0 or (v|(v-1))==ones
                    print(f'{v:064x}',file=file)
    with (OUT_V07/'trigger_edges.hex').open('w') as file:
        for k in range(16):
            print(check('x10y57.F3',{state:k&1,'x10y57.Q2':(k>>1)&1,mode[0]:(k>>2)&1,mode[1]:k>>3}),file=file)
    for k in range(64):
        s={reg[1,i]:(k>>i)&1 for i in range(5)}
        s[reg[2,7]]=k>>5
        assert check('x26y53.F1',s)==int(22<=k<=31)
    print('Mux 8x8, override 64, edges 16, thresholds 524288 LUT states')
    # Sequential replay with preloaded control FFs and independently generated data.
    import random
    rng=random.Random(2605)
    edge='x10y57.Q3'
    delay='x10y57.Q2'
    bypass='x26y53.Q1'
    event='x27y59.Q6'
    targets=[ffs[q]['d'] for q in [state,delay,edge,bypass,event]]
    assert targets==['x5y57.FX0',state,'x10y57.F3','x26y53.F1','x27y59.F6']
    pipeline=[state,delay,edge,bypass,event]
    for q in pipeline:
        assert (ffs[q]['ce'],ffs[q]['sr'],ffs[q]['edge'])==('1','0','rise')
    with (OUT_V07/'trigger_sequence.hex').open('w') as file:
        for m in range(4):
            for t in (0,7,8,100,247,248,255):
                signals=dict.fromkeys(pipeline,0)
                for i in range(64):
                    value=rng.randrange(256)
                    timebase=rng.choice([0,21,22,31])
                    inhibit=rng.randrange(2)
                    for word,keys in [(value,samples),(t,level),(m,mode),(timebase,[reg[1,b] for b in range(5)]),(inhibit,[reg[2,7]])]:
                        signals.update({q:(word>>b)&1 for b,q in enumerate(keys)})
                    if i==0:
                        for q in [state,delay,edge,bypass,event]:signals[q]=0
                    for q in [state,delay,edge,bypass,event]:
                        assert q not in samples
                    def read_stage(q):
                        if q in signals:return signals[q]
                        if q in ffs:
                            v=read_stage(ffs[q]['d'])
                            signals[q]=v
                            return v
                        if q=='x5y57.FX0':
                            return read_stage('x5y57.F'+str(read_stage(fx[q]['MI'])))
                        if q=='?':return 1
                        row=lut[q]
                        key='initg' if row['lut5']=='1' and read_stage(row['E']) else 'initf'
                        return (int(row[key],16)>>sum(read_stage(row[k])<<j for j,k in enumerate('ABCD')))&1
                    signals={q:read_stage(d) for q,d in zip(pipeline,targets)}
                    word=0
                    for x,width in [(value,8),(t,8),(m,2),(timebase,5),(inhibit,1)]+[(signals[q],1) for q in pipeline]:
                        word=(word<<width)|x
                    print(f'{word:08x}',file=file)
