"""Compara o evento antes e depois da alteração ao longo de sequências de CLK3."""
from pathlib import Path
import sys,json,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import firmware as fw
from route_normal import *
from trigger26 import reg,lut,fx,cells,ffs
from sim_validate import eval_subcircuit
def run():
    folder=fw.ROOT/'builds/normal-fpga-exp'
    spec=json.loads((folder/'patch.json').read_text())
    data=fw.read(folder/'pacote.zip')
    _,frames,_=parse(data[fw.FPGA:])
    cm=np.unpackbits(np.frombuffer(b''.join(r[1]for r in frames),dtype='u1')).reshape(1259,3904)[:,RAWIDX]
    tile=TILES[PT[26,53]]
    word=enc(windows([tile],cm),book('plb')['memory']['0.LUT1'])[0]
    assert word==5
    target='x26y53.F1'
    event='x27y59.F6'
    assert ffs['x27y59.Q6']['d']==event
    pin=lut[target]
    original=pin.copy()
    modified=dict(pin,initf=f'{word:04X}',A=nodename(source))
    rows=[]
    for mode in range(3):
        for time in range(32):
            s={reg[1,i]:time>>i&1 for i in range(5)}
            s.update({reg[2,6]:mode&1,reg[2,7]:mode>>1})
            for tag,version in [('original',original),('modified',modified)]:
                pin.update(version)
                s.update({'x26y53.Q1':0,'x10y57.Q3':0})
                for tick,edge in enumerate([0,0,1,0,1,1,0,0]):
                    s['x10y57.Q3']=edge
                    v=eval_subcircuit([target,event],s,lut,fx,cells,[])
                    enabled=time>=22 and mode<2 and (tag=='original' or mode==0)
                    assert v[target]==enabled and v[event]==int(edge or (tick>0 and enabled))
                    rows.append([tag,mode,time,tick,edge,v[target],v[event]])
                    s['x26y53.Q1']=v[target]
    with (folder/'events.csv').open('w')as f:
        w=csv.writer(f)
        w.writerow(['image','mode','time','cycle','edge_q','override_next','event_next'])
        w.writerows(rows)
    print('PASS',len(rows),'ciclos. Auto e Single preservados, Normal condicionado à borda.')
if __name__=='__main__':run()
