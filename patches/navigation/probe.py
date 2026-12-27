"""Rastreamento de campos e chamadas de navegação em imagens APP com Cortex-M33 emulado."""
from pathlib import Path
import sys, re, csv, struct, functools
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'tools'))
from mcu import (Emu, VA, APP, BIAS, S, OFF, OUT, MD, R, UC_ARM_REG_PC, UC_ARM_REG_LR, UC_HOOK_CODE,
                 word, DISPATCH)
from versions import load, descriptors

def apps():
    for ver, fw in load():
        if not ver.startswith("2."):
            continue
        _, base, app = next(e for e in descriptors(fw) if e[0].startswith("APP"))
        assert base == OFF
        yield ver, app

def disassemble(app):
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
    md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
    md.skipdata=True
    return md.disasm_lite(app[0x1a8:0x46a00], VA+0x1a8)

def xrefs(app):
    """Possíveis acessos diretos PC-local, propagação linear sem resolver junções de fluxo."""
    const={}
    push=0
    for va, size, op, expr in disassemble(app):
        off=va-BIAS
        if op.startswith('push') and 'lr' in expr:
            push=off
            const.clear()
        if op.startswith(('ldr','str','ldm','stm','vldr','vstr')):
            match=re.search(r'\[(\w+)(?:, #(-?(?:0x[\da-f]+|\d+)))?\]',expr)
            if match:
                reg=match.group(1)
                value,site=const.get(reg,(-1,0))
                ea=value+int(match.group(2) or '0',0)
                if S<=ea<S+0x450 and value>=S-0x40:
                    yield (ea-S,off,push,site,op,expr)
        parts=expr.split(', ')
        dst=parts[0]
        source=const.get(parts[1],None) if len(parts)>1 else None
        if op in ('bl','blx'):
            for r in ('r0','r1','r2','r3','ip','lr'):const.pop(r,None)
        elif op in ('movw','mov','mov.w','movs') and len(parts)==2 and parts[-1].startswith('#'):
            const[dst]=(int(parts[-1][1:],0),off)
        elif op=='movt' and dst in const:
            const[dst]=(const[dst][0]&0xffff | int(parts[-1][1:],0)<<16,off)
        elif op in ('mov','mov.w') and source is not None:
            const[dst]=source
        elif op in ('addw','subw','add.w','sub.w') and source is not None and len(parts)==3 and parts[-1].startswith('#'):
            const[dst]=(source[0]+(-1 if op.startswith('sub') else 1)*int(parts[-1][1:],0),source[1])
        elif not op.startswith(('b','str','vstr','stm','cmp','tst','cmn','cb','teq','it','push')):
            const.pop(dst,None)
            if op.startswith(('ldrd','umull','smull')):const.pop(parts[1],None)

def addr(app, pattern_start, size):
    needle=APP[pattern_start-OFF:pattern_start-OFF+size]
    if app.count(needle)!=1:raise ValueError((hex(pattern_start),app.count(needle)))
    return app.index(needle)+OFF

def send_target(app, location):
    instr=next(MD.disasm(app[location-OFF:location-OFF+4],location+BIAS))
    assert instr.mnemonic in ('bl','b.w'),(hex(location),instr.mnemonic,instr.op_str)
    return int(instr.op_str[1:],0)-BIAS

class Navigation:
    """Captura os dados enfileirados sem precisar inicializar as tarefas do RTOS."""
    def __init__(self, app=APP, trace=False):
        self.app=app
        self.em=Emu(app,trace)
        self.scale=addr(app,0x1fa20,30)
        self.pan=addr(app,0x1fe98,32)
        self.dispatch=addr(app,DISPATCH-BIAS,24)
        self.ui=send_target(app,self.scale+0x30)
        self.enqueue=send_target(app,self.scale+0x60)
        self.hooks={}
        self.hook(self.enqueue,self.on_queue)
        self.hook(self.ui,self.on_ui)
    def hook(self,offset,func):
        self.hooks[offset]=self.em.u.hook_add(UC_HOOK_CODE,func,begin=offset+BIAS,end=offset+BIAS)
    def on_queue(self,u,pc,size,ud):
        ptr=u.reg_read(R[1])
        self.commands.append((u.reg_read(UC_ARM_REG_LR)-BIAS-5,u.reg_read(R[0]),u.mem_read(ptr,1)[0]))
        u.reg_write(R[0],1)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    def on_ui(self,u,pc,size,ud):
        self.events.append(u.reg_read(R[0]))
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    def run(self,offset,*args,fields=None,init=True,**kwargs):
        self.commands=[]
        self.events=[]
        state={S:(OUT/'default_state.bin').read_bytes(),0x2000324c:1,0x20003250:2,0x20003254:3} if init else {}
        for k,v in (fields or {}).items():
            state[S+k]=v if isinstance(v,bytes) else word(v,1)
        return self.em.run(BIAS+offset,*args,mem=state,init=init,limit=200000,**kwargs)
    def read(self,off,n=1,signed=False):
        return int.from_bytes(self.em.u.mem_read(S+off,n),'little',signed=signed)
    def status(self):
        return (self.em.status,self.read(1),self.read(0x2f),self.read(0x20,8,True),[hex(x[2])for x in self.commands],self.events)

if __name__=='__main__':
    for v,app in apps():
        print(v)
        nav=Navigation(app)
        print(list(map(hex,(nav.scale,nav.pan,nav.dispatch,nav.ui,nav.enqueue))))
        for run in (0,1):
            nav.run(nav.scale,1,fields={1:16,0x2f:run,0x42b:16})
            print(nav.status())
            nav.run(nav.pan,1000,0,fields={1:16,0x2f:run,0x42b:16})
            print(nav.status())
