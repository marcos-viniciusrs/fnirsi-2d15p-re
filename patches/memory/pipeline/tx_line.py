"""Compara a saída da LUT MISO com a RAM sintética e o consumidor Thumb."""
from spi import Spi,write,cs,random
from pathmap import OUT,sys
sys.path.insert(0,str(OUT.parents[1]/'navigation'))
from line import line
from mcu import APP
import struct

def main():
    sp=Spi()
    buf=random.Random(37).randbytes(1024)
    rows=[]
    for delay in (1,2,3):
        raw,loads,adr=sp.transact(90,802,buf,read_delay=delay)
        assert loads==list(range(14,6416,8))
        assert adr==[(2+8*i,20+i) for i in range(802)]
        bits=f'{int.from_bytes(raw,"big"):06416b}'
        matches=[]
        for phase in range(9,17):
            part=int(bits[phase:phase+6400],2).to_bytes(800,'big')
            if part in buf:matches.append((phase,buf.index(part)))
        (phase,start),=matches
        assert phase==15
        corrected=(int.from_bytes(raw,'big')>>1).to_bytes(802,'big')
        words=struct.unpack('>400H',buf[start:start+800])
        observed=line(APP,raw)
        aligned=line(APP,corrected)
        assert aligned==words[4:]+words[:4]
        errors=sum(a!=b for a,b in zip(aligned,observed))
        rows.append(('0x5A',delay,802,len(loads),phase,start,errors))
        print('delay',delay,'first bit',phase,'RAM byte',start,'raw mismatches',errors)
    for cmd,n in zip(range(91,96),(402,402,3,3,3)):
        raw,loads,adr=sp.transact(cmd,n,buf)
        assert not loads and not any(raw)
        rows.append((hex(cmd),1,n,len(loads),'','',''))
    print(len(cs),'FF; 0x5B..5F sem carga TX no estado simulado')
    write('tx_line','cmd delay bytes tx_loads first_bit ram_start raw_word_mismatches',rows)
if __name__=='__main__':main()
