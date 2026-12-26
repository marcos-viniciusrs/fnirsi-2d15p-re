#!/usr/bin/env python3
"""Compara a seleção de fios da mesma família com 34 CRAMs publicadas.
Determina a fonte compatível por interseção dos condutores efetivamente alimentados.
O alvo v0.7 fica fora da calibração. Não resolve trocas entre saídas de célula sem código de presença.
"""
from refs import *
TILES=[t for t in tilemap() if t['kind'] in ('plb','pib')]
PT={(t['x'],t['y']):i for i,t in enumerate(TILES)}
RULES=book('plb')['mux']
WIRES=sorted(w for w in RULES if iswire(w))
SRC=sorted({v for k in RULES.values() for vv in k['codes'].values() for v in vv if iswire(origin(10,10,v)[2])})
# Um sinal pode ser diferente em EG4. O universo inclui todas as direções, comprimentos e trilhas.
SRC=sorted(set(SRC)|{d+str(n)+s+str(i) for d in 'NEWS' for n in (1,2,6) for s in (['END']if n==1 else ['MID','END'])for i in range(4 if n==1 else 8)})
def upstream():
    print('TILES',len(TILES),'origens diretas candidatas',len(SRC),flush=True)
    n=len(WIRES);out=np.empty((len(TILES),len(SRC)),dtype=np.int32)
    for j,s in enumerate(SRC):
        for i,t in enumerate(TILES):
            x,y,w=origin(t['x'],t['y'],s)
            out[i,j]=PT[x,y]*n+WIRES.index(w)
    return out
def build_bits(cm):
    # Mesmas coord. dos bits nas 27 primeiras linhas dos dois tipos.
    f=np.array([t['frame'] for t in TILES])
    b=np.array([t['bit'] for t in TILES])
    return cm[f[:,None]+np.arange(1458)[None,:]//54,b[:,None]+np.arange(1458)[None,:]%54]
def sel(bits,port):return enc(bits,RULES[port]['offsets']).astype(np.uint16)
def evaluate():
    paths=[(OUT/r['folder']/'cram.bin',r['folder'])for r in references()]
    subset=[(p,k)for p,k in paths]+[(DIFF,'v06'),(RAW/'cram.bin','v07')]
    upstream_id=upstream()
    keys=[k for k in RULES if (RULES[k]['ok']) or k in ['E4','E5','E6','E7']]
    stats=defaultdict(lambda:np.zeros((3,1+len(SRC)),dtype=np.int32))
    sets=Counter()
    for ri,(p,name) in enumerate(subset):
        idx=2 if name=='v07' else 1 if name=='v06' or ri%5==2 else 0
        sets[idx]+=1
        bits=build_bits(cram(p))
        driven=np.column_stack([sel(bits,k)!=0 for k in WIRES])
        attached=driven.ravel()[upstream_id]
        for k in keys:
            code=sel(bits,k)
            ords=code.argsort()
            vals,pos,n=np.unique(code[ords],return_index=True,return_counts=True)
            for v,l,c in zip(vals,pos,n):
                if v:
                    picks=ords[l:l+c]
                    q=stats[k,int(v)]
                    q[idx,0]+=c
                    q[idx,1:]+=np.count_nonzero(~attached[picks],axis=0)
    print('basis',sets)
    rows=[];changes={}
    for (k,v),q in sorted(stats.items()):
        nx=q[:,0];errors=q[:,1:]
        original=RULES[k]['codes'].get(str(v),['?'])[0]
        if k in SRC:errors[:,SRC.index(k)]=nx # auto-origem irrelevante
        winners=np.argsort(errors[0])
        first,second=winners[:2]
        allok=errors[0,first]==0 and errors[1,first]==0
        new=SRC[first]
        baseerr=errors[:,SRC.index(original)] if original in SRC else None
        if int(nx[0])>=12 and int(nx[1])>=2 and allok and errors[0,second]>=3:
            status='stable' if new==original else 'alternative' if original in SRC or not RULES[k]['ok'] else 'reroute_output'
        else:status='unresolved' if original in SRC or not RULES[k]['ok'] else 'non_wire'
        rows.append(dict(dst=k,code=v,al3_source=original,best=new,second=SRC[second],status=status,
                train=nx[0],hold=nx[1],test=nx[2],miss1=errors[0,first],miss2=errors[0,second],hold_miss=errors[1,first],test_miss=errors[2,first],
                al_train_miss=baseerr[0] if baseerr is not None else '',al_test_miss=baseerr[2] if baseerr is not None else ''))
        if status in ('alternative','reroute_output'):
            changes.setdefault(k,{})[v]=new
    writecsv(ARC/'wire_fit.csv',rows)
    print('status',Counter(r['status'] for r in rows))
    for st in ['alternative','stable','reroute_output','unresolved','non_wire']:
        sub=[r for r in rows if r['status']==st]
        print(st,'v07',sum(r['test'] for r in sub),'not_driven',sum(r['test_miss'] for r in sub),'old_miss',sum(r['al_test_miss'] or 0 for r in sub),'alt_source',Counter(r['al3_source']for r in sub).most_common(3))
    save(ARC/'wire_overrides.json',changes,True)
if __name__=='__main__':evaluate()
