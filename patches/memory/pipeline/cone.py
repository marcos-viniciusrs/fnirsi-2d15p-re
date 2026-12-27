"""Build a Boolean network from the active LUT pins and carry edges, with explicit cut points."""
from functools import lru_cache
from pathmap import cells,lut,fx,ffs,Counter

def inv(q):
    return q[1:] if q.startswith('~') else '~'+q

@lru_cache(None)
def reduced(pins,init):
    unique=list(dict.fromkeys(p for p in pins if p not in ['?','0','1']))
    table=[]
    for v in range(1<<len(unique)):
        state={'0':0,'1':1,'?':1,**{p:v>>i&1 for i,p in enumerate(unique)}}
        table.append((init>>sum(state[p]<<i for i,p in enumerate(pins)))&1)
    indices=[i for i in range(len(unique)) if any(x!=table[j^(1<<i)] for j,x in enumerate(table))]
    result=sum(table[sum((v>>b&1)<<i for b,i in enumerate(indices))]<<v for v in range(1<<len(indices)))
    return tuple(unique[i]for i in indices),result

def gate(q):
    if q.startswith('~'):return (q[1:],),1
    tag,sep,base=q.partition(':')
    if not sep:base=q;tag=''
    if q=='?' or q=='1':return (),1
    if q=='0':return (),0
    if base not in lut and base not in fx:return None
    isfx=base in fx
    r=(fx if isfx else lut)[base]
    x,y,n=(int(r[k]) for k in ('x','y','n'))
    is_l=n>=4
    a,b,c,d,e,m=[r[k]for k in ['A','B','C','D','E','MI']]
    lf,lg=[int(r[k],16) for k in ('initf','initg')]
    f,g=r['f'],r['fx']
    mi=m if r['sel_mi']=='1' else c
    d4=e if r['sel_e']=='1' else d
    if r['ram']=='1' and not is_l:return None
    if r['cy']=='1':
        if tag=='prop':return reduced((a,b,c,d4)if isfx else (a,b,mi,d),lg if isfx else lf)
        if tag=='gen':return reduced((a,b),lg if isfx else lf)
        prev=cells.get((x,y-(n%4==0),n-1 if n%4 else n+3))
        ci='0' if not prev or prev['cy']=='0' else ('co:'+prev['fx' if is_l else 'f'])
        if isfx and is_l:ci='co:'+f
        if isfx and not is_l:return ('co:'+f,),2
        if tag=='co':return reduced(('gen:'+base,ci,'prop:'+base),0xca)
        assert not tag
        return reduced((ci,'prop:'+base),6)
    assert not tag
    if isfx:
        mode=int(r['fxmode'])
        if is_l and mode==1:return reduced((a,b,c,d4),lg)
        if (is_l and mode==3)or(not is_l and mode==1):
            assert n%2==0,base
            return reduced((f,cells[x,y,n+1]['f'],m),0xca)
        raise ValueError(('Unsupported FX',q,r))
    if r['lut5']=='1' and lg!=lf:
        assert r['sel_mi']==r['sel_e']=='0',r
        return reduced((a,b,c,d,e),lf|(lg<<16))
    return reduced((a,b,mi,d),lf)

class Cone:
    def __init__(self,outputs,cut=(),replace=None):
        self.cut=set(cut)
        self.replace=replace or {}
        self.outputs=tuple(dict.fromkeys(outputs))
        self.external={}
        self.gates={}
        self._stack=set()
        for q in self.outputs:self.add(q)
    def add(self,q):
        if q in self.external or q in self.gates:return
        if q in self._stack:raise ValueError(('cycle',q))
        self._stack.add(q)
        pair=self.replace[q] if q in self.replace else None if q in self.cut else gate(q)
        if pair is None:
            self.external[q]=True
        else:
            args,truth=pair
            for c in args:self.add(c)
            self.gates[q]=(args,truth)
        self._stack.remove(q)
    def compiled(self):
        """Compile a straight-line evaluator with inputs in the state dict."""
        ids={q:f'v{k}'for k,q in enumerate([*self.external,*self.gates])}
        code=['def step(s):']
        for q in self.external:code.append(f' {ids[q]}=s[{q!r}]')
        for q,(args,truth) in self.gates.items():
            if len(args)==0:rhs=str(truth)
            elif len(args)==1:rhs=ids[args[0]] if truth==2 else '1-'+ids[args[0]]
            else:
                ix='+'.join(f'({ids[z]}<<{i})' for i,z in enumerate(args))
                rhs=f'({truth}>>({ix}))&1'
            code.append(f' {ids[q]}={rhs}')
        code.append(' return {'+','.join(repr(q)+':'+ids[q]for q in self.outputs)+'}')
        namespace={}
        exec('\n'.join(code),namespace)
        return namespace['step']
    def normal(self,src):
        return self.compiled()(src)
