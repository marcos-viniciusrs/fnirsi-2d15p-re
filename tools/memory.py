#!/usr/bin/env python3
"""Associa janelas de EMB9K aos seletores e fios. IDs vêm da CRAM, conteúdo vem de ED."""
from refine import *
from timing import scenes
@lru_cache
def sigmap(kind):
    src=next((BASE/'repositories').glob('Anlogic_AL3*/Anlogic_netlist_tracer/database/al3_10_tile_signal_map.h'))
    par=src.read_text(errors='replace').split('SIGNALNAMEMAP '+kind+'[]')[1].split('};')[0]
    return {p:(int(dx),int(dy),k.upper()) for p,k,dx,dy in re.findall(r'\{\s*"(\w+)",\s*"(\w+)",\s*(-?\d+),\s*(-?\d+)',par)}
def ports(x,y,kind):
    return {p:(x+dx,y+dy,k)for p,(dx,dy,k) in sigmap(kind).items()}
@lru_cache
def interiors():
    return [t for t in tilemap() if t['kind']=='hard' and (t['x']==24 or 18<=t['y']<=45)]
@lru_cache
def exteriors():
    return [t for t in tilemap() if t['kind']=='hard' and not t in interiors()]
def actual(t,r):
    if r['remap']:
        tile=TILES[PT[t['x']+r['xoff'],t['y']+r['yoff']]]
    else:tile=t
    return tile['frame']+r['y'],tile['bit']+r['x']
@lru_cache
def rules9():
    rs=al('emb_slice')
    assert list(map(al_key,rs))==next(arr for nf,nb,n,arr in numeric_tables().values() if n==len(rs))
    rules=[[]for _ in range(4)]
    for r in rs:
        match=re.fullmatch(r'F(N?)_(.*?)_EMB(\d)',r['name'])
        if match:
            n,key,s=match.groups()
            rules[int(s)].append(('N_'*bool(n)+key,r))
        elif r['remap'] and r['cnt']==2:
            m=re.match(r'PROPERTY\(EMB(\d)\.(\w+)MUX,INV\)',r['data']['A'])
            if m:rules[int(m[1])].append(('INV1_'+m[2],r))
    return rules
def packed(values,key,n):
    return sum((key+'_'+str(p) in values)<<p for p in range(n))
def nine(mat):
    details=[];rows=[]
    for t in interiors():
        x,y=t['x'],t['y']
        for s,rs in enumerate(rules9()):
            ref=t['loc']+'.EMB'+str(s)
            flags=[]
            for k,r in rs:
                f,b=actual(t,r)
                v=int(mat[f,b])
                if v:flags.append(k)
                details.append((ref,k,f,b,raw(b),v,''.join(r['expr']),'|'.join(r['data'].values())))
            active=int('EBR_ENABLE' in flags);fifo=int('FIFO_EN' in flags)
            wid=packed(flags,'WID',9);rid=packed(flags,'RID',9)
            rec=dict(site=ref,tile=t['id'],x=x,y=y,z=s,active=active,fifo=fifo,wid=wid,rid=rid,
                     wen0=int('WEN_0' in flags),wen1=int('WEN_1' in flags),ren=int('REN' in flags))
            for k in 'AB':
                wc=packed(flags,'W_CTRL_'+k,3);dw=int('DOUBLEWIDE'+k in flags)
                rec['ctrl'+k]=wc;rec['wide'+k]=dw
                rec['width'+k]={7:'1',6:'2',4:'4',0:'18' if dw else '9/18'}.get(wc,'?') if active else ''
                rec['reg'+k]=int('OREGSEL'+k in flags)
            rec['flags']='|'.join(flags)
            rows.append(rec)
    return rows,details
def caselist():
    yield 'v07',RAW/'cram.bin',INPUT
    yield 'v06',DIFF,OUT/'diff/1.2.0.6.fpga'
    for r in references():yield r['folder'],OUT/r['folder']/'cram.bin',BASE/r['path']
def report_counts():
    for cp,rpt,r in scenes():
        path=rpt.parent/'route_phy.area'
        if not path.exists():path=rpt.parent/"verified.area"
        text=path.read_text(errors='ignore')
        counts={k:int(v) for k,v in re.findall(r'^\s*#(\w+)\s+(\d+)',text,re.M)}
        yield r['folder'],counts,path
def wiring(rows,mat,path):
    d,l,h,t,g=trace(read_switches(path/'refined'));cl=clock_codes(mat)
    detail=[];rom=[]
    for r in rows:
        if not r['active']:continue
        for p,n in ports(r['x'],r['y'],'emb_'+str(r['z'])).items():
            x,y,k=n
            op='out' if re.match(r'(do|empty|full|ae|af|almost)',p) or k.startswith(('F','Q')) else 'in'
            tag=''
            if op=='out':
                net=nodename(n) if n in g else ''
                dst=[nodename(q) for q in t.get(n,[])]
            elif p.startswith('clk'):
                # A família do seletor de clock do PIB é uma hipótese.
                tag=clocksel.label(cl[PT[x,y]],'M' if k[-1] in '01' else 'L')
                net=tag if not tag.endswith('_') else ''
                dst=[]
            else:
                net=nodename(h[n][0])if n in h else ''
                dst=[]
            row=dict(site=r['site'],port=p,node=nodename(n),direction=op,net=net,loads=len(dst),sinks=' '.join(dst),basis='pattern' if tag else 'AL3+CRAM')
            detail.append(row)
            if r['wid']==43 and r['rid']==43:rom.append(row)
    writecsv(path/'emb9_ports.csv',detail)
    if rom:writecsv(path/'sine_ports.csv',rom)
    print('ROM',[(r['port'],r['net']) for r in rom if r['net'] and not r['net'].endswith('.GND')])
def run():
    reports={k:v for k,v,path in report_counts()}
    stats=[]
    for name,cp,path in caselist():
        mat=cram(cp);rows,detail=nine(mat)
        active=[r for r in rows if r['active']]
        ids=[r['wid'] for r in active if not r['fifo']]
        es={a:sum(v.bit_count()for v in z) for o,a,z in parse(path.read_bytes())[2] if a<256}
        sub=[a for a in es if 4<=a<=55];nonzero=[a for a in sub if es[a]]
        pub=reports.get(name,{})
        stats.append(dict(name=name,emb9=len(active),fifo=sum(r['fifo'] for r in active),nonfifo=len(ids),td9=pub.get('bram9k',''),tdfifo=pub.get('fifo9k',''),
               td32=pub.get('bram32k',''),ned=len(es),ed9=len(sub),nonzero_ed9=len(nonzero),not_found_nonzero='/'.join(map(str,set(nonzero)-set(ids))),wid_unique=len(set(ids)),
               wid_not_ED=len(set(ids)-set(es)),all_ed=' '.join(map(str,es.keys())),all_ids=' '.join(map(str,sorted(ids)))))
        if pub or name in ['v07','v06']:
            print(name,'EMB9',len(active),'FIFO',sum(r['fifo']for r in active),'IDs',min(ids),max(ids),'area',[pub.get(k)for k in ['bram9k','fifo9k','bram32k']])
            writecsv(OUT/name/'emb9.csv',rows)
        if name in ['v07','v06']:
            write_records(OUT/name/'emb9_bits.csv','site flag frame bit raw_bit value expr terms',detail)
            wiring(rows,mat,OUT/name)
    writecsv(OUT/'memory_fit.csv',stats)
if __name__=='__main__':run()
