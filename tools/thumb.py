#!/usr/bin/env python3
"""Xrefs conservadores para o APP. Linhas fora do fluxo atingido são candidatos até confirmação."""
from mcu import *
from capstone.arm import *
import bisect
hdr=next((BASE/'repositories/ref/SWM341_Lib').rglob('SWM341.h'))
text=hdr.read_bytes().decode('latin1')
regions={i:int(v,16) for i,v in re.findall(r'#define\s+(A\w+_BASE)\s+(0x[0-9a-fA-F]+)',text)}
chips={regions[j]+int(n,16):k for k,j,n in re.findall(r'#define\s+(\w+)_BASE\s+\((A\w+_BASE)\s*\+\s*(0x[\da-fA-F]+)\)',text) if j in regions}
irq={int(i):k for k,i in re.findall(r'(\w+)_IRQn\s*=\s*(\d+)',text)}
def periph(v):
    base=v&~2047
    return chips.get(base,'?')+'+'+hex(v-base)
def scan():
    from capstone.arm_const import ARM_OP_IMM,ARM_OP_REG
    md=cs.Cs(cs.CS_ARCH_ARM,cs.CS_MODE_THUMB|cs.CS_MODE_MCLASS)
    md.skipdata=True
    data=APP[:0x46a00]
    direct=[]; refs=[];pushes=[];prev={};listing=[]
    for va,size,op,oper in md.disasm_lite(data[0x1a8:],VA+0x1a8):
        off=va-BIAS
        listing.append('%08x  %05x   %-8s %s\n'%(va,off,op,oper))
        if op in ('bl','b.w')and oper.startswith('#0x'):
            target=int(oper[1:],0)
            if VA<=target<VA+len(APP):direct.append((off,op,target-BIAS))
        if op.startswith('push') and 'lr' in oper:pushes.append(off)
        v=None
        if op in ('mov.w','movw','movt','movs')and ', #' in oper:
            r,n=oper.split(', #',1)
            if ',' in n:continue
            v=int(n,0)
            if op=='movt':
                q,lasti=prev.get(r,(0,-100))
                v=v<<16 | (q if 0<off-lasti<=46 else 0)
            else:prev[r]=(v,off)
        elif op in ('ldr','ldr.w')and ', [pc, #' in oper:
            r,n=oper.split(', [pc, #')
            v=readword(APP,((va+4)&~3)-VA+int(n.rstrip(']'),0))
        else:continue
        if (0x40000000<=v<0x40100000) or (0x20000000<=v<0x20010000) or (0x80000000<=v<0x81000000 and v!=0x80000000):
            refs.append((off,r,hex(v),periph(v) if v>>28==4 else 'RAM',op))
    (OUT/'linear.lst').write_text(''.join(listing))
    writecsv(OUT/'calls.csv',[dict(off=hex(a),op=op,target=hex(t))for a,op,t in direct])
    writecsv(OUT/'refs.csv',[dict(off=hex(a),reg=r,address=v,region=k,opcode=op)for a,r,v,k,op in refs])
    vectors=[]
    for i in range(1,106):
        addr=readword(APP,i*4)
        if not addr:continue
        if not VA<=addr<VA+len(APP):break
        off=(addr&~1)-BIAS
        x=next(dis(off,4),None)
        vectors.append(dict(vec=i,irq=i-16,name=irq.get(i-16,{1:'Reset',11:'SVC',14:'PendSV',15:'SysTick'}.get(i,'core')),
                            va=hex(addr&~1),offset=hex(off),thumb=addr&1,stub=int(bool(x and x.mnemonic=='b' and x.op_str=='#'+hex(addr&~1)))))
    writecsv(OUT/'vectors.csv',vectors)
    print('Vetor',len(vectors),'IRQs',[(row['name'],row['offset']) for row in vectors if not row['stub']])
    targets=Counter(t for a,op,t in direct)
    for t in [DISPATCH-BIAS,MULTI-BIAS]:
        print('call',hex(t),[hex(a)for a,o,b in direct if b==t])
    print('SPI',Counter(k for a,r,v,k,o in refs if k.startswith('SPI')))
    for k in ['SPI0+0x0','SPI0+0x4','SPI0+0x8','DMA+0x0']:
        spots=[hex(a) for a,r,v,z,o in refs if z==k and not 0x3e68<a<0x7eb0]
        print(k,len(spots),spots[:24])
if __name__=='__main__':scan()
