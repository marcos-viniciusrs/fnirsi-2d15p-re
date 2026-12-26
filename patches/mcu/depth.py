"""Compara profundidade no menu e no despacho de comandos, com RAM sintética."""
from pathlib import Path
import csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from mcu import Emu,S,word,DISPATCH,APP,VA,dis

def main():
    labels={}
    for addr,ptr in [(0x212dc,0x7b265),(0x21388,0x7b241),(0x21438,0x7b246)]:
        label=APP[ptr-VA:APP.index(b'\0',ptr-VA)].decode()
        code=list(dis(addr,16,False))
        cmp=next(x for x in code if x.mnemonic=='cmp')
        mode=int(cmp.op_str.split('#')[1],0)
        assert code[0].mnemonic.startswith('ldrb')
        labels[mode]=label
    assert labels=={0:'10K',1:'100K',2:'1M'}
    em=Emu()
    rows=[]
    for tb in (0,21,22,30):
        for mode in (0,1,2):
            for cmd in (1,2,5,9,0x1a,0x28,0x8c):
                results=[]
                for depth in range(3):
                    fields={S:word(depth,1),S+1:word(tb,1),S+2:word(mode,1),S+0x428:word(mode,1),S+0x42b:word(tb,1)}
                    status=em.run(DISPATCH,cmd,mem=fields,limit=100000)
                    assert status=='ret',(status,cmd)
                    results.append(em.text())
                if cmd==1:
                    assert [int(x.split()[-1],16) for x in results]==[tb+32*i for i in range(3)]
                else:assert len(set(results))==1,(tb,mode,cmd,results)
                rows.append([tb,mode,hex(cmd),*results])
    with Path(__file__).with_name('depth.csv').open('w')as f:
        w=csv.writer(f)
        w.writerow(['time','mode','cmd',*[labels[i] for i in range(3)]])
        w.writerows(rows)
    print(labels,len(rows)*3,'execuções. Só 0x01 muda nos casos testados.')
if __name__=='__main__':main()
