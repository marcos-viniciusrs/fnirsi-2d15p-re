#!/usr/bin/env python3
"""Recupera APENAS números em texto simples nas tabelas geométricas de TD.
Nenhuma transformação de strings do fabricante. Índices do dispositivo cruzados
com publicações do Project Tang e com o tamanho observado dos frames."""
from fpga import *
from collections import Counter,defaultdict
import re
ARC=BASE/'architecture'
AL3=next((BASE/'repositories').glob('Anlogic_AL3*/json_database/al3/al3_10'))
TD=next((BASE/'vendor/TD').glob('*/arch/eagle_s20.db'),None)

def raw(b):return b+6*(b>=974)+6*(b>=2920)
def al(kind):return json.loads((AL3/'bits'/(kind+'.json')).read_text())

def geometry(src=TD):
    lines=src.read_bytes().splitlines()
    head=next(i for i,r in enumerate(lines) if b' 41 72 4 1259 3892 ' in r)
    n=int(lines[head].split()[-2])
    num=re.compile(rb'^\S+ \S+ ((?:-?\d+ ){6}-?\d+) *$')
    tiles=[]
    for i in range(head+1,len(lines)):
        m=num.fullmatch(lines[i])
        if not m:continue
        x,y,nf,nb,f,b,flag=map(int,m[1].split())
        tiles.append(dict(id=len(tiles),x=x,y=y,nf=nf,nb=nb,frame=f,bit=b,flag=flag,line=i+1))
        if len(tiles)==n:break
    assert len(tiles)==n
    return tiles
def numeric_tables(src=TD):
    rows=src.read_bytes().splitlines()
    top=next(i for i,r in enumerate(rows) if b' 41 72 4 1259 3892 ' in r)
    kind=re.compile(rb'^\S+ (\d+) (\d+) (\d+) *$')
    rec=re.compile(rb'^\S+ \S+ ((?:-?\d+ ){7}-?\d+) *$')
    tab={}
    for i in range(top):
        m=kind.fullmatch(rows[i])
        if m and rec.fullmatch(rows[i+1]):
            nf,nb,n=map(int,m.groups())
            if 0<n<5000:
                tab[i+1]=(nf,nb,n,[])
        r=rec.fullmatch(rows[i])
        if r and tab:
            block=tab[next(reversed(tab))]
            if len(block[3])<block[2]:block[3].append(tuple(map(int,r[1].split())))
    return {i:g for i,g in tab.items() if len(g[-1])==g[2]}
def al_key(row):
    return tuple(int(row[k]) for k in ('y','x','xoff','yoff','map_wire_arc','remap','pll_info','cnt'))
if __name__=='__main__':
    ts=geometry(); counts=Counter((t['nf'],t['nb']) for t in ts)
    print(len(ts),counts,'last',ts[-1])
    print('PLB',sorted(Counter(t['x'] for t in ts if t['nf']==31 and t['nb']==54).items()))
    for a,b in sorted(counts):
        r=[(t['x'],t['y'],t['frame'],t['bit']) for t in ts if (t['nf'],t['nb'])==(a,b)]
        print(a,b,len(r),r[:3],r[-1])
    db=numeric_tables()
    print('shapes',Counter(g[:3] for g in db.values() if g[2]>=50))
    for kind in ('plb','pib','emb_slice','pll0','iol_quad_l'):
        ref=list(map(al_key,al(kind)))
        for i,(nf,nb,n,d) in db.items():
            if n==len(ref):
                print(kind,i,n,'same',sum(a==b for a,b in zip(ref,d)),len(set(ref)&set(d)),ref[0],d[0])
    writecsv(ARC/'tiles_numeric.csv',ts)
