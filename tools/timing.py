"""Validação independente por posições e pares de pinos reportados por TD no mesmo pacote."""
from refine import *
def scenes():
    for r in references():
        p=BASE/r['path']
        if 'deliveries' in p.parts:
            for rpt in p.parent.parent.rglob('final_timing.rpt'):
                yield OUT/r['folder']/'cram.bin',rpt,r
def parse_paths(rpt):
    """
    Pino de saída antes de net, pino de entrada após net, localização da célula no arco seguinte.
    Retém somente pares PLB inteiramente definidos. Duplicatas de tempo e canto colapsam.
    """
    lines=rpt.read_text(errors='replace').splitlines()
    pos=re.compile(r'\bx0*(\d+)y0*(\d+)z(\d+)\b')
    port=re.compile(r'pin:\s+\S+\.(\w+)\[(\d)\]\s*$')
    found={}
    for i,line in enumerate(lines[:-3]):
        m1=pos.search(line);mp=port.search(line)
        if not m1 or not mp:continue
        if not re.match(r'^net \(fo=',lines[i+1]):continue
        m2=pos.search(lines[i+3]);inp=port.search(lines[i+2])
        if not (m2 and inp):continue
        x,y,z=map(int,m1.groups());a,b,c=map(int,m2.groups())
        typ=mp[1].upper();tag=inp[1].upper()
        if typ not in ('Q','FX','F') or tag not in ('A','B','C','D','E','MI') or z>3 or c>3 or int(mp[2])>1 or int(inp[2])>1:continue
        src=(x,y,typ+str(2*z+int(mp[2])))
        dst=(a,b,tag+str(2*c+int(inp[2])))
        found[src,dst]=i+1
    return found
def eval_paths():
    rows=[]
    for cp,report,r in scenes():
        mask=cram(cp)
        arcs=[]
        for k in ('plb','pib'):arcs+=decode(mask,k)[1]
        corrected_arcs,unknown=corrected(mask,arcs)
        d,l,h,t,g=trace(corrected_arcs)
        count=Counter()
        for (s,q),i in parse_paths(report).items():
            observed=h.get(q,(None,None))[0]
            status='match' if observed==s else 'absent' if observed is None else 'different'
            count[status]+=1
            rows.append(dict(cram=r['folder'],report=str(report.relative_to(BASE)),line=i,
                src=nodename(s),dst=nodename(q),predicted=nodename(observed)if observed else '',status=status,
                path=' '.join(nodename(x) for x in path_to_root(q,d))))
        print(r['folder'],count,flush=True)
        qbase=set()
        for m in re.finditer(r'^clk2q\s+x(\d+)y(\d+)z(\d+).*?\.q\[(\d)\]',report.read_text(errors='replace'),re.M):
            a,b,c,f=map(int,m.groups());qbase.add((a,b,'Q'+str(2*c+f)))
        print('Q roots',len(qbase&set(g)),len(qbase),flush=True)
    writecsv(OUT/'reference_paths.csv',rows)
if __name__=='__main__':eval_paths()
