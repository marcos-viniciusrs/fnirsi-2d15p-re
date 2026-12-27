"""Referências candidatas e efeitos observados com RTOS substituído pelos hooks de probe."""
from probe import apps,Navigation,xrefs,S,BIAS,word,HERE,csv
from itertools import product

def save(name,header,rows):
    with (HERE/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split());w.writerows(rows)

def main():
    refs=[];traces=[]
    for ver,app in apps():
        nav=Navigation(app)
        sites=[r for r in xrefs(app) if r[0]==0]
        refs.extend((ver,hex(pc),hex(push),hex(load),op,args) for _,pc,push,load,op,args in sites)
        handlers=[r[2] for r in sites if r[1]>0x37000 and r[4].startswith('strb')]
        assert len(handlers)==3
        for depth,handler in enumerate(reversed(handlers)):
            assert nav.run(handler,fields={0:(depth+1)%3})=='ret'
            assert nav.read(0)==depth and [x[2] for x in nav.commands]==[1]
            print(ver,hex(handler),depth,nav.commands)
        for tb,flag,(fn,args) in product((6,16,21,22,26),(0,1),[(nav.pan,(1000,0)),(nav.pan,(0xfffffc18,0xffffffff)),(nav.scale,(1,))]):
            runs=[]
            for depth in range(3):
                assert nav.run(fn,*args,fields={0:depth,1:tb,0x42b:tb,0x2f:flag})=='ret'
                reads=[hex(pc-BIAS) for pc,op,a,n,_ in nav.em.memlog if op=='R' and a<=S<a+n]
                result=(nav.read(1),nav.read(0x20,8,True),tuple(nav.commands),tuple(nav.events))
                traces.append((ver,hex(fn),args,tb,flag,depth,*result,' '.join(reads)))
                runs.append(result)
            assert runs[0]==runs[1]==runs[2],runs
    save('depth_refs','app offset push_candidate constant_site op operands',refs)
    save('depth_nav','app function args base flag2f depth base_out pos_out queues events reads_S',traces)
    print(len(traces),'execuções de navegação,',sum(bool(r[-1]) for r in traces),'com leitura de S+0')
if __name__=='__main__':main()
