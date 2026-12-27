"""EG4S20 v0.7. Extrai funções dos cones de controle sem tratar um FF desconhecido como zero.

Trabalha nos limites de Q/IO. A ordem dos pinos e os modos de carry seguem
eg_phy_{m,l}slice. As redes ausentes de uma entrada LUT são tri1. Interfaces
DISRAM de dados e primitivas fora dos PLBs são terminais explícitos.
"""
from pathlib import Path
from functools import lru_cache
from collections import defaultdict, Counter
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from sim_validate import load_v07_netlist, OUT_V07 as SRC

OUT = SRC / 'memory'
OUT.mkdir(exist_ok=True)

def read(name):
    with (SRC / name).open() as f:
        return list(csv.DictReader(f))

def save(name, header, rows):
    with (OUT / name).open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)

ff, les, lut, fx, cell = load_v07_netlist()
nets = {r['source']:r['sinks'] for r in json.loads((SRC/'refined/nets.json').read_text())}
rx = {(int(r['addr'],16),int(r['bit'])):r['q'] for r in read('spi_write_truth.csv')}
tx = json.loads((SRC/'spi_tx_expressions.json').read_text())
clkid = {r[k]:int(r['domain'][3]) for r in read('clocks.csv') for k in ('m_sig','l_sig')}
def clk(q):
    return clkid[ff[q]['clock']]
def spiw(addr, nbits):
    return [rx[addr+i//8,i%8] for i in range(nbits)]
def spir(addr, nbytes=4):
    # From the selector of x34y32.F7, see patches/acquisition/measure.py
    bits = []
    for cmd in reversed(range(addr, addr+nbytes)):
        for index in (4,2,3,1,7,5,6,0):
            expr = tx['expressions'][f'0x{cmd:02X}'][index]
            while isinstance(expr, list) and expr[0]=='not' and expr[1][0]=='not':
                expr = expr[1][1]
            assert isinstance(expr,(int,str)), expr
            bits.append(str(expr))
    return bits

def vec(bits, value):
    return {q:(value>>i)&1 for i,q in enumerate(bits)}
def val(bits, state):
    return sum((int(q) if q in ('0','1') else state[q])<<i for i,q in enumerate(bits))
def reg(q):
    return q.lstrip('~') in ff
def deps(q):
    r=ff[q]
    return (r['d'], r['ce'], r['sr'])

chains={}
previous={}
for c in read('carry_chains.csv'):
    x,y,n,count = [int(c[k]) for k in ('x','y_start','n_start','les')]
    cc = [cell[x,y+(n%4+i)//4,n//4*4+(n+i)%4] for i in range(count)]
    assert int(cc[-1]['n'])==int(c['n_end']) and int(cc[-1]['y'])==int(c['y_end'])
    chains[c['chain_id']] = cc
    last = '0'
    for r in cc:
        assert r['cy']=='1'
        previous[r['f']] = last
        last = r['f']+'co'
        if int(r['n'])>=4:
            previous[r['fx']] = last
            last = r['fx']+'co'

def bus(cid, pins='AB', width=None, skip=1):
    v = [r[k] for r in chains[cid] for k in pins]
    return v[skip:skip+width] if width is not None else v[skip:]
def sums(cid,n):
    return bus(cid,('f','fx'),n)

def reduce_func(init, pins):
    """Retira constantes, pinos duplicados e entradas indiferentes de uma LUT."""
    args=tuple(dict.fromkeys(k for k in pins if k not in ('0','1','?')))
    idx=[args.index(k) if k in args else -1 if k=='0' else -2 for k in pins]
    result=0
    for x in range(1<<len(args)):
        v=sum((((x>>i)&1) if i>=0 else int(i==-2))<<bit for bit,i in enumerate(idx))
        result |= ((init>>v)&1)<<x
    for j in range(len(args)-1,-1,-1):
        stride=1<<j
        mask=(1<<stride)-1
        if all(((result>>i)^(result>>(i+stride)))&mask==0
               for i in range(0,1<<len(args),2*stride)):
            result=sum(((result>>(2*i))&mask)<<i for i in range(0,1<<(len(args)-1),stride))
            args=args[:j]+args[j+1:]
    return result,args

@lru_cache(None)
def gate(name):
    """Retorna (tabela, argumentos em ordem LSB), ou None se for limite do cone."""
    if name.startswith('~'):
        return 1,(name[1:],)
    if name in ('0','1','?'):
        return (int(name!='0'),())
    if name in ff:
        return None
    # Nomes locais auxiliares de carry e de LUT dupla.
    tag = name[-2:] if name.endswith(('co','pr','ge','lf','lg')) else ''
    core = name[:-2] if tag else name
    is_fx = '.FX' in core
    r = lut.get(core.replace('.FX','.F'))
    if not r:
        m = re.fullmatch(r'x(\d+)y(\d+)\.FX?(\d)',core)
        r = cell.get(tuple(map(int,m.groups()))) if m else None
    if not r:
        # cells.lift omite a segunda metade M sem INIT nem saída própria.
        # O primeiro FX ainda pode selecionar esta LUT constante.
        if m and not is_fx:
            x,y,n=map(int,m.groups())
            other=cell.get((x,y,n-1),{})
            if n in (1,3) and other.get('fxmode')=='1' and other['ram']=='0':
                return 0,()
        return None
    ms = int(r['n'])<4
    if ms and r['ram']=='1' and int(r['initf'],16)==0:
        return None
    a,b,c,d,e,mi = (r[k] for k in ('A','B','C','D','E','MI'))
    f = (int(r['initf'],16),(a,b,mi if r['sel_mi']=='1' else c,d))
    g = (int(r['initg'],16),(a,b,c,e if r['sel_e']=='1' else d))
    if r['cy']=='1':
        if is_fx and ms:
            if r['fxmode']=='1':return 2,(r['f']+'co',)
            return None
        func,ins = g if is_fx else f
        if tag=='pr':return reduce_func(func,ins)
        if tag=='ge':return reduce_func(func&15,ins[:2])
        if tag=='co':return reduce_func(0xca,(core+'ge',previous[core],core+'pr'))
        return reduce_func(6,(core+'pr',previous[core]))
    if is_fx:
        if r['fxmode']!='1':return None
        if not ms:return reduce_func(*g)
        assert int(r['n'])%2==0
        return reduce_func(0xca,(r['f'],r['f'][:-1]+str(int(r['n'])+1),mi))
    if r['lut5']=='1' and not ms:
        if tag=='lf':return reduce_func(*f)
        if tag=='lg':return reduce_func(*g)
        if f != g:
            return reduce_func(0xca,(core+'lf',core+'lg',e))
    return reduce_func(*f)

def inputs(q):
    rule=gate(q)
    return rule[1] if rule else ()

@lru_cache(None)
def support(q):
    rule=gate(q)
    if not rule:return frozenset((q,))
    return frozenset(x for p in rule[1] for x in support(p))

def topo(targets, stops=()):
    known=set(stops)
    order=[]
    def visit(q):
        if q in known:return
        known.add(q)
        for a in inputs(q):visit(a)
        order.append(q)
    for t in targets:visit(t)
    return order

def cone(targets, stops=(), clocks=None):
    """Fecha a realimentação e identifica as fronteiras do recorte."""
    stops=set(stops)
    seen=set()
    frontier=set()
    todo=list(targets)
    while todo:
        q=todo.pop()
        if q in seen or q in frontier:continue
        if q in stops or (q in ff and clocks is not None and clk(q) not in clocks):
            frontier.add(q)
        elif q in ff:
            seen.add(q)
            todo.extend(deps(q))
        elif gate(q) is None:
            frontier.add(q)
        else:
            seen.add(q)
            todo.extend(inputs(q))
    return seen & ff.keys(), frontier, seen - ff.keys()

def evaluate(targets, state):
    out=dict(state)
    for q in topo(targets, state):
        table,args=gate(q) or (None,None)
        if table is None:raise KeyError(q)
        out[q]=(table>>sum(out[k]<<i for i,k in enumerate(args)))&1
    return out

def transition(qs, state):
    out=evaluate([x for q in qs for x in deps(q)],state)
    return {q:int(ff[q]['reset']) if out[s] else out[d] if out[e] else state[q]
            for q in qs for d,e,s in [deps(q)]}

def formula(q,stop=(),depth=10):
    if depth==0 or q in stop or gate(q) is None:return q
    t,args=gate(q)
    a=[formula(x,stop,depth-1) for x in args]
    if not a:return str(t)
    if len(a)==1:return ('!' if t==1 else '')+a[0]
    if t==202 and len(a)==3:return '('+a[2]+'?'+a[1]+':'+a[0]+')'
    if t==1<<(2**len(a)-1):return '('+'&'.join(a)+')'
    if t+2==1<<(2**len(a)):return '('+'|'.join(a)+')'
    if t==1:return '!('+'|'.join(a)+')'
    if t==6 and len(a)==2:return '('+'^'.join(a)+')'
    return f'{t:X}('+','.join(a)+')'

def zlogic(targets, stops=None):
    import z3 as z
    d={} if stops is None else dict(stops)
    for name in topo(targets,d):
        rule=gate(name)
        if rule is None:
            d[name]=z.Bool(name)
            continue
        init,args=rule
        choices=[z.BoolVal(bool(init>>i&1)) for i in range(1<<len(args))]
        for k in args:choices=[z.If(d[k],b,a) for a,b in zip(choices[::2],choices[1::2])]
        d[name]=z.simplify(choices[0])
    return d

if __name__=='__main__':
    for cid in ['L219','L226','L247']:
        qs=bus(cid,width=21)
        print(cid,clk(qs[0]),deps(qs[0]))
        for n in [0,1,24999,49999,999999,1999999,2097151]:
            assert val(sums(cid,21),evaluate(sums(cid,21),vec(qs,n)))==(n+1)%2097152
    for q in ['x26y65.Q6','x23y58.Q0','x27y56.Q2','x26y57.Q3']:
        print(q,'=',formula(ff[q]['d']))
