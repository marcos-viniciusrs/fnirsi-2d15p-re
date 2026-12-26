#!/usr/bin/env python3
"""Compõe seletores locais e condutores entre tiles. Coordenadas X leste, Y norte.
Ver PR 8, em especial reflexões na periferia. Nenhuma busca de vizinho por proximidade."""
from fabric import *
OPP={'N':'S','S':'N','E':'W','W':'E'}
DX={'N':0,'S':0,'E':1,'W':-1}
DY={'N':1,'S':-1,'E':0,'W':0}
rx=re.compile(r'([NSEW])([126])(END|MID)([0-7])$')
def edge(x,y,d,l,reverse_y=False,reflect=True):
    x+=DX[d]*l
    y+=DY[d]*l*(-1 if reverse_y else 1)
    if reflect:
        if x<0 or x>40:d=OPP[d];x=-1-x if x<0 else 81-x
        if y<0 or y>71:d=OPP[d];y=-1-y if y<0 else 143-y
    return x,y,d
def origin(x,y,src,**opt):
    m=rx.fullmatch(src)
    if not m:return x,y,src
    d,n,t,i=m.groups()
    x,y,rev=edge(x,y,OPP[d],int(n)//(2 if t=='MID' else 1),**opt)
    return x,y,OPP[rev]+n+'BEG'+i
def nodename(node):
    return 'x%dy%d.%s'%node
def splitname(name):
    it=re.fullmatch(r'x(\d+)y(\d+)\.(.*)',name)
    return int(it[1]),int(it[2]),it[3]
def read_switches(path):
    with open(path/'switches.csv') as f:
        rd=csv.reader(f);next(rd)
        return [(int(x),int(y),dst,src,int(code)) for x,y,dst,src,code in rd]
def iswire(port):return 'BEG' in port or port.startswith('LOCAL')
def trace(arcs,extras=()):
    drivers={};pin=[];links=[];groups=defaultdict(list)
    for x,y,dst,src,code in [*arcs,*extras]:
        node=x,y,dst;pn=origin(x,y,src)
        if node in drivers and drivers[node]!=pn:raise ValueError('Mais de uma origem '+nodename(node))
        drivers[node]=pn
        if not iswire(dst):pin.append(node)
        if src!=pn[2]:links.append((pn,(x,y,src)))
    def walk(node):
        seen=set()
        while node in drivers and node not in seen:
            seen.add(node);node=drivers[node]
        if node in seen:return node,'cycle'
        if iswire(node[2]):return node,'open_wire'
        if node[2]=='GND':return node,'tie'
        if node[2].startswith(('CLK','GCLK')):return node,'clock'
        if node[0] in (0,8,16,24,32,40) or node[1] in (0,71):return node,'pib_port'
        return node,'plb_port'
    heads={node:walk(node) for node in drivers}
    terms=defaultdict(list)
    for p in pin:terms[heads[p][0]].append(p)
    for d,(r,status) in heads.items():groups[r].append(d)
    return drivers,links,heads,terms,groups
def audit(arcs,out=None,extra=(),quiet=False):
    drivers,links,heads,terms,groups=trace(arcs,extra)
    obs=[(x,y,s) for x,y,d,s,c in arcs if rx.fullmatch(s)]
    cases=[{},dict(reverse_y=True),dict(reflect=False)]
    scores=[sum(origin(*p,**c) in drivers for p in obs) for c in cases]
    dsts=[p for g in terms.values() for p in g]
    status=Counter(heads[p][1] for p in dsts)
    consumed=set(drivers.values())
    leaves=Counter(re.sub('[0-9]','',p[2]) for p in drivers if iswire(p[2]) and p not in consumed)
    counts=dict(mux=len(drivers),wire_uses=len(obs),supported=scores[0],inverted_y=scores[1],no_reflection=scores[2],
       nodes=len(heads),endpoints=len(dsts),statuses=status,roots=len(terms),roots_no_terminal=len(groups)-len(terms),
       unused_segment=leaves,open_roots=sum(iswire(n[2])for n in terms),cycles=sum(s=='cycle' for h,s in heads.values()))
    if not quiet:print(len(obs),scores,'endpoints',len(dsts),dict(status),'roots',len(terms),'unconsumed',sum(leaves.values()))
    if out:
        save(out/'routing.json',counts,True)
        nets=[dict(source=nodename(r),sinks=[nodename(x) for x in t],status=heads[t[0]][1],muxes=len(groups[r]))for r,t in sorted(terms.items())]
        save(out/'nets.json',nets)
        write_records(out/'endpoints.csv','source target status switches_on_path',((nodename(r),nodename(p),heads[p][1],len(path_to_root(p,drivers)))for r,t in terms.items() for p in t))
    return drivers,links,heads,terms,groups
def path_to_root(port,drivers):
    seen=[]
    while port in drivers and port not in seen:
        seen.append(port);port=drivers[port]
    return seen
if __name__=='__main__':
    for name in ('led','v07','v06'):
        print(name,end=' ')
        path=OUT/name
        audit(read_switches(path),path)
