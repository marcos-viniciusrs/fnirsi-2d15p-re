"""Cruza nomes do visor, despacho MCU e lógica de override em CLK3."""
import csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from mcu import Emu,S,word,DISPATCH,APP,VA,readword
from trigger26 import ffs,reg,lut,fx,cells
from sim_validate import eval_subcircuit

def run():
    names=[]
    for a in range(0x59fbc,0x59fc8,4):
        i=readword(APP,a-VA)-VA
        names.append(APP[i:APP.index(b'\0',i)].decode())
    assert names==['Auto','Normal','Single']
    em=Emu()
    rows=[]
    for mode,name in enumerate(names):
        for time in range(32):
            for option in (0,1):
                fields={S:word(option,1),S+1:word(time,1),S+2:word(mode,1)}
                sent=[]
                for cmd in [1,2]:
                    assert em.run(DISPATCH,cmd,mem=fields)=='ret'
                    sent.append(em.transfers()[0][1][1])
                r1,r2=sent
                assert r1==(time|option<<5) and r2==mode<<6
                state={reg[1,i]:r1>>i&1 for i in range(5)}
                state[reg[2,7]]=r2>>7
                override=eval_subcircuit(['x26y53.F1'],state,lut,fx,cells,[])['x26y53.F1']
                assert override==int(time>=22 and mode!=2)
                rows.append([name,time,option,hex(r1),hex(r2),override])
    with Path(__file__).with_name('modes.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['mode','timebase','S0','reg01','reg02','override'])
        w.writerows(rows)
    print(len(rows),'casos',names)
if __name__=='__main__':run()
