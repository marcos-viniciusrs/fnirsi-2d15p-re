"""Teste exaustivo de mutações unitárias no cone do comparador estabilizado."""
from trigger26 import samples,level,mode,ffs,lut,fx,state
from apply import HERE
import csv
from pathlib import Path

N=524288
ones=(1<<N)-1
def column(i):
    offset=1<<i
    return (ones//((1<<(2*offset))-1))*(((1<<offset)-1)<<offset)
values={'0':0,'1':ones,'?':ones,state:column(8)}
values.update({q:column(i) for i,q in enumerate(samples)})
values.update({q:column(9+i) for i,q in enumerate(level+mode)})
truth=[int(v,16) for v in Path('reconstruction/v07/trigger_vectors.hex').read_text().split()]
expected=sum(v<<(i*256) for i,v in enumerate(truth))
desired=0
for m in range(4):
    for t in range(256):
        for p in range(2):
            lim=[max(0,t-p*7),min(255,t+(1 if p else 8)),t|1,t|1][m]
            desired |= ((1<<256)-(1<<lim)) << (((m*256+t)*2+p)*256)
def evaluate(mutation=None):
    cache=values.copy()
    def ev(q):
        if q in cache:return cache[q]
        if q in ffs:
            x=ev(ffs[q]['d'])
        elif q in fx:
            assert q=='x5y57.FX0'
            s=ev(fx[q]['MI'])
            x=(s&ev('x5y57.F1'))|(~s&ev('x5y57.F0'))
        else:
            r=lut[q]
            pins=[ev(r[k]) for k in 'ABCD']
            def calc(bank):
                init=int(r['init'+bank],16)
                if mutation and mutation[:2]==(q,bank):init^=1<<mutation[2]
                v=[ones*((init>>i)&1) for i in range(16)]
                for pin in pins:v=[a^((a^b)&pin) for a,b in zip(v[::2],v[1::2])]
                return v[0]
            x=calc('f')
            if r['lut5']=='1':
                x^=(x^calc('g'))&ev(r['E'])
        cache[q]=x
        return x
    return ev(ffs[state]['d']),set(cache)-set(values)
base,used=evaluate()
assert base==expected
if __name__=="__main__":
    rows=[]
    for row in csv.DictReader((HERE/'init.csv').open()):
        node=row['node']
        if node not in used:continue
        bank='g' if 'LUTG' in row['bank'] else 'f'
        result,_=evaluate((node,bank,int(row['bit'])))
        rows.append(dict(**row,changed=(base^result).bit_count(),errors=(desired^result).bit_count(),
                         regressions=((base^result)&~(base^desired)).bit_count()))
    with (HERE/'mutations.csv').open('w')as fp:
        writer=csv.DictWriter(fp,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print('original', (base^desired).bit_count(),'testes',len(rows),'melhor',min(r['errors']for r in rows),'melhor sem regressões',min(r['errors']for r in rows if not r['regressions']))
