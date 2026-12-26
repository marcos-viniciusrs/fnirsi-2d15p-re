#!/usr/bin/env python3
"""Primitivas extraídas. A ausência de um fio é mantida como desconhecida, salvo em muxes com evidência explícita."""
from memory import *
@lru_cache
def attrmap():
    out={}
    for i,n,ex,terms in book('plb')['attrs']:
        m=re.match(r'PROPERTY\(SLICE(\d)\.(\w+),(\w+)\)',terms[0])
        if not m:continue
        s,k,v=m.groups();out[int(s),k,v]=n
    return out
def signal(node):
    return nodename(node)if node and node[-1]!='GND' else '0' if node else '?'
def readcsv(p):
    with open(p)as f:return list(csv.DictReader(f))
def ident(x,y,j,k):return f'x{x}y{y}.{k}{j}'
class Net:
    def __init__(self,case='v07',extra=False):
        self.name=case;self.dir=OUT/case
        self.mat=cram({'v07':RAW/'cram.bin','v06':DIFF,'led':OUT/'reference/led/cram.bin'}.get(case,self.dir/'cram.bin'))
        if (self.dir/'refined/switches.csv').exists():
            arcs=read_switches(self.dir/'refined')
            attrs=json.load(open(self.dir/'settings.json'))
            luts=readcsv(self.dir/'luts.csv')
        else:
            luts,a,_,attrs,_=decode(self.mat,'plb')
            arcs=corrected(self.mat,a+decode(self.mat,'pib')[1])[0]
        self.d,self.l,self.h,self.t,self.g=trace(arcs)
        self.attrs={tuple(map(int,re.findall(r'\d+',k))):set(v) for k,v in attrs.items()}
        self.luts={(int(a['x']),int(a['y']),int(a['slice'])*2+int(a['idx']),a['bank'][-1]):int(a['init'],16)for a in luts}
        self.codes=clock_codes(self.mat)
        self.local=json.load(open(ARC/'clock_local.json'))
        self.qs={};self.lcs={};self.totals=Counter()
        self.lift()
    def pin(self,x,y,k):
        return signal(self.h.get((x,y,k),(None,))[0])
    def clk(self,x,y,g):
        key=clocksel.label(self.codes[PT[x,y]],g)
        if key in self.local:return self.pin(x,y,self.local[key])
        if key.endswith('_'):return '?'
        return key
    def control(self,x,y,s,tag):
        inp=self.pin(x,y,tag+str(s))
        inv=attrmap()[s,tag+'MUX','INV'] in self.attrs.get((x,y),())
        return ('1' if inp=='0' else '~'+inp)if inv else inp
    def lift(self):
        rules=attrmap()
        for tile in TILES:
            if tile['kind']!='plb':continue
            x=tile['x'];y=tile['y']
            a=self.attrs.get((x,y),())
            dram='MC1_DISRAM'in a
            for s in range(4):
                def flag(k):return int('MC1_'+k+'_S'+str(s)in a)
                grp='M'if s<2 else 'L'
                ck=self.clk(x,y,grp)
                ce=self.control(x,y,s,'CE')
                sr=self.control(x,y,s,'SR')
                for i in range(2):
                    p=str(i);j=2*s+i;z=str(j)
                    root=ident(x,y,j,'Q')
                    dsel='FX' if rules[s,'REG'+p+'_SD','FX'] in a else 'F' if rules[s,'REG'+p+'_SD','F'] in a else 'MI'
                    q=(x,y,'Q'+z)
                    mi=self.pin(x,y,'MI'+z)
                    rx=q in self.g
                    lutf=self.luts.get((x,y,j,'T'if s<2 else 'F'),0)
                    lutg=self.luts.get((x,y,j,'G'),0)
                    inv=int('MC1_CLK_'+str(s)in a)
                    d=ident(x,y,j,dsel) if dsel!='MI' else mi
                    if rx or dsel!='MI':
                        self.qs[root]=dict(q=root,x=x,y=y,num=j,slice=s,sel=dsel,d=d,ce=ce,sr=sr,reset=1-flag('SR'+p),sync=flag('SYNCMODE'),latch=flag('FFMODE'),shift=flag('TESTSH'),disgsr=flag('DISGSR'),
                          clock=ck,edge='fall' if inv else 'rise',routed=int(rx),fanout=len(self.t.get(q,[])))
                    fs=(x,y,'F'+z) in self.g or dsel=='F'
                    fxs=(x,y,'FX'+z) in self.g or dsel=='FX'
                    carry=flag('RIPMODE'+p)
                    dram_mode=dram and s<=2
                    if not(fs or fxs or lutf or lutg or carry or dram_mode or rx):continue
                    terms={k:self.pin(x,y,k+z) for k in 'ABCDE'}
                    lc=dict(lc=f'x{x}y{y}.LE{j}',x=x,y=y,n=j,s=s,f=ident(x,y,j,'F'),fx=ident(x,y,j,'FX'),q=root,
                          fp=int(fs),fxp=int(fxs),qp=int(rx),initf=f'{lutf:04X}',initg=f'{lutg:04X}',**terms,MI=mi,cy=carry,
                          ram=int(dram_mode),sel_mi=flag('CMISEL'+p),sel_e=flag('DESEL'+p),lut5=flag('F'+p+'MUXLUT5'),
                          fxmode=2*flag('FX'+p+'MUXLUT4G')+flag('FX'+p+'MUXRIP_N')if s>=2 else flag('FXMUXON'))
                    self.lcs[x,y,j]=lc
        self.totals.update(dict(routed=sum(r['routed']for r in self.qs.values()),unrouted=sum(not r['routed']for r in self.qs.values()),cells=len(self.lcs),
              init_nonzero=len(self.luts),d_missing=sum(r['d']=='?'for r in self.qs.values()),ce_missing=sum('?'in r['ce']for r in self.qs.values()),sr_missing=sum('?'in r['sr']for r in self.qs.values()),
              clk_missing=sum(r['clock']=='?'for r in self.qs.values()),ripple=sum(r['cy']for r in self.lcs.values()),ram_plb=sum('MC1_DISRAM' in v for k,v in self.attrs.items()if TILES[PT[k]]['kind']=='plb')))
        for m,lo in [('m',0),('l',4)]:
            self.totals[m+'reg']=sum(lo<=r['num']<lo+4 and r['routed']for r in self.qs.values())
    def write(self):
        writecsv(self.dir/'ffs.csv',list(self.qs.values()))
        writecsv(self.dir/'les.csv',list(self.lcs.values()))
        clocks=Counter((r['clock'],r['edge'])for r in self.qs.values())
        write_records(self.dir/'ff_clocks.csv','clock edge count',((a,b,n)for (a,b),n in clocks.most_common()))
        save(self.dir/'cells.json',dict(self.totals),True)
def run():
    counts={r:v for r,v,p in report_counts()}
    rows=[]
    for case in ['led','v07','v06',*counts]:
        obj=Net(case);obj.write()
        td=counts.get(case,{})
        rows.append(dict(case=case,**obj.totals,**{'td_'+k:td.get(k,'') for k in ('lut','reg','lreg','mreg','plb','bram','dsp','ireg','oreg','treg')}))
        print(case,dict(obj.totals),'td',td.get('reg',''),flush=True)
        for tag in ['sel','edge','ce','sr','clock']:print(tag,Counter(q[tag]for q in obj.qs.values()).most_common(6),flush=True)
        del obj
    writecsv(OUT/'cells_fit.csv',rows)
if __name__=='__main__':run()
