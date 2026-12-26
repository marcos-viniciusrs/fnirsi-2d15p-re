#!/usr/bin/env python3
"""Decodificação parcial EG4 por transferência de esquema aberto de AL3.
Rejeita grupos de seleção se ANY descritor numérico diverge. Não lê nomes de TD.
AL3/pecostm32 fornece hipóteses a verificar, nunca anotações FNIRSI de outros modelos.
"""
from cram import *

def codebook(kind):
    rules=al(kind)
    nt=numeric_tables()
    db=next(v for k,v in nt.items() if v[2]==len(rules))[3]
    matches=[al_key(r)==v for r,v in zip(rules,db)]
    groups=defaultdict(lambda:defaultdict(list))
    bad=set();luts=defaultdict(dict);attrs=[];mismatch=[]
    for i,(r,ok) in enumerate(zip(rules,matches)):
        f,b=r['y'],r['x']
        assert f*54+b==i
        if not ok:mismatch.append(dict(kind=kind,offset=i,f=f,b=b,ref=r['name'],ref_terms=r['cnt'],terms=db[i][-1]))
        routes=[]
        for v in r['data'].values():
            if v.startswith("ARCVAL("):
                dst,src=v[7:-1].split(',')
                groups[dst][src].append(i)
                routes.append(dst)
            if v.startswith("MEMORY(") and ok and r['expr']==['A']:
                slc,key,num=v[7:-1].split(',')
                luts[slc[-1]+'.'+key][int(num)]=i
        if routes:
            assert ''.join(r['expr'])=='+'.join(r['data'])
            if len(set(routes))!=1 or not ok:bad.update(routes)
        elif ok and r['data'].get('A','')!='FALSE' and not r['data'].get('A','').startswith('MEMORY('):
            attrs.append((i,r['name'],''.join(r['expr']),list(r['data'].values())))
    mux={}
    for dst,d in sorted(groups.items()):
        loc=sorted(set(i for vv in d.values() for i in vv))
        codes=defaultdict(list)
        for src,fuses in d.items():
            val=sum(1<<loc.index(i) for i in set(fuses))
            codes[val].append(src)
        mux[dst]=dict(ok=dst not in bad,offsets=loc,codes={str(i):v for i,v in codes.items()})
    mem={k:[rec[i] for i in range(16)] for k,rec in sorted(luts.items())}
    return dict(kind=kind,count=len(rules),matched=sum(matches),mismatches=mismatch,mux=mux,memory=mem,attrs=attrs)
@lru_cache
def book(kind):
    p=ARC/(kind+'_rules.json')
    if p.exists():return json.loads(p.read_text())
    return codebook(kind)
def init_support(n):
    return ''.join(c for k,c in enumerate('ABCD') if (n^(n>>(1<<k)))&[0x5555,0x3333,0x0f0f,0x00ff][k])
@lru_cache
def classify(init):
    s=init_support(init)
    bits=init.bit_count()
    if not s:return 'CONST'
    if len(s)==1:return 'BUF' if not init&1 else 'INV'
    if bits==16>>len(s):return 'AND_lit'
    if bits==16-(16>>len(s)):return 'OR_lit'
    if all(((init>>v)&1)==((init&1)^sum((v>>'ABCD'.index(c))&1 for c in s)%2)for v in range(16)):
        return 'XOR' if not init&1 else 'XNOR'
    if len(s)==3 and bits==8:
        for j in ['ABCD'.index(c) for c in s]:
            mask=[0x5555,0x3333,0x0f0f,0x00ff][j];delta=1<<j
            t=init&mask;u=init&(~mask&0xffff)
            if len(init_support(t|t<<delta))==len(init_support(u|u>>delta))==1:return 'MUX2_lit'
    return 'LUT'+str(len(s))
def enc(bits,loc):
    return np.sum(bits[:,loc].astype(np.uint32) << np.arange(len(loc),dtype=np.uint32),axis=1,dtype=np.uint32)
def decode(mat,kind,include_zero=False):
    tiles=[t for t in tilemap() if t['kind']==kind]
    bits=windows(tiles,mat)
    rb=book(kind)
    luts=[];arcs=[];issues=[];fields={};cover=Counter()
    for key,loc in rb['memory'].items():
        vals=enc(bits,loc)
        s=int(key[0]);bank=key[2:-1];idx=int(key[-1])
        for i in (range(len(vals)) if include_zero else vals.nonzero()[0]):
            t=tiles[i];v=int(vals[i])
            luts.append(dict(tile=t['id'],x=t['x'],y=t['y'],slice=s,bank=bank,idx=idx,init=f'{v:04X}',support=init_support(v),function=classify(v)))
    for off,name,expr,terms in rb['attrs']:
        for n in bits[:,off].nonzero()[0]:
            t=tiles[n]
            fields.setdefault(t['loc'],{})[name]=off
    for dst,group in rb['mux'].items():
        vals=enc(bits,group['offsets'])
        for i in vals.nonzero()[0]:
            t=tiles[i];z=int(vals[i]);src=group['codes'].get(str(z),[])
            reason='different_descriptor' if not group['ok'] else 'no_code' if not src else 'collision' if len(src)>1 else 'unique'
            cover[reason]+=1
            if reason=='unique':
                arcs.append((t['x'],t['y'],dst,src[0],z))
            else:issues.append((t['x'],t['y'],dst,z,reason))
    return luts,arcs,issues,fields,cover
def generate():
    bad=[]
    for kind in ('plb','pib'):
        c=codebook(kind)
        save(ARC/(kind+'_rules.json'),c,True)
        bad+=c['mismatches']
        print(kind,'shape',c['matched'],'mux',sum(d['ok'] for d in c['mux'].values()),'of',len(c['mux']),'attributes',len(c['attrs']),'LUT words',len(c['memory']))
    writecsv(ARC/'mismatches.csv',bad)
def write_records(path,cols,data):
    with open(path,'w',newline='')as f:
        w=csv.writer(f);w.writerow(cols.split());w.writerows(data)
def lift(mat,out=None):
    arcs=[];issues=[];luts=[];attrs={}
    for k in ['plb','pib']:
        l,a,r,f,c=decode(mat,k)
        luts+=l;arcs+=a;issues+=r;attrs.update(f)
        print(k,'INIT!=0',len(l),dict(c),'unmatched',Counter(v[2] for v in r if v[-1]=='no_code').most_common(6))
    if out:
        out.mkdir(parents=True,exist_ok=True)
        writecsv(out/'luts.csv',luts)
        write_records(out/'switches.csv','x y dst src code',arcs)
        write_records(out/'unmatched.csv','x y dst code reason',issues)
        save(out/'settings.json',attrs)
        save(out/'summary.json',dict(luts=len(luts),switches=len(arcs),unmatched=len(issues),func=Counter(v['function'] for v in luts)),True)
    return luts,arcs,issues,attrs
if __name__=='__main__':
    generate()
    for name,path in [('v07',RAW/'cram.bin'),('led',OUT/'reference/led/cram.bin'),('v06',DIFF)]:
        print(name)
        lift(cram(path),OUT/name)
