#!/usr/bin/env python3
"""Análise C. Mede repetição antes de atribuir semântica aos campos.
O índice na CRAM é (frame,bit_raw), com bit MSB0. Números da tabela usam bit_db."""
from geometry import *
import numpy as np, math
from functools import lru_cache

OUT=BASE/'reconstruction'
DIFF=OUT/'diff/1.2.0.6.cram'
MSB=np.arange(3892)
RAWIDX=MSB+6*(MSB>=974)+6*(MSB>=2920)
def matrix(p=RAW/'cram.bin'):
    return np.unpackbits(np.fromfile(p,'u1')).reshape(1259,3904)
def cram(p=RAW/'cram.bin'):return matrix(p)[:,RAWIDX]
def entropy(p):
    return -p*math.log2(p)-(1-p)*math.log2(1-p) if 0<p<1 else 0
def cls(t):
    f,b=t['nf'],t['nb']
    if (f,b)==(31,54):return 'plb'
    if (f,b)==(27,54):return 'pib'
    if (f,b)==(2,486):return 'hard'
    if (f,b)==(32,8):return 'pll_slot'
    if (f,b)==(2,162):return 'io_side'
    if (f,b)==(4,54):return 'io_end'
    if f==0:return 'overlay'
    return 'device'
def windows(tiles,mat):
    """Agrupa janelas (N, F×B), F mais lento."""
    nf,nb=tiles[0]['nf'],tiles[0]['nb']
    f=np.array([r['frame'] for r in tiles])[:,None,None]+np.arange(nf)[None,:,None]
    b=np.array([r['bit'] for r in tiles])[:,None,None]+np.arange(nb)[None,None,:]
    return mat[f,b].reshape(len(tiles),nf*nb)
def tilemap():
    if (ARC/'tiles_numeric.csv').exists():
        ts=[{k:int(v) for k,v in r.items()} for r in csv.DictReader((ARC/'tiles_numeric.csv').open())]
    else:ts=geometry()
    for t in ts:t.update(kind=cls(t),loc=f"x{t['x']}y{t['y']}")
    return ts
def run():
    rawmat=matrix()
    m=rawmat[:,RAWIDX]
    dv=cram(DIFF)
    ref=cram(OUT/'reference/led/cram.bin')
    totals=dict(physical=int(rawmat.size),raw_set=int(rawmat.sum()),geom_bits=int(m.size),set_bits=int(m.sum()),entropy=entropy(float(m.mean())))
    periods=[]
    for axis,idx in [('frame',1),('bit',0)]:
        a=rawmat.sum(idx).astype(float)
        for k in range(1, min(len(a)//2,520)):
            periods.append(dict(axis=axis,lag=k,correlation=round(float(np.corrcoef(a[:-k],a[k:])[0,1]),7)))
        top=sorted([r for r in periods if r['axis']==axis],key=lambda r:-r['correlation'])[:5]
        print(axis,[(r['lag'],r['correlation']) for r in top])
        totals['peak_'+axis]=top
    writecsv(OUT/'periodicity.csv',periods)
    ts=tilemap()
    used=np.zeros_like(m)
    rows=[]
    for t in ts:
        f,b=t['frame'],t['bit'];end=f+t['nf'];right=b+t['nb']
        valid=t['kind'] not in ('overlay','pll_slot','device')
        q=np.s_[f:end,b:right]
        if valid:used[q]+=1
        n=int(m[q].sum()) if valid else None
        rows.append(dict(**t,bits=t['nf']*t['nb'] if valid else None,ones=n,delta06=int(np.count_nonzero(m[q]!=dv[q])) if valid else None,
           delta_led=int(np.count_nonzero(m[q]!=ref[q])) if valid else None,
           entropy=round(entropy(n/m[q].size),6) if valid else None))
    totals.update(covered_once=int((used==1).sum()),overlap=int((used>1).sum()),uncovered=int((used==0).sum()),
     uncovered_ones=int(m[used==0].sum()),gap_ones=int(rawmat[:,np.setdiff1d(np.arange(3904),RAWIDX)].sum()))
    print({k:v for k,v in totals.items() if not k.startswith('peak')})
    writecsv(ARC/'tiles.csv',rows)
    gaps=[]
    for f,line in enumerate(used):
        cut=np.where(np.diff(np.pad((line==0).astype(int),1)))[0]
        for l,r in cut.reshape(-1,2):
            gaps.append(dict(frame=f,first=l,last=r-1,ones=int(m[f,l:r].sum()),delta06=int((dv[f,l:r]!=m[f,l:r]).sum())))
    writecsv(ARC/'uncovered.csv',gaps,['frame','first','last','ones','delta06'])
    for k in sorted(set(r['kind'] for r in rows if r['bits'])):
        vals=[r for r in rows if r['kind']==k]
        totals[k]=dict(n=len(vals),ones=sum(r['ones'] for r in vals),bits=sum(r['bits'] for r in vals),
          repeat_zero=sum(r['ones']==0 for r in vals),same06=sum(r['delta06']==0 for r in vals),
          same_led=sum(r['delta_led']==0 for r in vals),unique=len({v.tobytes() for v in windows(vals,m)}))
        print(k,totals[k])
    save(OUT/'stats.json',totals,True)
    for a in [8,24,32]:
        print('hard',a,[(t['y'],t['ones'],t['delta_led']) for t in rows if t['kind']=='hard' and t['x']==a])
if __name__=='__main__':run()
