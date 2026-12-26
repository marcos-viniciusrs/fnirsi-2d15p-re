from timing import *
for cp,rpt,ref in scenes():
    m=cram(cp);a=decode(m,'plb')[1]+decode(m,'pib')[1]
    d,l,h,t,g=trace(corrected(m,a)[0])
    noend=set(d)-set(d.values())
    for r in csv.DictReader((BASE/'checkpoints/07-paths-stage2.csv').open()):
        if r['cram']!=ref['folder']:continue
        orig=splitname(r['src'])
        got=splitname(r['predicted'])
        if orig[:2]==got[:2]:continue
        x,y=got[:2]
        prev=splitname(r['path'].split()[-1])
        can=[(z[2],nodename(h[z][0]))for z in noend if z[:2]==(x,y)and z[2].startswith('LOCAL')]
        can2=[(z[2],nodename(q[0]))for z,q in h.items() if z[:2]==(x,y) and q[0]==orig]
        print(r['src'],r['predicted'],prev[2],'dangling',can,'reached',can2)
