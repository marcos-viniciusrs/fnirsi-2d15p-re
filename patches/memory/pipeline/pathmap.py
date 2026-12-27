"""Shared netlist loader and structural queries for the v0.7 acquisition path."""
import csv,json,sys,re
from pathlib import Path
from collections import defaultdict,Counter,deque
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from sim_validate import load_v07_netlist,OUT_V07 as DAT
def read(name):
    with (DAT/(name+'.csv')).open() as src:return list(csv.DictReader(src))
def write(name,fields,rows):
    with (OUT/(name+'.csv')).open('w',newline='') as dst:
        w=csv.writer(dst,lineterminator='\n')
        w.writerow(fields.split());w.writerows(rows)
ffs,les,lut,fx,cells=load_v07_netlist()
lut.update({r['f']:r for r in les})
fx.update({r['fx']:r for r in les})
nets={r['source']:r['sinks'] for r in json.loads((DAT/'refined'/'nets.json').read_text())}
origin={s:q for q,ss in nets.items() for s in ss}
qdst=defaultdict(list)
for q,r in ffs.items():qdst[r['d']].append(q)
dq=[r['signal'] for r in read('iobs') if r['group']=='INTERNAL_SDRAM_DQ']
dq_out={q:origin[q[:-2]+{'F0':'A0','F3':'A1'}[q[-2:]]] for q in dq}
clk={r[i]:str(k) for k,r in enumerate(read('clocks')) for i in ('l_sig','m_sig')}
sample=[q for q,r in ffs.items() if r['ce']=='x11y57.F7']
trig={r['sel'+str(c)]:f'T{c}.{r["bit"]}' for r in read('trigger_samples') for c in [0,1]}
r9={r['site']:r for r in read('emb9') if r['active']=='1'}
p9=defaultdict(dict)
p9in=defaultdict(list)
p9out={}
p32=defaultdict(dict)
p32in=defaultdict(list)
p32out={}
for r in read('emb9_ports'):
    s,p,q=r['site'],r['port'],r['net']
    if q and not q.endswith('.GND'):
        p9[s][p]=q
        if r['direction']=='in':p9in[q].append((s,p))
        else:p9out[q]=(s,p)
for r in read('emb32_ports'):
    s,p,q=r['site'],r['dy']+'.'+r['term'],r['net']
    if q and q!='GND':
        p32[s][p]=q
        if r['dir']=='in':p32in[q].append((s,p))
        else:p32out[q]=(s,p)
def chain(q,end=(),maxn=30):
    seq=[]
    while q not in seq:
        seq.append(q)
        if q not in ffs or q in end or len(seq)>=maxn:break
        q=ffs[q]['d']
    return seq
def info(q):
    if q in ffs:
        r=ffs[q];return f"{q}({clk[r['clock']]})<-{r['d']}"+(' CE '+r['ce'] if r['ce']!='1' else '')+(' SR '+r['sr'] if r['sr']!='0' else '')
    if q in lut or q in fx:
        r=lut.get(q,fx.get(q))
        return ' '.join([q,r['initf'],r['initg']]+[k+'='+r[k] for k in ['A','B','C','D','E','MI'] if r[k]!='?']+[k for k in ['cy','ram','lut5','sel_mi','sel_e','fxmode'] if r[k]=='1'])
    return f'{q} {p9out.get(q,p32out.get(q,""))}'
def trace(q):
    for p in chain(q):print(info(p))
def fwd(q,n=5,seen=None,depth=0):
    if seen is None:seen=set()
    if q not in seen and depth<=n:
        print(' '*depth*2,info(q),'-->', ' '.join(nets.get(q,[]))[:110]);seen.add(q)
        for d in qdst[q]:fwd(d,n,seen,depth+1)
        for d in nets.get(q,[]):
            if re.search(r'[.][ABCDE]\d$',d):
                x=d[:-2]+'F'+d[-1]
                if x in lut:fwd(x,n,seen,depth+1)
if __name__=='__main__':
    for q in sys.argv[1:]:trace(q)
