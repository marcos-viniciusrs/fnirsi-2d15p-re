"""Decodifica blocos SPI já separados por CS. Entrada CSV com colunas mosi,miso em hexadecimal."""
import argparse,csv,json
from pathlib import Path
from collections import defaultdict

def decode(transactions):
    bank={}
    out=[]
    packet={}
    for tx,rx in transactions:
        if len(tx)!=len(rx) or not tx:raise ValueError('Transação incompleta')
        cmd=tx[0]
        if cmd in (0x5b,0x5c,0x5d,0x5e,0x5f):
            count=400 if cmd<0x5d else 1
            if len(rx)!=count+2:raise ValueError('Comprimento de imagem inesperado')
            packet[cmd]=rx[2:]
            if cmd==0x5f and len(packet)==5:
                data=b''.join(packet[x] for x in range(0x5b,0x60))
                out.append(dict(kind='image_extra',data=data.hex(),size=len(data)))
                packet={}
        elif cmd==0x5a and len(rx)==802:
            pixels=[int.from_bytes(rx[i:i+2],'big')for i in range(2,802,2)]
            out.append(dict(kind='line',words=pixels[4:]+pixels[:4]))
        elif len(tx)==2:
            bank[cmd]=tx[1]
            if cmd==2 and 1 in bank:
                mode=(bank[2]>>6)
                out.append(dict(kind='trigger',timebase=bank[1]&31,mode=['Auto','Normal','Single','?'][mode],
                                override=(bank[1]&31)>=22 and mode<2))
            for head in (0x10,0x1a,0x94,0x98):
                if cmd==head+3 and all(i in bank for i in range(head,head+4)):
                    value=sum(bank[head+i]<<(8*i)for i in range(4))
                    row=dict(kind='write32',addr=hex(head),value=value)
                    if head==0x10:row['frequency_nominal_hz']=(value&0x7fffffff)*62500000/2**31
                    if head==0x1a:row['position']=(-1 if value>>31 else 1)*(value&0x7fffffff)
                    out.append(row)
        elif len(tx)==3:
            bank[cmd]=rx[2]
            for head in (0x28,0x35,0x8c,0x90):
                if cmd==head+3 and all(i in bank for i in range(head,head+4)):
                    raw=bytes(bank[head+i]for i in range(4))
                    if head<0x80:
                        pair=['L225','L211'] if head==0x28 else ['L160','L177']
                        out.append(dict(kind='counter_high16',addr=hex(head),**{k:int.from_bytes(raw[j:j+2],'big')for j,k in zip([0,2],pair)}))
                    else:out.append(dict(kind='read32',addr=hex(head),value=int.from_bytes(raw,'big')))
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('path',type=Path)
    args=parser.parse_args()
    with args.path.open()as f:
        transactions=[(bytes.fromhex(row['mosi']),bytes.fromhex(row['miso']))for row in csv.DictReader(f)]
    print(json.dumps(decode(transactions),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
