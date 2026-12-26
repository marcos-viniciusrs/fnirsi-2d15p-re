"""Traça o ramo após a captura. Emula as leituras SPI com um padrão conhecido."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from mcu import Emu,S,SPI,BIAS,word
from unicorn.arm_const import UC_ARM_REG_R5,UC_ARM_REG_R9
def run(start,stop,cmd):
    em=Emu()
    em.u.reg_write(UC_ARM_REG_R5,SPI+8)
    em.u.reg_write(UC_ARM_REG_R9,S)
    em.ctx=em.u.context_save()
    buf=0x80080000
    def response(e):return e.reads&255
    status=em.run(BIAS+start,mem={S+0x3ec:word(buf)},rx=response,limit=30000,stop=BIAS+stop)
    assert status=="ret",status
    size=400 if cmd<=0x5c else 1
    offset={0x5b:0,0x5c:400,0x5d:800,0x5e:801,0x5f:802}[cmd]
    data=bytes(em.u.mem_read(buf+offset,size))
    assert em.reads==2+size and data==bytes(i&255 for i in range(2,2+size)),(em.reads,data[:12].hex())
    tr=[v for _,op,addr,_,v in em.spilog if op=='W' and addr==SPI+4]
    assert tr==[cmd]+[255]*(1+size)
    print(hex(cmd),size,'bytes, leitura após 2 transferências')
    return dict(address=hex(cmd),start=hex(start),end=hex(stop),data=size,offset=offset,reads=em.reads)
if __name__=='__main__':
    rows=[run(0x44a6,0x45d4,0x5b),run(0x45ee,0x4724,0x5c),run(0x473e,0x47b6,0x5d),run(0x47cc,0x4844,0x5e),run(0x485a,0x48d2,0x5f)]
    Path(__file__).with_name('image.json').write_text(json.dumps(rows,indent=2))
