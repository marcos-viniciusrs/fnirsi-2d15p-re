"""Retém o limite original de magnitude, acompanha o novo sinal na etapa CLK2."""
from pathlib import Path
import sys,csv
import firmware as fw
sys.path.insert(0,str(fw.ROOT/'tools'))
from sim_validate import load_v07_netlist,eval_subcircuit,OUT_V07
from fabric import book,tilemap,raw
from fpga import parse

def run():
    original=fw.read(fw.STOCK)
    ffs,_,lut,fx,cells=load_v07_netlist()
    with (OUT_V07/'spi_position.csv').open() as f:
        stage=list(csv.DictReader(f))
    signal='x29y65.F4'
    node=lut[signal]
    assert node['initf']==node['initg']=='CCF0'
    assert (node['B'],node['C'],node['D'])==('x29y65.Q4','x28y64.Q4','x20y57.F6')
    assert stage[31]['stage_d']==signal and node['lut5']=='1'
    assert not any(row.startswith(signal+',')for row in (OUT_V07/'refined/endpoints.csv').read_text().splitlines())
    changes={}
    for bank in ['2.LUTF0','2.LUTG0']:
        for item in fw.lut('x29y65',bank,0xf0f0):
            pos=int(item['offset'],0)
            mask=int(item['xor'],16)
            assert not changes.get(pos,0)&mask
            changes[pos]=changes.get(pos,0)|mask
    edits=[fw.entry(p,original[p:p+1],bytes([original[p]^mask]),'x29y65 LUTF0/LUTG0')
           for p,mask in sorted(changes.items())]
    spec=fw.make('FPGA-POS-SIGN',edits,'tools/position.py, reconstruction/v07/spi_position.csv')
    data=fw.apply(original,[spec])
    assert fw.apply(data,[spec],True)==original
    frames=parse(data[fw.FPGA:])[1]
    tile=next(v for v in tilemap()if v['loc']=='x29y65' and v['kind']=='plb')
    def decode(bank):
        value=0
        for i,k in enumerate(book('plb')['memory'][bank]):
            col=raw(tile['bit']+k%54)
            value|=((frames[tile['frame']+k//54][1][col//8]>>(7-col%8))&1)<<i
        return value
    spec['lut_changes']=[]
    for bank,key in [('2.LUTF0','initf'),('2.LUTG0','initg')]:
        value=decode(bank)
        assert value==0xf0f0
        spec['lut_changes'].append(dict(site='x29y65',bank=bank,old='CCF0',new='F0F0'))
        node[key]=f'{value:04X}'
    assert sum((x^y).bit_count()for x,y in zip(original,data) if x!=y)>=8
    raw_q=[r['raw_q']for r in stage]
    targets=[r['stage_d']for r in stage]
    count=0
    for n in [*range(256),*[1<<i for i in range(8,31)],0x7fffffff]:
        for enabled in (0,1):
            for sign in (0,1):
                for prev in (0,1):
                    state={q:(n>>i)&1 for i,q in enumerate(raw_q)}
                    state.update({raw_q[31]:sign,node['B']:prev,'x7y53.Q6':enabled})
                    v=eval_subcircuit(targets,state,lut,fx,cells,[])
                    magnitude=sum((0 if v.get(ffs[r['stage_q']]['sr'],0) else v[r['stage_d']])<<i for i,r in enumerate(stage[:31]))
                    assert magnitude==(min(n,199) if enabled else n)
                    assert v[signal]==sign
                    count+=1
    out=fw.ROOT/'builds/position-fpga-exp'
    fw.build(out,data,[spec])
    import json
    (out/'patch.json').write_text(json.dumps(spec,indent=2))
    print('Casos',count,'bits de INIT',sum(b.bit_count()for p in edits for b in bytes.fromhex(p['xor'])))
if __name__=='__main__':run()
