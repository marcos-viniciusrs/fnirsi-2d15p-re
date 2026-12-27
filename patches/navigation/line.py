"""Injeta índices em ordem de transmissão e recupera a permutação da primeira linha."""
from probe import apps,addr,BIAS,Emu,word,DISPATCH,HERE,csv,struct

def line(app,data):
    assert len(data)==802
    em=Emu(app,ramtrace=False)
    start=addr(app,DISPATCH-BIAS,24)
    stop=addr(app,0x4120,24)
    em.u.mem_write(0x40041030,word(128))
    em.u.mem_write(0x80080000,b'\xff'*804)
    assert em.run(BIAS+start,90,rx=lambda e:data[e.reads],limit=30000,stop=BIAS+stop)=='ret'
    assert em.reads==802 and em.text().startswith('5A FF')
    assert bytes(em.u.mem_read(0x80080320,4))==b'\xff'*4
    return struct.unpack('<400H',em.u.mem_read(0x80080000,800))

if __name__=='__main__':
    rows=[]
    for version,app in apps():
        words=line(app,b'\xaa\x55'+struct.pack('>400H',*range(400)))
        assert list(words)==[(i+4)%400 for i in range(400)]
        rows.extend((version,i,w,2+2*w,hex(0x80080000+2*i)) for i,w in enumerate(words))
        print(version, '400 destinos, primeiras e últimas palavras',words[:4],words[-4:])
    with (HERE/'line.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['app','column','wire_word','wire_byte_including_command','ram'])
        w.writerows(rows)
