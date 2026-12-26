"""Ajuste separado de blocos 32K. Não transplanta a pinagem horizontal do AL3."""
from memory import *
# Observado em janelas de dois blocos. Pares idênticos testados como números de grupo.
ID_B=[531,533,545,547,557]
def banks(mat):
    a=windows(exteriors(),mat)
    out=[]
    for t,r in zip(exteriors(),a):
        for z in (0,1):
            # Seleção de lado verificada contra grupos parcialmente ocupados.
            shift=240*(1-z)
            enable=int(r[567+shift])
            a=sum(int(r[k+shift])<<i for i,k in enumerate(ID_B))
            b=sum(int(r[k+shift+1])<<i for i,k in enumerate(ID_B))
            out.append(dict(site=t['loc']+'.B32_'+str(z),tile=t['id'],x=t['x'],y=t['y'],z=z,active=enable,id0=a,id1=b,ed_base=a*4 if enable else '',
                enable_offset=567+shift,id_offsets=' '.join(str(p+shift)for p in ID_B),flags=' '.join(str(b) for b in [594,606,608,609,615,625]if r[b+shift])))
    return out
@lru_cache
def sites():
    return {t['id']:t for t in tilemap()}
def nodes(v,ns):
    x,y,z=v['x'],v['y'],v['z']
    return [(i-y,k) for a,i,k in sorted(ns) if x==a and (i-y) in (range(0,4) if not z else range(5,9))]
def survey(path,rows,mat):
    d,l,h,t,g=trace(read_switches(path/'refined'))
    out=[];patterns=clock_codes(mat)
    for r in rows:
        for op,net in [('in',h),('out',t)]:
            for dy,k in nodes(r,[(a,b,c)for a,b,c in net if not iswire(c)]):
                x,y=r['x'],r['y']+dy
                n=(x,y,k)
                root,st=h[n] if op=='in'else (n,'out')
                if root[-1]=='GND':q='GND'
                else:q=nodename(root)
                out.append(dict(site=r['site'],id=r['id0'],dy=dy,term=k,dir=op,node=nodename(n),net=q,fanout=len(t[root]),sinks=' '.join(nodename(p)for p in t[root]) if op=='out'else '',clock=hex(int(patterns[PT[x,y]]))))
    writecsv(path/'emb32_ports.csv',out)
def run():
    reports={k:v for k,v,path in report_counts()}
    summary=[]
    for name,cp,path in caselist():
        mat=cram(cp);rows=banks(mat);b=build_bits(mat)
        loaded=sel(b,'A0')!=0
        tot=sum((sel(b,k)!=0).astype(int) for k in RULES if k[0]in 'ABCD' and not k.startswith('CLK'))
        nine_count=sum(r['active']-r['fifo']for r in nine(mat)[0])
        ids=[];ok=0
        for r in rows:
            x,y,z=r['x'],r['y'],r['z']
            cnt=sum(int(tot[PT[x,y+dy]]) for dy in ([6,7] if z else [1,2]))
            r['interior_uses']=cnt
            ok+=int(bool(cnt)==bool(r['active']))
            if r['active']:ids.append(r['id0'])
        low=(4+nine_count+3)//4
        rec=dict(path=name,n=len(ids),area=reports.get(name,{}).get('bram32k',''),n9=nine_count,seq_start=low,ids=' '.join(map(str,sorted(ids))),
                 matching_sequence=int(sorted(ids)==list(range(low,low+len(ids)))),twin_ids=int(all(r['id0']==r['id1']for r in rows)),active_vs_route=ok)
        summary.append(rec)
        if name in ['v07','v06'] or name in reports:
            writecsv(OUT/name/'emb32.csv',rows)
            print(rec)
            if name in ['v07','v06']:survey(OUT/name,rows,mat)
    writecsv(OUT/'memory32_fit.csv',summary)
    print('n banks',sum(r['n']for r in summary),'sites supported',sum(r['active_vs_route']for r in summary),'/',len(summary)*16,'mismatches',[r['path']for r in summary if not r['matching_sequence'] or not r['twin_ids']])
if __name__=='__main__':run()
