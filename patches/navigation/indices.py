"""Modelo candidato do despacho original 0x8C. Vetores sintéticos, sem alteração da APP."""
from probe import apps,Navigation,struct
from depth_trace import save
from itertools import product

def stock(a,b,mode,tb):
    if mode!=2 and tb>=22:b=25000
    d=b-a
    if d<=0:d+=50000*min(41,max(1,(-d+49999)//50000))
    s=(b+a)&0xffffffff
    s-=50000*min(40,max(0,(s-1)//50000))
    return tuple((x-bool(x))&0xffffffff for x in (d,s))

def run(nav,a,b,mode,tb,depth):
    rx=[z for x in struct.pack('>II',a,b) for z in (0,0,x)]
    assert nav.run(nav.dispatch,140,rx=rx,fields={0:depth,0x428:mode,0x42b:tb})=='ret'
    frames=nav.em.transfers()
    assert [f[0][1] for f in frames]==list(range(140,156))
    return struct.unpack('<II',bytes(f[1][1] for f in frames[8:]))

def main():
    rows=[]
    cases=[(0,0),(1,0),(0,1),(100,100),(49999,0),(50000,0),(50001,0),(0,50001),(25000,25000),(2050000,0),(2050001,0),(2097151,0),(2000000,49999),(100001,1),(1,2097151)]
    for ver,app in apps():
        nav=Navigation(app)
        for (a,b),mode,tb,depth in product(cases,(0,2),(21,22),range(3)):
            x,y=run(nav,a,b,mode,tb,depth)
            assert (x,y)==stock(a,b,mode,tb),(ver,a,b,mode,tb,x,y,stock(a,b,mode,tb))
            rows.append((ver,a,b,mode,tb,depth,x,y,x&0x1fffff,y&0x1fffff))
    save('indices','app A B mode428 base42b depth SPI94 SPI98 low21_94 low21_98',rows)
    print(len(rows),'casos concordam com o modelo de redução limitada')
if __name__=='__main__':main()
