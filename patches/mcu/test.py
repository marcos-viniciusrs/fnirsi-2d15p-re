"""Emulação diferencial da posição e dos índices. Executar na raiz com .venv/bin/python."""
from pathlib import Path
import csv,hashlib,json,subprocess,sys,tempfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'tools'))
from mcu import Emu,DISPATCH,S,word,OFF,APP,BASE
from versions import load,descriptors
from indices import indices
from apply import convert
import random

def build():
    with tempfile.TemporaryDirectory() as temp:
        obj=Path(temp)/'pos.o'
        bin=Path(temp)/'pos.bin'
        subprocess.run(['clang','-target','armv8m.main-none-eabi','-mcpu=cortex-m33','-c',here/'position.s','-o',obj],check=True)
        subprocess.run(['llvm-objcopy','-O','binary','-j','.text',obj,bin],check=True)
        return bin.read_bytes()

def query(em,cmd,fields,rx=(0,)):
    assert em.run(DISPATCH,cmd,mem={S+off:data for off,data in fields.items()},rx=rx,limit=100000)=='ret',em.status
    return {frame[0][1]:frame[1][1] for frame in em.transfers() if len(frame)==2}

def output(tx,addr):
    return sum(tx[addr+i]<<8*i for i in range(4))

def cases():
    rng=random.Random(414)
    for _ in range(500):
        yield rng.randrange(4),rng.randrange(31),rng.randrange(2000001),rng.randrange(2000001)
    for field in (0,1,2,3):
        for time in (0,16,21,22,23,30):
            for first,second in [(0,0),(1,0),(0,1),(0,49999),(0,50000),(0,50001),(123456,456789),(1999999,0),(0,1999999),(1999999,1999999)]:
                yield field,time,first,second

def sha(data):return hashlib.sha256(data).hexdigest()

def main():
    patch=build()
    offset=0x50d6-OFF
    old=APP[offset:offset+54]
    assert len(patch)==len(old)
    rows=[]
    positions=[]
    changes=[]
    for ver,fw in load():
        if not ver.startswith('2.'):continue
        name,base,app=next(e for e in descriptors(fw) if e[0].startswith('APP'))
        idx=app.index(old)
        assert app.count(old)==1 and base==OFF
        assert app[idx+54:idx+58]==APP[offset+54:offset+58]
        new=app[:idx]+patch+app[idx+54:]
        em=Emu(app)
        mod=Emu(new)
        for field,time,first,second in cases():
            data=word(first)[::-1]+word(second)[::-1]
            rx=[v for c in data for v in (0,0,c)]
            fields={0x428:bytes([field,0,0,time])}
            tx=query(em,140,fields,rx)
            assert query(mod,140,fields,rx)==tx
            assert indices(field428=field,field42b=time,first=first,second=second)==(output(tx,148),output(tx,152)),(field,time,first,second)
            rows.append([ver,field,time,first,second,output(tx,148),output(tx,152)])
        for control in (0,1):
            for opt in (0,1):
                for time in (0,1,2,16,22):
                    scale=10**(time//3)*[1,2,4][time%3]
                    for value in (-500,-200,-199,-198,-1,0,1,198,199,200,500):
                        fields={0x1:bytes([time]),0x2f:bytes([control]),0x3de:bytes([opt]),0x20:word(value*scale,8)}
                        reg=query(em,9,fields)[9]
                        assert query(mod,9,fields)[9]==reg
                        original=output(query(em,26,fields),26)
                        result=output(query(mod,26,fields),26)
                        expected=(abs(value) if not control else min(abs(value),198)) | (0x80000000 if value<0 else 0)
                        if opt:expected=original
                        assert result==expected,(ver,value,control,original,result)
                        if abs(value)<=198 or not control:assert result==original
                        positions.append([ver,control,opt,reg,time,value,hex(original),hex(result)])
        changes.append(dict(version=ver,filename=name,app_sha256=sha(app),patched_app_sha256=sha(new),bin_sha256=sha(fw),bin_offset=base+idx,app_offset=idx,old=old.hex(),new=patch.hex()))
        print(ver,hex(base+idx),len(patch))
    for fn,cols,records in [('indices.csv','version field428 field42b first second out94 out98',rows),('position.csv','version field2f field3de reg09 time value original patched',positions)]:
        with (here/fn).open('w') as f:
            writer=csv.writer(f)
            writer.writerow(cols.split())
            writer.writerows(records)
    (here/'manifest.json').write_text(json.dumps(dict(id='MCU-POS-198-EXP',changes=changes),indent=2))
    for ver,fw in load():
        if not ver.startswith("2."):continue
        app=next(e[2] for e in descriptors(fw) if e[0].startswith("APP"))
        assert convert(convert(app,False),True)==app
    print(len(rows),len(positions))
if __name__=='__main__':main()
