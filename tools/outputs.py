"""Modelo específico de seleção de saídas de PLB, estimado só com projetos de referência."""
from refine import *
from learn_routes import PT
def supported(mat):
    tiles=[t for t in TILES if t['kind']=='plb']
    bits=windows(tiles,mat);rules=book('plb')
    data={};attrs={k:bits[:,off].astype(bool) for off,k,expr,v in rules['attrs']}
    for slot in range(8):
        s,i=divmod(slot,2)
        init={k:bits[:,v].any(axis=1) for k,v in rules['memory'].items() if k[0]==str(s) and k[-1]==str(i)}
        q=sel(bits,'MI'+str(slot))!=0
        for off,n,expr,r in rules['attrs']:
            if f'SLICE{s}.REG{i}_SD' in r[0]:q|=attrs[n]
        data['Q'+str(slot)]=q
        cy=attrs[f'MC1_RIPMODE{i}_S{s}']
        if s<2:
            data['F'+str(slot)]=init[f'{s}.LUT{i}']|cy|attrs['MC1_DISRAM']
            data['FX'+str(slot)]=cy|attrs[f'MC1_FXMUXON_S{s}']
        else:
            data['F'+str(slot)]=init[f'{s}.LUTF{i}']|cy|attrs[f'MC1_F{i}MUXLUT5_S{s}']|attrs['MC1_DISRAM']
            data['FX'+str(slot)]=init[f'{s}.LUTG{i}']|cy|attrs[f'MC1_FX{i}MUXLUT4G_S{s}']|attrs['MC1_DISRAM']
    return bits,data
def run():
    fit=learned()
    candidates=defaultdict(list)
    for (k,v),r in fit.items():
        if r['status']=='non_wire' and re.fullmatch(r'(F|FX|Q)[0-7]',r['al3_source']):candidates[k].append(v)
    paths=[OUT/r['folder']/'cram.bin' for r in references()]+[DIFF,RAW/'cram.bin']
    stats=defaultdict(lambda:np.zeros((3,25),dtype=np.int32))
    for i,p in enumerate(paths):
        mat=cram(p);bits,data=supported(mat)
        opt=np.column_stack(list(data.values()))
        which=2 if i==len(paths)-1 else 1 if p==DIFF or i%5==2 else 0
        for k,values in candidates.items():
            codes=sel(bits,k)
            for v in values:
                mask=codes==v
                a=stats[k,v][which,:];a[0]+=int(np.sum(mask));a[1:]+=np.sum(~opt[mask],axis=0,dtype=np.int32)
    names=list(data);rules=[];patches=defaultdict(dict)
    for (dst,v),m in sorted(stats.items()):
        old=fit[dst,v]['al3_source'];flip=old[:-1]+str(int(old[-1])^4)
        i=names.index(old)+1;j=names.index(flip)+1
        good=m[:,i];other=m[:,j]
        low=m[0,1:].argsort()[:3]
        who=names[low[0]]
        # Leva a variante ±4 apenas se os exemplos de treino e de controle forem compatíveis.
        # Em saltos unitários, trilhas pares tomam o banco baixo; ímpares o alto.
        # A hipótese é confinada ao caso em que a compatibilidade muda radicalmente.
        swap=bool(re.fullmatch('[NSEW]1BEG[02]',dst) and m[0,0]>=12 and m[1,0]>=2
                  and other[0]<=m[0,0]*.02 and other[1]<=m[1,0]*.03
                  and good[0]>=m[0,0]*.08 and good[0]>=3)
        if swap:patches[dst][v]=flip
        rules.append(dict(dst=dst,code=v,original=old,alternate=flip,train=m[0,0],old_miss=good[0],alt_miss=other[0],hold=m[1,0],old_hold=good[1],
             alt_hold=other[1],n_v07=m[2,0],old_v07=good[2],alt_v07=other[2],best=who,best_n=m[0,low[0]+1],second=names[low[1]],second_n=m[0,low[1]+1],swap=int(swap)))
    writecsv(ARC/'outputs_fit.csv',rules)
    save(ARC/'outputs_patch.json',patches,True)
    print('swapped',sum(map(len,patches.values())),Counter(re.sub('[0-9]$','',k)for k,d in patches.items() for _ in d))
    print('old incompatible',sum(x['old_v07']for x in rules),'new',sum(x['alt_v07']if x['swap']else x['old_v07']for x in rules))
if __name__=='__main__':run()
