"""python conferir.py 2D15P_Firmware_V2.7.0.7.zip"""
from pathlib import Path
import math, sys, zipfile, struct, hashlib
with zipfile.ZipFile(sys.argv[1]) as z:
    pacote=z.read(next(n for n in z.namelist() if n.endswith('.bin')))
inicio,tamanho,fim=struct.unpack_from('<III',pacote,0x4c)
b=pacote[inicio:fim+1]
assert len(b)==tamanho and hashlib.sha256(b).hexdigest()=='649514789c54f67a9e58729072d1eab9498e9bbb73b5e4b9199739ae1fd36dfa'
assert b[0x28:0x2c].hex()=='0a014c35'
def crc(data):
    c=0
    for x in data:
        c^=x<<8
        for j in range(8):
            c=((c<<1)^(0x8005 if c&32768 else 0))&65535
    return c
for start,n,step in [(0x84,1259,494),(0x97e11,118,1162)]:
    bad=[i for i in range(n) if crc(b[start+i*step:start+(i+1)*step-(0 if n==1259 else 4)])]
    print(hex(start),n,'CRC divergentes',len(bad),bad[:10])
for i in range(118):
    p=0x97e11+1162*i
    assert b[p:p+2]==bytes.fromhex('ed00')
    if any(b[p+4:p+1156]):print(hex(p),b[p:p+4].hex())
s=''.join(f'{x:08b}' for x in b[0xa2f1b:0xa2f1b+1152])
v=[int(s[i:i+9],2) for i in range(0,len(s),9)]
assert v==[round(127+127*math.sin(2*math.pi*i/1024)) for i in range(1024)]
Path('seno.csv').write_text('indice,amplitude\n'+''.join(f'{i},{x}\n' for i,x in enumerate(v)))
Path('FPGA_2D15P_v0.7.bin').write_bytes(b)
