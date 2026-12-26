"""Procura entrada livre em x26y53 para o bit de modo 0x02[6]."""
from pathlib import Path
import sys,collections
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from refine import *
source=(30,49,'Q6')
target=(26,53)
arcs=read_switches(OUT/'v07/refined')
d,l,h,t,g=trace(arcs)
mat=cram()
bits=build_bits(mat)
rules=learned()
def routes():
    queue=collections.deque([((26,53,k),[])for k in ('A1','B1')])
    seen=set()
    while queue:
        dest,route=queue.popleft()
        x,y,k=dest
        if dest in seen or dest in d or (x,y) not in PT or len(route)>5:continue
        seen.add(dest)
        if sel(bits,k)[PT[x,y]]:continue
        for v in RULES[k]['codes']:
            r=rules.get((k,int(v)))
            if not r or r['status'] not in ('stable','alternative') or int(r['test_miss']):continue
            src=r['best']
            node=origin(x,y,src)
            path=route+[(x,y,k,src,int(v))]
            if h.get(node,(None,))[0]==source:
                print('Origem',node,'trocas',len(path),path)
                return path
            if node not in d and node[2] in RULES:queue.append((node,path))
    print('Sem rota',len(seen))
if __name__=='__main__':routes()
