#!/usr/bin/env python3
"""Comparação por descritor de arquivo, índice EC, endereço ED e deslocamento MSB0."""
from fpga import *
import numpy as np
import hashlib, zipfile, re
out=BASE/'reconstruction/diff'
out.mkdir(exist_ok=True)
def digest(d):return hashlib.sha256(d).hexdigest()
def descriptors(data):
    for i in (0,44):
        name=data[i:i+32].split(b'\0')[0].decode('ascii')
        start,size,end=struct.unpack_from('<III',data,i+32)
        if not 0<=start<=end<len(data) or end+1-start!=size:raise ValueError(name)
        yield name,start,data[start:end+1]
def load():
    for zf in sorted((BASE/'vendor/fnirsi').glob('2D15P*.zip')):
        with zipfile.ZipFile(zf) as z:
            fw=z.read(next(n for n in z.namelist() if n.endswith('.bin')))
        yield zf.name.split('_V')[1][:-4],fw
    yield '2.7.0.7',next((BASE/'firmware').glob('2D*.bin')).read_bytes()
def diff(a,b):
    return sum((x^y).bit_count() for x,y in zip(a,b))
def main():
    target=INPUT.read_bytes()
    h0,f0,e0=parse(target)
    baseed={a:d for p,a,d in e0}
    summary=[]; frame_rows=[]; ed_rows=[]; archived={}
    for version,fw in load():
        parts=list(descriptors(fw))
        name,off,fp=next(x for x in parts if x[0].startswith('FPGA'))
        mname,moff,mcu=next(x for x in parts if x[0].startswith('APP'))
        if version!='2.7.0.7':(out/(version+'.app')).write_bytes(mcu)
        if fp==target:h,f,e=h0,f0,e0
        else:
            h,f,e=parse(fp)
            assert h['f0']['payload']==h0['f0']['payload']
            (out/(version+'.fpga')).write_bytes(fp)
            (out/(version+'.cram')).write_bytes(b''.join(d for _,d in f))
        ed={a:d for p,a,d in e}
        frd=[diff(x,y) for (_,x),(_,y) in zip(f,f0)] if fp!=target else [0]*len(f)
        fr=[dict(version=version,frame=i,changed_bits=n,a_off=f[i][0],b_off=f0[i][0]) for i,n in enumerate(frd)]
        frame_rows+=fr
        edd=[]
        for a in sorted(set(ed)|set(baseed)):
            b1,b2=ed.get(a),baseed.get(a)
            if b1!=b2:edd.append('%04X'%a)
            nonzero=int.from_bytes(b1).bit_count() if b1 else None
            ed_rows.append(dict(version=version,address=f'0x{a:04X}',ones=nonzero,
                           changed_bits=diff(b1,b2) if b1 and b2 else None,identical=int(b1==b2),
                           other_target_address='|'.join(f'{i:04X}' for i,r in baseed.items() if r==b1 and nonzero and i!=a)))
        delta=','.join(k for k in h if h[k]!=h0.get(k))
        summary.append(dict(version=version,fpga=name,fpga_offset=off,size=len(fp),sha256=digest(fp),mcu=mname,mcu_offset=moff,mcu_size=len(mcu),
          mcu_sha256=digest(mcu),changed_frames=sum(n>0 for n in frd),changed_cram_bits=sum(frd),changed_headers=delta,changed_ED=','.join(edd),identical=int(fp==target)))
        print(version,hex(off),name,'same',fp==target,'changed EC',sum(n>0 for n in frd),sum(frd),'ED',edd,'headers',delta,'app',hex(moff),len(mcu))
    writecsv(out/'versions.csv',summary)
    writecsv(out/'frames.csv',frame_rows)
    writecsv(out/'ed.csv',ed_rows)
if __name__=='__main__':main()
