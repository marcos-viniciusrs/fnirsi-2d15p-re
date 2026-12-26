"""Comparação conservadora de funções Thumb candidatas e despacho SPI em três imagens."""
from pathlib import Path
from collections import Counter
import sys,hashlib,csv,difflib,re
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from mcu import MD,VA,APP,Emu,DISPATCH,S,word,OFF
from versions import load,descriptors
here=Path(__file__).resolve().parent
def find(app):
    functions={}
    for m in re.finditer(rb'[\x00-\xff]\xb5|\x2d\xe9[\x00-\xff][\x40-\x7f]',app):
        p=m.start()
        if p%2:continue
        ins=[]
        for x in MD.disasm(app[p:p+4096],VA+p):
            if not ins and (x.mnemonic!='push' or 'lr' not in x.op_str):break
            if len(ins)>2 and x.mnemonic=='push' and 'lr' in x.op_str:break
            operand=x.op_str
            if x.mnemonic.startswith('b') and operand.startswith('#0x'):
                dest=int(operand[1:],16)
                operand='call' if x.mnemonic in ('bl','blx') else ('rel'+str(dest-x.address))
            if '[pc,' in operand:operand='pc-relative'
            ins.append(x.mnemonic+' '+operand)
            if x.mnemonic.startswith('pop') and 'pc' in x.op_str:
                if len(ins)>=8:
                    raw=app[p:x.address-VA+x.size]
                    functions[p+VA]=(hashlib.sha256(raw).hexdigest(),ins)
                break
    return functions

def pairs(left,right):
    a,b=set(left),set(right)
    for method in ['exact','normalized','similar']:
        def key(r):
            return r[0] if method=='exact' else tuple(r[1]) if method=='normalized' else tuple(x.split()[0]for x in r[1][:6])
        lkeys=Counter(key(left[i])for i in a)
        rkeys=Counter(key(right[i])for i in b)
        rmap={key(right[i]):i for i in b}
        for i in sorted(a):
            k=key(left[i])
            if lkeys[k]!=1 or rkeys[k]!=1:continue
            j=rmap[k]
            ratio=1 if method!='similar'else difflib.SequenceMatcher(None,left[i][1],right[j][1],autojunk=False).ratio()
            if ratio<.8:continue
            yield [hex(i),hex(j),method,len(left[i][1]),len(right[j][1]),round(ratio,4)]
            a.remove(i)
            b.remove(j)
    for i in sorted(a):yield [hex(i),'','unmatched_old',len(left[i][1]),0,'']
    for j in sorted(b):yield ['',hex(j),'unmatched_new',0,len(right[j][1]),'']

def main():
    versions={v:next(d for n,o,d in descriptors(fw)if n.startswith('APP'))for v,fw in load()if v.startswith('2.')}
    models={v:find(app)for v,app in versions.items()}
    keys=list(versions)
    print('Thumb',[(k,len(v))for k,v in models.items()],flush=True)
    with (here/'diff.csv').open('w')as f:
        w=csv.writer(f)
        w.writerow(['old','new','va_old','va_new','match','n_old','n_new','ratio'])
        for k1,k2 in zip(keys,keys[1:]):
            rows=list(pairs(models[k1],models[k2]))
            w.writerows([k1,k2,*r]for r in rows)
            print(k1,k2,Counter(r[2]for r in rows),flush=True)
    # Usa a assinatura da entrada de despacho para localizar o endereço de cada APP.
    start=DISPATCH-VA
    sig=APP[start:start+24]
    with (here/'dispatch.csv').open('w')as f:
        w=csv.writer(f)
        w.writerow(['version','addr','cmd','status','tx'])
        for ver,app in versions.items():
            if app.count(sig)!=1:print('Entrada ambígua',ver);continue
            va=VA+app.index(sig)
            em=Emu(app)
            for cmd in [1,2,5,9,16,20,21,22,26,40,140]:
                status=em.run(va,cmd,mem={S+1:word(22,1),S+2:word(1,1),S+0x454:word(1000)},limit=100000)
                w.writerow([ver,hex(va),hex(cmd),status,em.text()])
            print(ver,hex(va),flush=True)
if __name__=='__main__':main()
