"""Explora se algum outro seletor transmite o campo de profundidade."""
from depth import *
def sweep():
    em=Emu()
    changes=[]
    stalled=[]
    for cmd in range(256):
        if cmd==0x5a:continue
        outputs=[]
        for depth in range(3):
            fields={S:word(depth,1),S+1:word(22,1),S+2:word(1,1),S+0x428:word(1,1),S+0x42b:word(22,1)}
            status=em.run(DISPATCH,cmd,mem=fields,limit=15000)
            outputs.append((status,em.text()))
        if any(status!='ret' for status,_ in outputs):stalled.append(hex(cmd))
        if len(set(outputs))>1:changes.append([hex(cmd),*outputs])
    print('Mudanças',changes,'pendentes',stalled)
    print('255 seletores, 3 profundidades, base 22, Normal, 0x5A excluído')
if __name__=='__main__':sweep()
