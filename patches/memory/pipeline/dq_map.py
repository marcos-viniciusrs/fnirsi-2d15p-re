"""Cruza o índice lógico da aquisição com a numeração DQ dos relatórios TD."""
from pathlib import Path
import csv
from collections import defaultdict

here=Path(__file__).resolve().parent
def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def main():
    obs=rows(here.parents[1]/'sdram/io/reference.csv')
    pads=defaultdict(set)
    refs=defaultdict(set)
    for r in obs:
        assert r['status']=='match',r
        pads[r['candidate']].add(int(r['dq']))
        refs[r['candidate']].add(r['ref'])
    result=[]
    for r in rows(here/'lanes.csv'):
        pad=r['pad_in']
        dq,=pads[pad]
        result.append([int(r['canonical_bit']),dq,r['logical_ch'],r['phase'],r['bit'],pad,r['pad_out'],len(refs[pad])])
    assert len(pads)==32
    for i in (0,1):
        assert sorted(r[i] for r in result)==list(range(32))
    with (here/'dq_map.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('canonical_bit dq_td logical_ch phase bit pad_in pad_out distinct_refs'.split())
        w.writerows(result)
    print(len(obs),'âncoras,',len(pads),'pads. DQ por índice lógico:',[r[1] for r in result])
if __name__=='__main__':main()
