"""Candidato experimental. Adiciona 0x02[6] a x26y53.A1 e restringe override a Auto."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import firmware as fw
from route_normal import *
from trigger26 import reg,lut,fx,cells,ffs
from sim_validate import eval_subcircuit
def run():
    path=routes()
    assert path and len(path)==3 and path[0][:3]==(26,53,'A1')
    original=fw.read(fw.STOCK)
    edits=fw.lut('x26y53','0.LUT1',0x0005)
    for x,y,k,src,code in path:
        tile=TILES[PT[x,y]]
        assert tile['kind']=='plb' and rules[k,code]['status']=='stable'
        for i,offset in enumerate(RULES[k]['offsets']):
            if not code>>i&1:continue
            frame=tile['frame']+offset//54
            col=raw(tile['bit']+offset%54)
            pos=fw.FPGA+0x88+494*frame+col//8
            mask=128>>(col%8)
            assert not original[pos]&mask
            edits.append(fw.entry(pos,original[pos:pos+1],bytes([original[pos]|mask]),f'x{x}y{y}.{k} <- {src}'))
    combined={}
    for edit in edits:
        pos=int(edit['offset'],0)
        mask=int(edit['xor'],16)
        assert not combined.get(pos,0)&mask
        combined[pos]=combined.get(pos,0)|mask
    changes=[fw.entry(pos,original[pos:pos+1],bytes([original[pos]^mask]),'Normal x26y53.F1') for pos,mask in sorted(combined.items())]
    spec=fw.make('FPGA-NORMAL-EXP',changes,'patches/trigger/modes.csv, architecture/wire_fit.csv, reconstruction/v07/refined/switches.csv')
    spec['lut_changes']=[dict(site='x26y53',bank='0.LUT1',old='000F',new='0005')]
    spec['new_pips']=path
    data=fw.apply(original,[spec])
    assert fw.apply(data,[spec],True)==original
    _,frames,_=parse(data[fw.FPGA:])
    cm=np.unpackbits(np.frombuffer(b''.join(r[1]for r in frames),dtype='u1')).reshape(1259,3904)[:,RAWIDX]
    def decode_all(matrix):
        ll,a,u,f,c=decode(matrix,'plb')
        b=decode(matrix,'pib')
        ar,err=corrected(matrix,a+b[1])
        return ll,ar,u+b[2],f,err
    before,old,un,attrs,e=decode_all(mat)
    after,new,un2,attrs2,e2=decode_all(cm)
    assert set(new)-set(old)==set(path) and not set(old)-set(new)
    assert (un,attrs,e)==(un2,attrs2,e2)
    assert len(before)==len(after)
    diff=[(a,b)for a,b in zip(before,after) if a!=b]
    assert len(diff)==1
    prev,nextlut=diff[0]
    assert (prev['x'],prev['y'],prev['slice'],prev['idx'],prev['init'],nextlut['init'])==(26,53,0,1,'000F','0005')
    _,_,heads,terms,_=trace(new)
    assert heads[26,53,'A1'][0]==source
    assert set(terms[source])-set(t[source])=={(26,53,'A1')}
    assert all(heads[pin]==h[pin] for pin in h)
    assert reg[2,6]==nodename(source)
    target='x26y53.F1'
    lut[target]['initf']=nextlut['init']
    lut[target]['A']=nodename(source)
    for m in range(4):
        for time in range(32):
            st={reg[1,i]:time>>i&1 for i in range(5)}
            st.update({reg[2,6]:m&1,reg[2,7]:m>>1})
            v=eval_subcircuit([target],st,lut,fx,cells,[])[target]
            assert v==int(time>=22 and m==0)
    print('PIPs',len(path),'bits de CRAM',sum(mask.bit_count()for mask in combined.values()),'casos',128)
    out=fw.ROOT/'builds/normal-fpga-exp'
    fw.build(out,data,[spec])
    (out/'patch.json').write_text(json.dumps(spec,indent=2))
if __name__=='__main__':run()
