#!/usr/bin/env python3
"""Leitor offline da seção FNIRSI e de .bit EG4. Offsets sempre em bytes da origem indicada.
Ver prjtang/docs/architecture/bitstream_format.rst e reports/evidencias.md.
Não calcula de novo os CRC já registrados. Não é um gravador."""
import csv, json, argparse, struct, sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
INPUT=BASE/'bitstreams/FPGA_2D15P_v0.7.bin'
RAW=BASE/'reconstruction/raw'

def writecsv(p,rows,keys=None,delimiter=','):
    with open(p,'w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=keys or list(rows[0]),delimiter=delimiter)
        w.writeheader()
        w.writerows(rows)
def save(p,d,pretty=False):
    Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n')
def chunks(data):
    """TD .bit encapsula cada comando ou conjunto de frames com contador em bits."""
    i=data.index(b'\n\n')+2
    while i+2<=len(data):
        size=int.from_bytes(data[i:i+2],'big')
        k=(size+7)//8
        yield i+2,data[i+2:i+2+k]
        i+=2+k
def parse(data):
    p=data.index(b'\xcc\x55\xaa\x33')+4
    meta={};frames=[];eds=[]
    isbit=data.startswith(b'#')
    rc=iter(chunks(data)) if isbit else None
    if isbit:
        for i,c in rc:
            if c==bytes.fromhex('cc55aa33'):break
    while True:
        if isbit:p,c=next(rc)
        else:c=data[p:p+4+int.from_bytes(data[p+2:p+4],'big')]
        tag=c[0]|0x80
        if tag==0xec:
            if not isbit or int.from_bytes(c[2:4],'big')==1259:break
            # Subcargas TD 4.6 anteriores à configuração integral.
            for _ in range(int.from_bytes(c[2:4],'big')):next(rc)
            continue
        if isbit and (not any(c) or len(c)>166):continue
        if len(c)<6:raise ValueError(f'Comando truncado {p:#x}')
        meta[f'{tag:02x}']={'offset':p,'payload':c[4:-2].hex(),'flags':c[1]}
        p+=len(c)
    count,size=struct.unpack('>HH',bytes.fromhex(meta['c7']['payload']))
    edsize=int(meta['c8']['payload'],16)
    if (count,size,edsize)!=(1259,488,1152):raise ValueError('Geometria não EG4')
    if not isbit:
        if data[p:p+4]!=struct.pack('>HH',0xecf0,count):raise ValueError('Contagem EC')
        for j in range(count):
            frames.append((p+4,data[p+4:p+4+size]))
            p+=size+6
        p=data.index(b'\xed\0',p,p+64)
        while data[p]==0xed:
            eds.append((p+4,int.from_bytes(data[p+1:p+4],'big'),data[p+4:p+4+edsize]))
            p+=edsize+10
    else:
        def records():
            yield p,c
            yield from rc
        for pos,r in records():
            if len(r) in (size+6,size+2) and len(frames)<count:
                prefix=0
                frames.append((pos+prefix,r[prefix:prefix+size]))
            elif len(r)>=edsize+4 and (r[0]|0x80)==0xed:
                eds.append((pos+4,int.from_bytes(r[1:4],'big'),r[4:4+edsize]))
    if len(frames)!=count or any(len(d)!=size for _,d in frames) or any(len(d)!=edsize for _,_,d in eds):
        raise ValueError('Dados truncados')
    return meta,frames,eds
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path,nargs='?',default=INPUT)
    ap.add_argument('-o',type=Path,default=RAW)
    a=ap.parse_args()
    raw=a.o
    raw.mkdir(parents=True,exist_ok=True)
    data=a.source.read_bytes()
    h,f,e=parse(data)
    cells=[]
    save(raw/'header.json',h,True)
    (raw/'cram.bin').write_bytes(b''.join(d for p,d in f))
    writecsv(raw/'frames.csv',[dict(frame=i,data_offset=p,bits=len(d)*8,ones=int.from_bytes(d).bit_count()) for i,(p,d) in enumerate(f)])
    rows=[]
    for i,(p,ad,d) in enumerate(e):
        nm=f'ED{ad:04X}';kind='PLL_CONFIG' if ad>>8==1 else 'RAM_INIT'
        ones=int.from_bytes(d).bit_count()
        rec=dict(record=i,address=ad,name=nm,data_offset=p,bits=len(d)*8,ones=ones,kind=kind)
        rows.append(rec)
        if ones:(raw/(nm+'.bin')).write_bytes(d)
        cells.append(dict(**rec,physical_site=None,ports=None,interpretation='unknown'))
        if a.source.resolve()==INPUT and ad==0x2b:
            words=[int(f'{int.from_bytes(d):09216b}'[j:j+9],2) for j in range(0,9216,9)]
            (BASE/'verilog/sine.hex').write_text(''.join(f'{x:03x}\n' for x in words))
            cells[-1].update(interpretation='sine_MSB9',layout=[1024,9],active_bits=list(range(8)),init='verilog/sine.hex')
    writecsv(raw/'ed.csv',rows,['record','address','name','data_offset','bits','ones','kind'])
    net=dict(stage='A0',device_id=h['f0']['payload'],source=a.source.name,frames=len(f),bit_order='MSB0',
             cells=cells,nets=[],unresolved=['physical sites','clock','ports','routing'])
    save(raw/'ed.json',net,True)
    if a.source.resolve()==INPUT: save(BASE/'netlists/01_ed.json',net,True)
    print(a.source.name,h['f0']['payload'],len(f),'frames,',len(e),'ED, nonzero:',[(x['name'],x['kind'],x['ones']) for x in rows if x['ones']])
if __name__=='__main__':main()
