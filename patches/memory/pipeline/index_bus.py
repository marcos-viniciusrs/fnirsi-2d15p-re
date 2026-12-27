"""Mapeia bits pela serialização em x34y32.F7 e confere cada fonte isoladamente."""
from spi import Spi,tx,write,read
from pathmap import OUT
import json

def main():
    sp=Spi()
    rows=[]
    for c in range(140,148):
        def sample(ext):
            raw,loads,_=sp.transact(c,3,ext=ext)
            assert loads==[14]
            return (int.from_bytes(raw,'big')>>1)&255
        assert sample({})==0
        expressions=tx['expressions'][f'0x{c:02X}']
        sources={q for q in sp.external if q in json.dumps(expressions)}
        masks={q:sample({q:1}) for q in sources}
        assert all(masks.values()) and sample(dict.fromkeys(sources,1))==sum(masks.values())
        for bit in range(8):
            hits=[q for q,m in masks.items() if m>>bit&1]
            assert len(hits)<=1
            rows.append(('AB'[(c-140)//4],(3-c%4)*8+bit,hex(c),bit,hits[0] if hits else '0'))
    a,b=({bit:q for name,bit,_,_,q in rows if name==k} for k in 'AB')
    assert len(set(a.values()))==28 and '0' not in a.values()
    assert all(a[k]==a[27] for k in range(28,32))
    assert len(set(b.values()))==22 and all((b[k]=='0')==(k>=21) for k in range(32))
    for start in (148,152):
        bits=[8*(int(r['addr'],16)-start)+int(r['bit']) for r in read('spi_write_truth') if start<=int(r['addr'],16)<start+4]
        assert sorted(bits)==list(range(21))
    write('index_bus','operand bit32 cmd bit8 source',rows)
    print('Janela 15..22, A com 28 fontes, extensão de',a[27],', B com 21 fontes. W94 e W98 com 21 FF cada.')
if __name__=='__main__':main()
