"""Verify every acquisition lane, SDRAM pad pair, FIFO and sample selector in v0.7."""
from pathmap import (OUT,DAT,read,write,ffs,lut,cells,clk,chain,qdst,nets,origin,
                     dq,dq_out,sample,trig,p9,p9in,p9out,r9)
from functools import lru_cache
from itertools import product
from sim_validate import eval_subcircuit
from mcu import Emu,S,DISPATCH,word

regs={(int(r['addr'],16),int(r['bit'])):r['q'] for r in read('spi_write_truth')}
channel=['x32y36.EMB3','x32y45.EMB1']
fifo=['x24y45.EMB0','x24y36.EMB3']
cdc=['x24y45.EMB3','x24y45.EMB1']
ce='x11y57.F7'
def one(values):
    pair,=values
    return pair

def combinatorial(state):
    """Stable register control path, treating each unconditional FF as delayed wire."""
    @lru_cache(None)
    def ev(q):
        if q in state:return state[q]
        if q in ['?','1','0']:return int(q!='0')
        if q.startswith('~'):return 1-ev(q[1:])
        if q in ffs:
            r=ffs[q]
            assert r['ce']=='1' and clk[r['clock']]=='0',q
            return int(r['reset']) if ev(r['sr']) else ev(r['d'])
        r=lut[q]
        assert all(r[p]=='0' for p in ['cy','sel_mi','sel_e','ram']),r
        index=sum(ev(r[p])<<i for i,p in enumerate("ABCD"))
        init=r['initg'] if r['lut5']=='1' and ev(r['E']) else r['initf']
        return (int(init,16)>>index)&1
    return ev

def verify_lut(f,inputs,func):
    for bits in product((0,1),repeat=len(inputs)):
        val=combinatorial(dict(zip(inputs,bits)))(f)
        assert val==func(*bits),(f,bits,val)

def lanes():
    """Both pad directions meet independently at a shared CE register."""
    rows=[]
    for q in dq:
        seq=chain(dq_out[q],sample)
        assert len(seq)==8 and seq[-1] in sample
        for i,v in enumerate(seq):
            a=ffs[v]
            assert (clk[a['clock']],a['ce'],a['sr'],a['edge'])==('0',ce if i==7 else '1','0','rise')
        first=seq[-1]
        mux=lut[ffs[ffs[first]['d']]['d']]
        assert mux['initf']=='CCF0'
        verify_lut(mux['f'],[mux[k] for k in 'BCD'],lambda b,c,d:b if d else c)
        m=lut[one(d[:-2]+'F'+d[-1] for d in nets[q] if '.C' in d)]
        assert (m['initf'],m['B'],m['C'])==('FC30','x29y50.F2',q)
        verify_lut(m['f'],[m[k] for k in 'BCD'],lambda b,c,d:d if b else c)
        cross,cp=p9out[m['D']]
        assert cross in cdc
        cw=p9[cross][cp.replace('do','di')]
        assert (clk[ffs[cw]['clock']],ffs[cw]['d'],ffs[cw]['ce'],ffs[cw]['sr'])==('3',first,'1','0')
        routed=one(qdst[m['f']])
        dest,dp=one(p9in[routed])
        ci=channel.index(dest)
        side='AB'.index(dp[2].upper())
        bit=int(dp[4:])
        assert mux['D']==['x1y49.Q4','x3y55.Q0'][ci]
        assert trig.get(first)==(f'T{ci}.{bit}' if not side else None)
        assert r9[dest]['wid']==str(52+ci)
        # The fifth T0 bit has one additional transparent F stage.
        if q=='x0y13.F0':
            path='x18y15.F5'
            assert lut[path]['initf']=='FF00' and lut[path]['D']==q and lut[path]['lut5']=='0'
            fifo_ff=one(qdst[path])
        else:fifo_ff=one(qdst[q])
        fs,fp=one(p9in[fifo_ff])
        assert fs==fifo[bit//4] and fp==f"di{'ab'[side]}_{ci*4+bit%4}"
        assert clk[ffs[fifo_ff]['clock']]=='0' and ffs[fifo_ff]['ce']=='1'
        final=dsp=''
        if side:
            f=lut[one(d[:-2]+'F'+d[-1]for d in nets[q] if '.E' in d)]
            assert (f['initf'],f['initg'],f['C'],f['D'])==('FF53','0053','x35y44.Q5','x33y57.Q3')
            assert p9out[f['A']]==(fs,f'dob_{bit%4}')
            assert p9out[ffs[f['B']]['d']]==(dest,f'dob_{bit}')
            verify_lut(f['f'],[f[k]for k in 'ABCDE'],lambda a,b,c,d,e:1-(e if d else a if c else b))
            final=f['f']
            dsp=one(qdst[one(qdst[final])])
        rows.append((ci,'AB'[side],bit,ci*8+side*16+bit,q,q[:-2]+'A'+str(int(q[-1])//3),
                     first,mux['D'],mux['f'],mux['C'],mux['B'],' '.join(reversed(seq[:-1])),
                     cross,cp,cw,m['f'],routed,dest,dp,fifo_ff,fs,fp,final,dsp))
    assert len(rows)==len(sample)==len(set(r[6] for r in rows))==32
    assert sorted(r[3] for r in rows)==list(range(32))
    return sorted(rows,key=lambda r:r[3])

def warmup():
    # L098 starts at 0 and stops when bit 29 first reaches one.
    signals=[cells[9,y,n][k] for y in range(51,55) for n in range(4,8) for k in 'AB'][1:-1]
    assert signals[-1]=='x9y55.Q6' and len(set(signals))==len(signals)==30
    assert all((ffs[q]['ce'],ffs[q]['reset'],ffs[q]['sr'],ffs[q]['disgsr'])==('x21y58.F6','0','0','0')for q in signals)
    verify_lut('x21y58.F6',[signals[-1]],lambda a:1-a)
    ds=[ffs[q]['d'] for q in signals]
    for v in [0,*[1<<i for i in range(30)],*[(1<<i)-1 for i in range(1,31)]]:
        result=eval_subcircuit(ds,{q:v>>i&1 for i,q in enumerate(signals)},lut,{},cells,[(9,51,54)])
        assert sum(result[d]<<i for i,d in enumerate(ds))==(v+1)%(1<<30)
    return signals

def controls():
    def probe(r1,r2,r4,r9,r8b,ready):
        host={1:r1,2:r2,4:r4,9:r9,0x8b:r8b}
        state={q:host[a]>>i&1 for (a,i),q in regs.items() if a in host}
        state['x9y55.Q6']=ready
        ev=combinatorial(state)
        roll=int(r1>=22 and not r2&128)
        assert ev('x30y52.Q4')==roll
        assert ev('x29y50.F2')==int(roll and ready and bool(r9&16))
        assert ev('x29y51.F4')==int(r1==6)
        assert ev('x33y57.Q3')==int(r8b>=2 and r1!=6)
        assert ev('x35y44.Q5')==int((r4>>6 in [1,2]) and r1<6)
        p,h,l,m=(r4>>i&1 for i in (7,6,1,0))
        assert ev('x1y49.Q4')==int((p and not h and l) or (h and m))
        assert ev('x3y55.Q0')==int((not p and h and m) or (p and l))
        return ev
    for t,b,flags,z,ready in product(range(32),[0,128],[*range(0,256,64)],[0,16],[0,1]):
        probe(t,b,flags,z,1,ready)
    for r8b in range(256):
        for t in [6,14]:probe(t,0,0,0,r8b,1)
    for r4 in range(256):probe(1,0,r4,0,0,0)
    em=Emu()
    div=read('acquisition_dividers')
    rows=[]
    for t in range(31):
        assert em.run(DISPATCH,0x8a,mem={S+1:word(t,1)},limit=100000)=='ret'
        hi,lo=[int(x.split()[1],16) for x in reversed(em.text().split('|'))]
        for h,r02,r09 in product([64,128,192],[0,128],[0,16]):
            v=probe(t,r02,h,r09,hi,1)
            src='DQ_B' if v('x33y57.Q3') else 'FIFO' if v('x35y44.Q5') else (
                'ED54/55 via ED52/53' if v('x29y50.F2') else 'DQ via ED52/53')
            rows.append((t,int(div[t]['period_clk0']),h>>6,r02>>7,r09>>4,hex(lo),hex(hi),hi*256+lo,
                         v('x30y52.Q4'),v('x29y50.F2'),v('x35y44.Q5'),v('x33y57.Q3'),src))
    return rows
def main():
    rows=lanes()
    write('lanes','logical_ch phase bit canonical_bit pad_in pad_out ce_q select04 mux04 input0 input1 delay_ff_in_to_out cdc_site cdc_port cdc_ff mux_roll paired_ff paired_site paired_port fifo_ff fifo_site fifo_port mux_post post_ff',rows)
    print('32 CE → DQ serial paths, each +7 CLK0 FF, 32 paired returns and FIFO inputs, 16 final muxes at DQ_B')
    print('L098',len(warmup()),'bits. Ready after 2^29 CLK0 rising edges from zero')
    ctl=controls()
    write('modes','base div_L125 reg04_76 reg02_7 reg09_4 SPI8A SPI8B value8AB roll bypass_DQ_ED52_53 fifo_sel direct_sel final_source',ctl)
    print(len(ctl),'paths tested with stock 0x8A dispatcher after L098')
if __name__=='__main__':main()
