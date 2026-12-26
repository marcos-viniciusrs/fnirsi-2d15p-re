"""Calibração opcional do divisor do DDS por frequência de clock estimada ou medida."""
import argparse,struct,sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import firmware as fw
sys.path.insert(0,str(fw.ROOT/'tools'))
from mcu import Emu,S,DISPATCH,word,APP,OFF

def transmit(em,freq,khz):
    value=(freq//1000)|0x80000000 if khz else freq
    assert em.run(DISPATCH,16,mem={S+0x454:word(value)})=='ret'
    frames=em.transfers()
    assert [f[0][1]for f in frames]==[16,17,18,19]
    return int.from_bytes(bytes(f[1][1]for f in frames),'little')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--clock',type=float,default=62500000)
    args=parser.parse_args()
    clock=args.clock
    fw.require(60000000<=clock<=65000000,'Clock fora da faixa de validação')
    old=struct.pack('<d',238.0438424021515)
    new=struct.pack('<d',clock/2**18)
    data=fw.read(fw.STOCK)
    assert APP.count(old)==1 and data[0x4cf0:0x4cf8]==old
    spec=fw.make('DDS-FTW-CAL',[fw.entry(0x4cf0,old,new,'Divisor float64 de frequência')],
                 'reports/registradores.csv, reports/tabela_barramentos.md, emulação de SPI 0x10')
    spec['clock_hz']=clock
    patched=fw.apply(data,[spec])
    assert fw.apply(patched,[spec],True)==data
    a,b=Emu(),Emu(patched[OFF:OFF+len(APP)])
    rows=[]
    for hz in [1,2,10,100,999,1000,1001,10000,100000,1000000,5000000,10000000]:
        for khz in ([False,True]if hz%1000==0 else [False]):
            before,after=transmit(a,hz,khz),transmit(b,hz,khz)
            predicted=hz*2**31/clock
            assert abs(after-predicted)<1.000001
            rows.append([hz,khz,before,after,before*clock/2**31,after*clock/2**31])
    fw.build(args.output,patched,[spec])
    with (args.output/'sweep.csv').open('w')as f:
        w=csv.writer(f)
        w.writerow(['set_hz','khz_flag','ftw_stock','ftw_patch','stock_hz','patch_hz'])
        w.writerows(rows)
    print('Casos',len(rows),'1 MHz',next(r for r in rows if r[0]==1000000))
if __name__=='__main__':
    main()
