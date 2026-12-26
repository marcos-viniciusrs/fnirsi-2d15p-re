"""Procura uma substituição de uma LUT com os demais fios fixos.
Cada bit de uma tabela é variável independente. Confere a possibilidade de
satisfazer todos os 524288 resultados com a mesma tabela.
"""
from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from trigger26 import ffs,lut,fx,level,mode,samples,state,ones,vectors,logic

def evaluate(m,t,p,force=None):
    values={'?':ones,'0':0,'1':ones,state:p*ones}
    values.update({q:ones*((t>>i)&1)for i,q in enumerate(level)})
    values.update({q:ones*((m>>i)&1)for i,q in enumerate(mode)})
    values.update(vectors)
    used={}
    def ev(q):
        if q in values:return values[q]
        if q in ffs:x=ev(ffs[q]['d'])
        elif q in fx:
            s=ev(fx[q]['MI'])
            x=(s&ev('x5y57.F1'))|(~s&ev('x5y57.F0'))
        else:
            r=lut[q]
            pins=[ev(r[k])for k in 'ABCD']
            if r['lut5']=='1':pins.append(ev(r['E']))
            used[q]=pins
            x=logic(r['initf'],pins[:4])
            if len(pins)==5:x^=(x^logic(r['initg'],pins[:4]))&pins[4]
            if force and q==force[0]:x=force[1]
        values[q]=x
        return x
    return ev(ffs[state]['d']),used

def target(m,t,p):
    boundary=[max(0,t-7*p),min(255,t+8-7*p),t|1,t|1][m]
    return ones ^ ((1<<boundary)-1)

def run():
    candidates={key:[0,0,0] for key in evaluate(0,0,0)[1]}
    for m in range(4):
        for t in range(256):
            for p in (0,1):
                original,used=evaluate(m,t,p)
                expected=target(m,t,p)
                for q,pins in used.items():
                    zero,one,conflict=candidates[q]
                    if conflict:continue
                    a,_=evaluate(m,t,p,(q,0))
                    b,_=evaluate(m,t,p,(q,ones))
                    if (a^expected)&(b^expected):
                        candidates[q][2]=1
                        continue
                    choose1=a^expected
                    choose0=b^expected
                    for i in range(1<<len(pins)):
                        mask=ones
                        for j,wire in enumerate(pins):
                            mask &= wire if i>>j&1 else ~wire
                        if mask&choose1:one|=1<<i
                        if mask&choose0:zero|=1<<i
                    candidates[q]=[zero,one,2 if zero&one else 0]
    with Path(__file__).with_name('fit.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['output','must_zero','must_one','reason'])
        for k,(zero,one,reason) in candidates.items():
            writer.writerow([k,hex(zero),hex(one),['possible','unreachable','contradiction'][reason]])
    print('Candidatos',len(candidates),'soluções',[k for k,v in candidates.items()if not v[2]])
if __name__=='__main__':run()
