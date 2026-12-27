"""Associate TD's routed reports with public EG4S20 bitstreams by exact LUT pin."""
from pathlib import Path
from collections import defaultdict
import csv, sys, re, json
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
sys.path.insert(0,str(BASE/'tools'))
import refine as td

def anchors(rpt):
    lines=rpt.read_text(errors='replace').splitlines()
    anchor=re.compile(r'^PAD \(clk2q\)\s+x(\d+)y(\d+).*?u_sdram_syn_(\d+)\.diq')
    net=re.compile(r'/(?:sdr|sdram)_dq_in\[(\d+)\]')
    dst=re.compile(r'pin:\s+\S+\.(\w+)\[(\d)\]\s*$')
    site=re.compile(r'\bx(\d+)y(\d+)z(\d)\b')
    for i,line in enumerate(lines[:-3]):
        a=anchor.search(line)
        if not a:continue
        x,y,ident=map(int,a.groups())
        b=net.search(lines[i+1]); port=dst.search(lines[i+2]); coord=site.search(lines[i+3])
        if not (b and port and coord):continue
        u,v,z=map(int,coord.groups())
        p=port[1].upper()+str(2*z+int(port[2]))
        yield (u,v,p),(x,y,ident,int(b[1])),i+1

def decode(mask):
    arcs=[]
    for k in ('plb','pib'):arcs+=td.decode(mask,k)[1]
    return td.trace(td.corrected(mask,arcs)[0])

def observations():
    for r in td.references():
        p=BASE/r['path']
        if 'deliveries' not in p.parts:continue
        obs={}
        for f in sorted(p.parent.parent.rglob('*')):
            if f.suffix not in ('.timing','.rpt'):continue
            if not re.search(r'Confidence\s*:\s*Routed',f.read_text(errors='replace')[:2000],re.I):continue
            pairs=list(anchors(f))
            if pairs:obs[f]=pairs
        if not obs:continue
        mask=td.cram(td.OUT/r['folder']/'cram.bin')
        drivers,links,heads,terms,groups=decode(mask)
        for report,pairs in obs.items():
            for dst,(x,y,ident,dq),line in pairs:
                source=heads.get(dst,(None,None))[0]
                ok=source and source[0]==x and source[1] in (y-1,y) and source[2] in ('F0','F3','Q0','Q1')
                yield dict(dq=dq,td_cell=ident,io_side=f'x{x}y{y}',candidate=td.nodename(source) if source else '',plb=td.nodename(dst),
                        status='match' if ok else 'missing' if not source else 'mismatch',ref=r['folder'],report=str(report.relative_to(BASE)),line=line)
def main():
    obs=list(observations())
    td.writecsv(HERE/'reference.csv',obs)
    groups=defaultdict(set)
    seen=defaultdict(set)
    for row in obs:
        if row['status']=='match':
            groups[row['dq']].add(row['candidate'])
            seen[row['dq']].add(row['ref'])
    for d in sorted(groups): print(d,sorted(groups[d]),len(seen[d]))
    print(len(obs),'matched',sum(x['status']=='match' for x in obs),'unique',len(groups))
if __name__=='__main__':main()
