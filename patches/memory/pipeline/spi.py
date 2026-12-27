"""Mode-3 SPI bit transactions against 79 extracted FFs including the line buffer reader."""
from pathmap import read,write,ffs,clk,dq,p9,json,DAT,Counter,lut
from cone import Cone
import random
from functools import lru_cache
cs={q:r for q,r in ffs.items() if clk[r['clock']]=='7'}
tx=json.loads((DAT/'spi_tx_expressions.json').read_text())
tx_stages=tx['stages']
cmd=tx['cmd_lsb_first']
p=p9['x8y27.EMB1']
line_addr=[p[f'addrb_{i}'] for i in range(3,13)]
line_data=[p[f'dob_{i}'] for i in range(8)]
rise={q:r for q,r in cs.items() if r['edge']=='rise'}
fall={q:r for q,r in cs.items() if r['edge']=='fall'}
outputs=[r[k] for r in rise.values() for k in ('ce','sr','d')]+line_addr+['x34y32.F7']
fall_outputs=[r[k]for r in fall.values() for k in ('ce','sr','d')]
MOSI,MISO,CS='x29y0.Q1','x34y32.F7','x31y0.Q1'
linesel='x9y6.F0'
active={q:0 for q in Cone([linesel]).external}
active['x9y4.Q2']=1
assert Cone([linesel]).normal(active)[linesel]==1

def word(state,keys):return sum(state[k]<<i for i,k in enumerate(keys))

def ffstep(s,group,values):
    # FF enables use pre-edge state. All RHS terms were evaluated together.
    for q,r in group.items():
        if values[r['sr']]:s[q]=int(r['reset'])
        elif values[r['ce']]:s[q]=values[r['d']]

class Spi:
    def __init__(self,replace=None):
        self.net=Cone(outputs,replace=replace)
        self.r=self.net.compiled()
        self.f=Cone(fall_outputs,replace=replace).compiled()
        self.external=list(q for q in self.net.external if q not in cs and q in ffs)
    def transact(self,cmd_byte,length=8,line=bytes(1024),ext=None,trace=False,read_delay=1):
        s=dict.fromkeys(self.net.external,0)
        s.update(active)
        if ext:s.update(ext)
        s.update({q:int(r['reset']) for q,r in cs.items()})
        s[CS]=0
        s['x1y13.Q4']=1
        incoming=0
        txloads=[]
        addrloads=[]
        adrpipe=[0]*(read_delay-1)
        selected=[]
        for cycle in range(8*length):
            s[MOSI]=(cmd_byte>>(7-cycle))&1 if cycle<8 else 1
            ffstep(s,fall,self.f(s))
            out=self.r(s)
            incoming=(incoming<<1)|out[MISO]
            adr=word(out,line_addr)
            if out['x18y40.F2']:txloads.append(cycle)
            if s['x1y30.Q4']:addrloads.append((cycle,adr))
            if trace and (cycle<24 or out['x18y40.F2']):
                print(cycle,hex(word(s,cmd)),out['x7y36.F5'],out['x18y40.F2'],adr,word(s,line_data),hex(word(s,tx_stages)),out[MISO])
            if s['x9y6.Q0']:
                adrpipe.append(adr)
                v=line[adrpipe.pop(0)]
                for i,q in enumerate(line_data):s[q]=(v>>i)&1
            ffstep(s,rise,out)
        assert word(s,cmd)==cmd_byte
        return incoming.to_bytes(length,'big'),txloads,addrloads
