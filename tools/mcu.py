#!/usr/bin/env python3
"""Traces do aplicativo original estritamente em memória. Cortex-M33, não conecta periféricos.
VA = 0x12000 + deslocamento APP. Referências públicas de Synwit e giray.
Uso: .venv/bin/python tools/mcu.py [cmd ...]"""
from fpga import *
from versions import descriptors
import capstone as cs
from unicorn import Uc,UcError,UC_ARCH_ARM,UC_MODE_MCLASS,UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_BLOCK,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE,UC_PROT_READ,UC_PROT_EXEC
from unicorn.arm_const import *
from collections import Counter,defaultdict
import re
FULL=next((BASE/'firmware').glob('2D15P*.bin')).read_bytes()
_,OFF,APP=next(i for i in descriptors(FULL) if i[0].startswith('APP'))
OUT=BASE/'reconstruction/mcu'
VA=0x12000
BIAS=VA-OFF
END=0xfe00
SPI=0x40044000;GPIO=0x40004000
S=0x20000198
DISPATCH=0x14e68;MULTI=0x18d24
MD=cs.Cs(cs.CS_ARCH_ARM,cs.CS_MODE_THUMB|cs.CS_MODE_MCLASS)
def dis(start,n,offset=True):
    if offset:start+=BIAS
    for i in MD.disasm(APP[start-VA:start-VA+n],start):yield i
def printdis(start,n,offset=True):
    for x in dis(start,n,offset):print(f'{x.address-BIAS:05x} {x.mnemonic} {x.op_str}')
def word(val,k=4):return int(val%(1<<(k*8))).to_bytes(k,'little')
def readword(arr,offset):return int.from_bytes(arr[offset:offset+4],'little')
def ad(i):return hex(i-BIAS) if VA<=i<VA+len(APP) else hex(i)
R=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12)
class Emu:
    def __init__(self,app=APP,trace=False,ramtrace=True):
        u=self.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M33)
        u.mem_map(0,0x100000,UC_PROT_READ|UC_PROT_EXEC)
        u.mem_write(VA,app)
        u.mem_map(0x20000000,0x80000)
        u.mem_map(0x40000000,0x100000)
        u.mem_map(0xe000e000,0x2000)
        u.mem_map(0x80000000,0x800000)
        u.mem_map(0x88000000,0x1000)
        u.mem_write(0x40043804,word(1)) # UART3 TX-ready (saída de diagnóstico)
        u.mem_map(0x70000000,0x100000)
        u.mem_write(GPIO,word(0x8))
        u.mem_write(SPI+8,word(0x000e))
        u.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20)
        u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        u.reg_write(UC_ARM_REG_SP,0x2000fb30)
        u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,self.mem,begin=0x40000000,end=0x400fffff)
        if ramtrace:u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,self.mem,begin=0x20000000,end=0x2000cfff)
        if trace:u.hook_add(UC_HOOK_CODE if trace=='code' else UC_HOOK_BLOCK,self.block)
        self.ctx=u.context_save()
        self.resetlog()
        self.hooks={}
    def resetlog(self):
        self.traffic=[];self.memlog=[];self.blocks=[];self.spilog=[];self.reged=[];self.reads=0
    def block(self,u,pc,size,ud):
        if len(self.blocks)<15000:self.blocks.append([pc,size,*[u.reg_read(i)for i in R[:5]]])
    def mem(self,u,access,addr,size,value,ud):
        pc=u.reg_read(UC_ARM_REG_PC)
        wr=access==UC_MEM_WRITE
        if not wr:
            if addr==SPI+4:
                if callable(self.rx):val=self.rx(self)
                else:val=self.rx[self.reads%len(self.rx)]
                self.reads+=1
                u.mem_write(addr,word(val,size))
            if addr==SPI+8 and self.ready:u.mem_write(addr,word(14))
            value=int.from_bytes(u.mem_read(addr,size),'little')
        op='W' if wr else 'R'
        x=(pc,op,addr,size,value)
        if addr<0x40000000:
            if len(self.memlog)<4096:self.memlog.append(x)
        elif len(self.traffic)<4096:
            self.traffic.append(x)
            if addr==SPI+4 or (addr==GPIO and wr):self.spilog.append(x)
    def run(self,pc,*args,mem=None,rx=(0,),limit=15000,ready=True,init=True,stop=END):
        u=self.u
        self.resetlog()
        u.context_restore(self.ctx)
        self.rx=rx;self.ready=ready
        if init:
            u.mem_write(0x20000000,b'\0'*0x10000)
            u.mem_write(GPIO,word(8))
        for addr,value in (mem or {}).items():u.mem_write(addr,value if isinstance(value,bytes) else word(value))
        u.reg_write(UC_ARM_REG_LR,END|1)
        for r,v in zip(R,args):u.reg_write(r,v)
        err=''
        try:u.emu_start(pc|1,stop,count=limit)
        except UcError as ex:err=str(ex)
        self.pc=u.reg_read(UC_ARM_REG_PC);self.r0=u.reg_read(R[0])
        self.status='ret' if self.pc==stop else (err or 'limit')+'@'+ad(self.pc)
        return self.status
    def transfers(self):
        trans=[];frame=None
        for pc,op,addr,size,val in self.spilog:
            if op!='W':continue
            if addr==GPIO:
                if val&8:
                    frame=None
                else:
                    frame=[];trans.append(frame)
            if addr==SPI+4:
                if frame is None:frame=[];trans.append(frame)
                frame.append((pc-BIAS,val))
        return [item for item in trans if item]
    def log(self):
        return dict(status=self.status,r0=self.r0,pc=self.pc,frames=self.transfers(),memory=self.memlog,spi=self.spilog,blocks=self.blocks)
    def text(self):
        return '|'.join(' '.join('%02X'%v for pc,v in f)for f in self.transfers())
def base_runs():
    OUT.mkdir(exist_ok=True,parents=True)
    em=Emu(trace=True)
    results=[]
    for k in range(256):
        em.run(DISPATCH,k)
        results.append(dict(cmd=k,**em.log()))
    save(OUT/'probes.json',results)
    print(Counter(r['status'] for r in results).most_common(12))
    print('transfers',Counter(sum(map(len,r['frames']))for r in results))
    print('multi',[(hex(r['cmd']),len(r['frames']),sum(map(len,r['frames'])))for r in results if sum(map(len,r['frames']))>3][:20])
if __name__=='__main__':
    if len(sys.argv)==1:base_runs()
    else:
        e=Emu(trace=True)
        for k in sys.argv[1:]:
            e.run(DISPATCH,int(k,0))
            print(k,e.status,e.text()[:76],len(e.blocks),'reads',[(hex(a-S),s)for p,o,a,s,v in e.memlog if o=='R'][:10])
