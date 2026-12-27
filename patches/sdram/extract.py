"""Gera Verilog estrutural e simulador C para um recorte fechado da malha v0.7."""
import ctypes
import subprocess
import tempfile
from pathlib import Path
from fabric07 import ff, gate, clk, cone, deps, topo, vec, val, Counter

def label(q):
    return {'0':'gnd','1':'vcc','?':'tri_high'}.get(q,q.replace('.','_').replace('~','n_'))

class Circuit:
    """Portas em listas LSB-first. A amostragem dos probes é anterior à borda."""
    def __init__(self, name, inputs, outputs, domains=(0,), expose=False):
        self.name=name
        self.inputs=inputs.copy()
        self.outputs=outputs.copy()
        flat=lambda d:[q for a in d.values() for q in a]
        stops=flat(inputs)
        assert len(stops)==len(set(stops))
        qs,front,c=cone(flat(outputs),stops,clocks=set(domains))
        missing=sorted(front-set(stops))
        if missing and not expose:
            raise ValueError(f'Fronteiras não mapeadas ({len(missing)}): {missing}')
        if missing:self.inputs['other']=missing
        self.unused=set(stops)-front
        self.qs=sorted(qs)
        self.index={q:i for i,q in enumerate(self.qs)}
        self.domains=sorted({(clk(q),ff[q]['edge']) for q in self.qs})
        self.logic=topo(flat(outputs)+[p for q in self.qs for p in deps(q)],flat(self.inputs)+self.qs)
        assert set(self.logic)==c
        self.stats=dict(ff=len(qs),comb=len(c),domains=dict(Counter(f'{clk(q)}_{ff[q]["edge"]}' for q in self.qs)),
                        frontier=len(front),other=missing)
        assert all(ff[q]['latch']==ff[q]['shift']=='0' for q in self.qs)
        self.gates={q:gate(q) for q in self.logic}

    def rtl(self):
        ports=[f'input wire clk{i}' for i in sorted(set(k[0] for k in self.domains))]
        for kind,d in [('input',self.inputs),('output',self.outputs)]:
            ports += [f'{kind} wire [{len(v)-1}:0] {k}' for k,v in d.items()]
        lines=['// Generated from the v0.7 capture. See patches/sdram/extract.py.',
               '// Coordinates refer to PLBs. Initialization models GSR, ports stop at pre-IOB signals.',
               f'module {self.name}(\n    '+',\n    '.join(ports)+'\n);']
        for k,v in self.inputs.items():
            lines.extend(f'wire {label(q)} = {k}[{i}];' for i,q in enumerate(v))
        for q in self.qs:
            r=ff[q]
            assert r['disgsr']=='0'
            lines.append(f"reg {label(q)} = 1'b{r['reset']};")
        for q,(tbl,pins) in self.gates.items():
            n=1<<len(pins)
            if not pins:
                lines.append(f"wire {label(q)} = 1'b{tbl};")
            elif n==2:
                lines.append(f"wire {label(q)} = {'' if tbl==2 else '~'}{label(pins[0])};")
            else:
                sel='{'+','.join(map(label,reversed(pins)))+'}'
                lines.append(f"localparam [{n-1}:0] tt_{label(q)} = {n}'h{tbl:x};")
                lines.append(f"wire {label(q)} = tt_{label(q)}[{sel}];")
        for q in self.qs:
            r=ff[q]
            d,ce,sr=deps(q)
            edge='pos' if r['edge']=='rise' else 'neg'
            extra=f' or posedge {label(sr)}' if sr!='0' and r['sync']=='0' else ''
            lines.append(f'always @({edge}edge clk{clk(q)}{extra})')
            if sr!='0':
                lines.append(f"    if ({label(sr)}) {label(q)} <= 1'b{r['reset']};")
            cond=('else ' if sr!='0' else '')+(f'if ({label(ce)}) ' if ce!='1' else '')
            lines.append(f'    {cond}{label(q)} <= {label(d)};')
        for k,v in self.outputs.items():
            lines.append('assign '+k+' = {'+','.join(map(label,reversed(v)))+'};')
        lines.append('endmodule\n')
        return '\n'.join(lines)

    def csource(self):
        ni=len(self.inputs)
        no=len(self.outputs)
        assert all(len(a)<=32 for d in (self.inputs,self.outputs) for a in d.values())
        lines=['#include <stdint.h>',
            'void run(uint8_t *s, const uint32_t *in, uint32_t *out, const uint32_t n) {',
            f' for (unsigned i=0; i<n; ++i, in+={ni+1}, out+={no}) {{',
            '  const uint32_t edges=in[0];']
        for i,q in enumerate(self.qs):lines.append(f'  const unsigned {label(q)}=s[{i}];')
        for j,vs in enumerate(self.inputs.values(),1):
            for bit,q in enumerate(vs):
                lines.append(f'  const unsigned {label(q)}=(in[{j}]>>{bit})&1u;')
        for q,(table,pins) in self.gates.items():
            shift='|'.join(f'({label(a)}<<{i})' for i,a in enumerate(pins))
            rhs=str(table) if not pins else f'({table}u>>({shift}))&1u'
            lines.append(f'  const unsigned {label(q)}={rhs};')
        for j,v in enumerate(self.outputs.values()):
            lines.append(f'  out[{j}]='+'|'.join(f'({label(q)}<<{i})' for i,q in enumerate(v))+';')
        for i,q in enumerate(self.qs):
            d,ce,sr=deps(q)
            mask=self.mask(clk(q),ff[q]['edge'])
            edge=f'(edges&{mask}u)'
            guard=edge if ff[q]['sync']=='1' or sr=='0' else f'({edge}||{label(sr)})'
            lines.append(f"  if ({guard}) s[{i}]={label(sr)}?{ff[q]['reset']}:({label(ce)}?{label(d)}:{label(q)});")
        return '\n'.join(lines+[' }','}'])

    @staticmethod
    def mask(domain,edge='rise'):
        return 1<<(domain+(edge=='fall')*16)

    def compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'sim.so'
            subprocess.run(['cc','-O2','-fPIC','-shared','-xc','-','-o',dest],input=self.csource(),text=True,check=True)
            self.lib=ctypes.CDLL(str(dest))
        self.lib.run.argtypes=[ctypes.c_void_p]*3+[ctypes.c_uint32]
        self.lib.run.restype=None
        self.reset()
        return self

    def reset(self, override=None):
        import numpy as np
        self.state=np.array([int(ff[q]['reset']) for q in self.qs],dtype=np.uint8)
        for k,v in (override or {}).items():self.state[self.index[k]]=v

    def run(self,n,edges=None,**data):
        import numpy as np
        if not hasattr(self,'lib'):self.compile()
        assert not data.keys()-self.inputs.keys()
        if edges is None:
            if len(self.domains)!=1:raise ValueError('Informe a sequência de bordas')
            edges=self.mask(*self.domains[0])
        values=np.empty((n,len(self.inputs)+1),dtype=np.uint32)
        values[:,0]=edges
        for j,k in enumerate(self.inputs,1):
            values[:,j]=data.get(k,0)
        result=np.empty((n,len(self.outputs)),dtype=np.uint32)
        self.lib.run(self.state.ctypes.data,values.ctypes.data,result.ctypes.data,n)
        return {k:result[:,i] for i,k in enumerate(self.outputs)}
