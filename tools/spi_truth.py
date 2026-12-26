"""Ternary bit-parallel check of CLK2 next-state functions at the RX bus boundary."""
from spi_dds import CMD_BITS, SHIFT_Q, OUT
from sim_validate import load_v07_netlist
from collections import defaultdict
import csv

# Index = addr * 512 + data * 2 + current Q. Pair = masks of possible zeros/ones.
FULL = (1<<131072)-1
ZERO, ONE, X = (FULL,0), (0,FULL), (FULL,FULL)
def variable(i):
    n = 1<<i
    v = (FULL//((1<<n)+1))<<n
    return FULL^v,v

def mux(s,a,b):
    return tuple((s[0]&x)|(s[1]&y) for x,y in zip(a,b))

def lut(init,*pins):
    values = [ONE if int(init,16)>>i&1 else ZERO for i in range(16)]
    for p in pins:
        values = [mux(p,a,b) for a,b in zip(values[::2],values[1::2])]
    return values[0]

def decode():
    ffs,les,_,_,_ = load_v07_netlist()
    fs = {r['f']:r for r in les}
    fx = {r['fx']:r for r in les}
    old = variable(0)
    fixed = dict(zip(SHIFT_Q+CMD_BITS,[variable(i) for i in range(1,17)]))
    fixed.update({'0':ZERO,'1':ONE,'?':X})
    patterns = {fixed[s][1]&((1<<512)-1):i for i,s in enumerate(SHIFT_Q)}
    result = defaultdict(list)
    for q,r in ffs.items():
        if r['clock'] not in ('M_0_6_24_29','L_5_7_18') or r['sr']!='0' or r['latch']!='0' or r['shift']!='0': continue
        cache = {**fixed,q:old}
        def ev(s):
            if s in cache: return cache[s]
            if s.startswith('~'): return ev(s[1:])[::-1]
            le = fs.get(s) or fx.get(s)
            if not le or le['cy']=='1' or le['ram']=='1': return X
            cache[s] = X
            a,b,c,d,e,mi = [ev(le[p]) for p in ('A','B','C','D','E','MI')]
            if int(le['s'])<2:
                if s in fs: v = lut(le['initf'],a,b,c,d)
                elif le['fxmode']=='1' and int(le['n'])%2==0:
                    v = mux(mi,ev(le['f']),ev(le['f'][:-1]+str(int(le['n'])+1)))
                else: return X
            else:
                g = lut(le['initg'],a,b,c,e if le['sel_e']=='1' else d)
                if s in fx:
                    if le['fxmode']!='1': return X
                    v = g
                else:
                    v = lut(le['initf'],a,b,mi if le['sel_mi']=='1' else c,d)
                    if le['lut5']=='1': v = mux(e,v,g)
            cache[s] = v
            return v
        z,o = mux(ev(r['ce']),old,ev(r['d']))
        diff = ((o^old[1])|(z^old[0])).to_bytes(16384,'little')
        changed = [i for i in range(256) if any(diff[i*64:i*64+64])]
        if len(changed)!=1 or z&o: continue
        addr, = changed
        bit = patterns.get((o>>(addr*512))&((1<<512)-1))
        if bit is not None: result[addr].append((bit,q,r['ce'],r['d']))
    return result

if __name__=='__main__':
    result = decode()
    with (OUT.parents[1]/'checkpoints/21/reconstruction/v07/spi_write_regs.csv').open() as f:
        prev = {(int(r['addr'],16),int(b),q) for r in csv.DictReader(f) for b,q in zip(r['bits'].split(','),r['ffs'].split())}
    current = {(a,b,q) for a,rows in result.items() for b,q,_,_ in rows}
    print('addresses',len(result),'FFs',len(current),'previous',len(prev),'new',len(current-prev),'only previous',len(prev-current))
    with (OUT/'spi_write_truth.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['addr','bit','q','ce','d','previous'])
        for a in sorted(result):
            for b,q,ce,d in sorted(result[a]):
                w.writerow([f'0x{a:02X}',b,q,ce,d,int((a,b,q) in prev)])
    print('new addresses',sorted({hex(a) for a,b,q in current if a not in {x[0] for x in prev}}))
    assert prev <= current
    assert len(current)==len({(a,b) for a,b,q in current})
    import json
    with (OUT/'refined/nets.json').open() as f:
        nets = {r['source']:r['sinks'] for r in json.load(f)}
    with (OUT.parents[1]/'reports/registradores.csv').open() as f:
        mcu = {int(r['address'],16):r for r in csv.DictReader(f)}
    with (OUT/'spi_write_regs.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('addr width bits mode ce_or_sel x_mean y_mean ffs sink_count mcu_dir mcu_meaning'.split())
        for a in sorted(result):
            bits,qs,ces,ds = zip(*sorted(result[a]))
            xs = [int(q[1:].split('y')[0]) for q in qs]
            ys = [int(q.split('y')[1].split('.')[0]) for q in qs]
            sinks = {s.split('.')[0] for q in qs for s in nets.get(q,[])}
            kinds = sorted({'LUT_MUX' if ce=='1' else 'CE' for ce in ces})
            selectors = sorted({d if ce=='1' else ce for ce,d in zip(ces,ds)})
            w.writerow([f'0x{a:02X}',len(bits),','.join(map(str,bits)),'+'.join(kinds),
                        ';'.join(selectors),round(sum(xs)/len(xs),1),round(sum(ys)/len(ys),1),
                        ' '.join(qs),len(sinks),mcu[a]['direction'],mcu[a]['meaning']])
