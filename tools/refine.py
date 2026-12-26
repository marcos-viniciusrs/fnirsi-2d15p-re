#!/usr/bin/env python3
"""Aplica regras aprendidas, mantém incertezas locais e reconstrói a conectividade física candidata."""
from refs import *
from learn_routes import TILES,build_bits,sel,RULES,PT
import clocksel
CLK=[54*f+k for f in range(5) for k in range(24,30)]
@lru_cache
def learned():
    return {(r['dst'],int(r['code'])):r for r in csv.DictReader((ARC/'wire_fit.csv').open())}
def corrected(mat,old):
    fit=learned()
    patches=json.loads((ARC/'outputs_patch.json').read_text())
    local=json.loads((ARC/'clock_local.json').read_text())
    codes=clock_codes(mat)
    ans=[];unknown=[];counts=Counter()
    for x,y,k,s,c in old:
        row=fit.get((k,c));new=s
        if row and row['status'] in ('alternative','reroute_output'):
            new=row['best']
            counts['new']+=1
        new=patches.get(k,{}).get(str(c),new)
        if s=='FX6' and k[0] in 'NWSE' and k[1:] in ('1BEG1','1BEG2'):
            key=clocksel.label(codes[PT[x,y]],'L' if k[-1]=='1' else 'M')
            new=local.get(key,'CLK'+key)
        ans.append((x,y,k,new,c))
    bits=build_bits(mat)
    for dst in ['E4','E5','E6','E7']:
        vals=sel(bits,dst)
        for i in vals.nonzero()[0]:
            v=int(vals[i]);t=TILES[i]
            k=(t['x'],t['y'],dst)
            row=fit.get((dst,v))
            if row and row['status'] in ('stable','alternative'):
                ans.append((*k,row['best'],v));counts['added_E']+=1
            else:unknown.append((*k,v,'E_other'))
    return ans,unknown
def clock_codes(mat):
    bits=build_bits(mat)
    return enc(bits,CLK)
def run():
    summary=[]
    for name,p in [('led',OUT/'reference/led/cram.bin'),('v07',RAW/'cram.bin'),('v06',DIFF)]:
        path=OUT/name
        dest=path/'refined';dest.mkdir(exist_ok=True)
        mat=cram(p)
        old=read_switches(path)
        arcs,un=corrected(mat,old)
        write_records(dest/'switches.csv','x y dst src code',arcs)
        write_records(dest/'unresolved_E.csv','x y dst code reason',un)
        D,L,H,T,G=audit(arcs,dest)
        code=clock_codes(mat)
        conf=Counter(code.tolist())
        print('clock',name,len(conf),[(hex(x),n)for x,n in conf.most_common(5)],'partial',len(un))
        write_records(dest/'clock_patterns.csv','x y pattern flags',((t['x'],t['y'],f'{v:08x}','|'.join(str(j) for j in CLK if v & (1<<CLK.index(j))))for t,v in zip(TILES,code)))
        info=dict(name=name,initial=len(old),swaps=sum(o!=n for o,n in zip(old,arcs)),extra=len(arcs)-len(old),unresolved_E=len(un),q_roots=0,used_q=0,mi=0,clk_codes=len(conf))
        for r in G:
            x,y,s=r
            if s.startswith('Q') and TILES[PTxy(x,y)]['kind']=='plb':
                info['q_roots']+=1;info['used_q']+=int(r in T);info['mi']+=int((x,y,'MI'+s[1:]) in D)
        summary.append(info)
    writecsv(OUT/'refine.csv',summary)
def PTxy(x,y):
    from learn_routes import PT
    return PT[x,y]
if __name__=='__main__':run()
