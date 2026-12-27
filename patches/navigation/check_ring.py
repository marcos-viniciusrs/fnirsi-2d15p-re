"""Comparação em RAM do despacho 2.7 e do rascunho ring.s. Não gera firmware."""
from probe import APP,OFF,Navigation
from indices import run,save,product,stock
from ring import fragments,model

def main():
    ns=(50000,100000,1000000) # parâmetros de teste, sem relação estabelecida com o menu
    buf=bytearray(APP)
    for start,data in fragments(ns):
        buf[start-OFF:start-OFF+len(data)]=data
    orig=Navigation()
    alt=Navigation(bytes(buf))
    rows=[]
    for depth,(mode,tb),a,b in product(range(3),[(0,21),(0,22),(2,22)],[-(1<<27),-50000,-1,0,1,50000,2050001,(1<<27)-1],[0,25000,2097151]):
        raw=a&0xffffffff
        old=run(orig,raw,b,mode,tb,depth)
        new=run(alt,raw,b,mode,tb,depth)
        assert new==model(a,b,mode,tb,ns[depth]),(a,b,mode,tb,depth,new)
        assert old==stock(raw,b,mode,tb),(a,b,mode,tb,depth,old,stock(raw,b,mode,tb))
        rows.append((depth,ns[depth],mode,tb,a,b,*old,*new))
    save('ring_check','depth N_test mode base A_signed B stock94 stock98 draft94 draft98',rows)
    print(len(rows),'pares originais e experimentais; diferenças',sum(r[6:8]!=r[8:] for r in rows))
if __name__=='__main__':main()
