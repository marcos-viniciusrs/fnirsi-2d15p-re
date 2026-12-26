"""Classes anônimas da malha de relógios. Sem nomes físicos GCLK ou frequência presumida."""
from learn_routes import *
FLAGS=[54*f+k for f in range(5)for k in range(24,30)]
# Dois subespaços recorrentes. Atribuição M/L por associação com os Q observados nos circuitos.
M=[0,2,3,4,6,12,13,14,17,20,21,23,24,25,26,29]
L=[k for k in range(30) if k not in M]
def indices(val,group):return tuple(i for i in group if val>>i&1)
def ckname(group,sig):return group+'_'+'_'.join(map(str,sig))
def label(val,grp):
    return ckname(grp,indices(int(val),M if grp=='M' else L))
def local_codebook():
    # Busca de fontes pela interseção de sinais ativos, independente do bitstream do aparelho.
    counts=defaultdict(Counter)
    for p in (OUT/r['folder']/'cram.bin' for r in references()):
        bits=build_bits(cram(p));code=enc(bits,FLAGS)
        mask=np.column_stack([sel(bits,f'LOCAL{k}')!=0 for k in range(8)])
        for group,n in [('M',2),('L',1)]:
            through=np.zeros(len(TILES),bool)
            for dr in 'NSEW':
                key=f'{dr}1BEG{n}'
                v=next(int(v)for v,src in RULES[key]['codes'].items()if src==['FX6'])
                through|=sel(bits,key)==v
            for i in through.nonzero()[0]:
                c=counts[label(code[i],group)]
                c['n']+=1
                for b in range(8):c[b]+=int(mask[i,b])
    rows=[];fit={}
    for k,c in sorted(counts.items()):
        good=[j for j in range(8) if c[j]==c['n'] and c['n']>=10]
        if len(good)==1:fit[k]='LOCAL'+str(good[0])
        rows.append(dict(key=k,n=c['n'],**{f'LOCAL{j}':c[j]for j in range(8)},selected=fit.get(k,'')))
    writecsv(ARC/'clock_local.csv',rows)
    save(ARC/'clock_local.json',fit,True)
    print('calibrated',fit)
if __name__=='__main__':local_codebook()
