#!/usr/bin/env python3
"""Round 11b: Decode FPGA SPI slave (write & read registers by exact hex address) and trace the full DDS->DSP->DAC pipeline."""
import csv, json, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'reconstruction' / 'v07'

E_GND_CODES = {'E4': '132', 'E5': '36', 'E6': '36', 'E7': '18'}

def load_v07():
    with open(OUT / 'ffs.csv') as f:
        ffs = {r['q']: r for r in csv.DictReader(f)}
    with open(OUT / 'les.csv') as f:
        les = list(csv.DictReader(f))
    with open(OUT / 'refined' / 'unresolved_E.csv') as f:
        ue = {(r['x'], r['y'], r['dst']): r['code'] for r in csv.DictReader(f)}
    for r in les:
        k = (r['x'], r['y'], f"E{r['n']}")
        if r['E'] == '?' and k in ue and E_GND_CODES.get(f"E{r['n']}") == ue[k]:
            r['E'] = '0'
    nets = {r['source']: r['sinks'] for r in json.load(open(OUT / 'refined' / 'nets.json'))}
    le_by_f = {r['f']: r for r in les if r['fp'] == '1' or r['initf'] != '0000'}
    le_by_fx = {r['fx']: r for r in les if r['fxp'] == '1'}
    return ffs, les, nets, le_by_f, le_by_fx

CMD_BITS = ['x14y41.Q3','x4y35.Q5','x13y38.Q3','x4y35.Q4','x4y35.Q7','x13y38.Q2','x14y41.Q2','x4y35.Q6']
RX_BUS   = ['x2y16.F5','x2y16.F4','x4y21.F6','x6y56.F7','x4y61.F4','x14y52.F3','x9y55.F5','x5y59.F4']
SHIFT_Q  = ['x22y6.Q4','x9y17.Q5','x9y17.Q4','x7y52.Q6','x7y52.Q7','x15y49.Q2','x17y45.Q2','x15y49.Q3']

def make_cmd_evaluator(le_by_f):
    cache = {}
    def eval_fn(sig, depth=0):
        if sig in cache: return cache[sig]
        if sig == '0': return tuple([0]*256)
        if sig in ('1', '?'): return tuple([1]*256)
        if sig in CMD_BITS:
            b = CMD_BITS.index(sig)
            res = tuple((v >> b) & 1 for v in range(256))
            cache[sig] = res
            return res
        if depth > 6 or sig not in le_by_f:
            cache[sig] = None
            return None
        le = le_by_f[sig]
        if le['cy'] == '1':
            cache[sig] = None
            return None
        ins = {}
        for p in ('A','B','C','D','E'):
            v = le[p]
            if v in ('?','0','1'): ins[p] = tuple([0 if v=='0' else 1]*256)
            else: ins[p] = eval_fn(v, depth+1)
        initf = int(le['initf'], 16); initg = int(le['initg'], 16)
        is_l = int(le['s']) >= 2; lut5 = le['lut5'] == '1'; sel_e = le['sel_e'] == '1'
        unknowns = [p for p in ('A','B','C','D','E') if ins[p] is None]
        if len(unknowns) > 5:
            cache[sig] = None; return None
        out = []
        for idx_v in range(256):
            vals_seen = set()
            for mask in range(1 << len(unknowns)):
                iv = {p: (ins[p][idx_v] if ins[p] is not None else ((mask >> unknowns.index(p)) & 1))
                      for p in ('A','B','C','D','E')}
                lf = (initf >> ((iv['D']<<3)|(iv['C']<<2)|(iv['B']<<1)|iv['A'])) & 1
                if is_l and lut5:
                    i4 = iv['E'] if sel_e else iv['D']
                    lg = (initg >> ((i4<<3)|(iv['C']<<2)|(iv['B']<<1)|iv['A'])) & 1
                    fval = lg if iv['E'] else lf
                else:
                    fval = lf
                vals_seen.add(fval)
                if len(vals_seen) > 1:
                    cache[sig] = None
                    return None
            out.append(next(iter(vals_seen)))
        res = tuple(out)
        cache[sig] = res
        return res
    return eval_fn

def decode_spi_writes(ffs, le_by_f, nets, eval_fn):
    regs = collections.defaultdict(lambda: {'bits': {}, 'ce': set(), 'mode': set(), 'clks': set()})
    # 1. Direct CE-gated FFs
    for q, r in ffs.items():
        if r['d'] in RX_BUS and r['ce'] != '1':
            inv = r['ce'].startswith('~')
            fn = eval_fn(r['ce'].lstrip('~'))
            if fn is not None:
                if inv: fn = tuple(1-x for x in fn)
                addrs = [v for v in range(256) if fn[v]]
                if len(addrs) == 1:
                    addr = addrs[0]
                    bit = RX_BUS.index(r['d'])
                    regs[addr]['bits'][bit] = q
                    regs[addr]['ce'].add(r['ce'])
                    regs[addr]['mode'].add('CE')
                    regs[addr]['clks'].add(r['clock'])
    # 2. LUT-muxed FFs in SPI strobe clock domain
    for q, r in ffs.items():
        if r['clock'] in ('M_0_6_24_29', 'L_5_7_18') and r['d'] not in RX_BUS and r['d'] in le_by_f:
            le = le_by_f[r['d']]
            rx_in = [RX_BUS.index(le[p]) for p in ('A','B','C','D','E') if le[p] in RX_BUS]
            if len(rx_in) == 1:
                bit = rx_in[0]
                for p in ('A','B','C','D','E'):
                    o = le[p]
                    if o in ('?','0','1',q,RX_BUS[bit]): continue
                    fn = eval_fn(o)
                    if fn is not None:
                        ones = [v for v in range(256) if fn[v]]
                        zeros = [v for v in range(256) if not fn[v]]
                        cand = ones if len(ones) <= len(zeros) else zeros
                        if len(cand) == 1:
                            addr = cand[0]
                            regs[addr]['bits'][bit] = q
                            regs[addr]['ce'].add(o)
                            regs[addr]['mode'].add('LUT_MUX')
                            regs[addr]['clks'].add(r['clock'])
                            break
    return regs

def trace_spi_miso_and_reads(ffs, le_by_f, nets, eval_fn):
    # TX mux stage 1: x22y42.F0, x30y32.F5, x34y32.F6, x30y33.F7 -> trace forward to MISO IOB!
    miso_stage1 = ['x22y42.F0', 'x30y32.F5', 'x34y32.F6', 'x30y33.F7']
    miso_path = []
    frontier = list(miso_stage1)
    seen = set(frontier)
    for hop in range(6):
        nxt = []
        for s in frontier:
            sinks = nets.get(s, [])
            miso_path.append((hop, s, sinks))
            for dst in sinks:
                tile, pin = dst.split('.')
                if tile.endswith('y0') or tile.endswith('y71') or tile.startswith('x0y') or tile.startswith('x40y'):
                    continue
                if pin.startswith('MI'):
                    cand = f'{tile}.Q{pin[2:]}'
                elif pin[0] in 'ABCDE':
                    cand = f'{tile}.F{pin[1:]}'
                else:
                    continue
                if cand not in seen:
                    seen.add(cand); nxt.append(cand)
        frontier = nxt

    # Trace spi_tx_byte[7:0] (the 8 FFs feeding the falling-edge TX register) backward!
    tx_stage = ['x20y40.Q6','x22y39.Q2','x22y39.Q0','x20y40.Q5','x20y40.Q4','x13y37.Q6','x13y37.Q4','x20y40.Q7']
    tx_info = []
    # Also find ALL LUTs whose inputs include a cmd_fn (spi_cmd == addr) in the cone of tx_stage!
    read_addrs = collections.defaultdict(set)
    for idx, q in enumerate(tx_stage):
        r = ffs.get(q, {})
        tx_info.append(dict(idx=idx, q=q, clk=r.get('clock'), ce=r.get('ce'), d=r.get('d')))
        # BFS backward up to depth 5 through LUTs (not crossing unrelated FFs)
        queue = [(r.get('d',''), 0)]
        vis = set()
        while queue:
            sig, dp = queue.pop(0)
            if sig in vis or dp > 5: continue
            vis.add(sig)
            fn = eval_fn(sig)
            if fn is not None:
                ones = [v for v in range(256) if fn[v]]
                zeros = [v for v in range(256) if not fn[v]]
                cand = ones if len(ones) <= len(zeros) else zeros
                if 1 <= len(cand) <= 4:
                    for a in cand:
                        read_addrs[a].add((idx, sig))
                continue
            if sig in le_by_f:
                le = le_by_f[sig]
                for p in ('A','B','C','D','E'):
                    if le[p] not in ('?','0','1'):
                        queue.append((le[p], dp+1))
    return miso_path, tx_info, read_addrs

def main():
    ffs, les, nets, le_by_f, le_by_fx = load_v07()
    eval_fn = make_cmd_evaluator(le_by_f)

    # Load MCU register table for cross-reference
    mcu_regs = {}
    with open(ROOT / 'reports' / 'registradores.csv') as f:
        for r in csv.DictReader(f):
            a = int(r['address'], 16)
            mcu_regs[a] = r

    wregs = decode_spi_writes(ffs, le_by_f, nets, eval_fn)
    miso_path, tx_info, raddrs = trace_spi_miso_and_reads(ffs, le_by_f, nets, eval_fn)

    # Write decoded FPGA SPI write registers CSV
    rows = []
    for addr in sorted(wregs):
        info = wregs[addr]
        bits = sorted(info['bits'].keys())
        qs = [info['bits'][b] for b in bits]
        xs = [int(q.split('y')[0][1:]) for q in qs]
        ys = [int(q.split('y')[1].split('.')[0]) for q in qs]
        # Fanout clocks / tiles
        sink_tiles = set()
        for q in qs:
            for s in nets.get(q, []):
                sink_tiles.add(s.split('.')[0])
        mcu = mcu_regs.get(addr, {})
        rows.append(dict(
            addr=f'0x{addr:02X}',
            width=len(bits),
            bits=','.join(map(str, bits)),
            mode='+'.join(sorted(info['mode'])),
            ce_or_sel=';'.join(sorted(info['ce'])),
            x_mean=round(sum(xs)/len(xs), 1),
            y_mean=round(sum(ys)/len(ys), 1),
            ffs=' '.join(qs),
            sink_count=len(sink_tiles),
            mcu_dir=mcu.get('direction',''),
            mcu_meaning=mcu.get('meaning',''),
        ))
    with open(OUT / 'spi_write_legacy.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    print(f'=== FPGA SPI WRITE REGISTERS DECODED: {len(rows)} addresses ({sum(r["width"] for r in rows)} FFs) ===')
    for r in rows:
        print(f"  {r['addr']} [{r['width']}b {r['bits']:15s}] ({r['mode']:7s}) pos=({r['x_mean']:4.1f},{r['y_mean']:4.1f}) sinks={r['sink_count']:3d} mcu={r['mcu_dir']:1s} {r['mcu_meaning'][:55]}")

    print('\n=== SPI MISO OUTPUT PATH ===')
    for hop, s, sinks in miso_path:
        if sinks:
            print(f'  hop {hop}: {s:12s} -> {sinks}')

    print('\n=== SPI TX BYTE STAGE (feeding falling-edge shift/mux) ===')
    for t in tx_info:
        print(' ', t)

    print(f'\n=== SPI READ ADDRESSES IN TX MUX CONE ({len(raddrs)} addresses) ===')
    r_rows = []
    for a in sorted(raddrs):
        bits_hit = sorted(set(i for i,_ in raddrs[a]))
        mcu = mcu_regs.get(a, {})
        r_rows.append(dict(addr=f'0x{a:02X}', tx_bits=','.join(map(str,bits_hit)),
                           selectors=';'.join(sorted(set(s for _,s in raddrs[a]))[:4]),
                           mcu_dir=mcu.get('direction',''), mcu_meaning=mcu.get('meaning','')))
        print(f"  0x{a:02X} tx_bits={bits_hit} mcu={mcu.get('direction',''):1s} {mcu.get('meaning','')[:60]}")
    with open(OUT / 'spi_read_regs.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['addr','tx_bits','selectors','mcu_dir','mcu_meaning'])
        w.writeheader(); w.writerows(r_rows)

    # Export complete DDS pipeline summary JSON
    dds_summary = dict(
        clock_domain='M_0_17_24 / L_7_16_18 (62.5 MHz = 5/2 x 25 MHz from PLL ED0101 ch2)',
        spi_regs={'0x10..0x13': '31-bit phase increment (FTW[30:0])', '0x14': 'duty cycle', '0x15': '8-bit amplitude', '0x16': 'enable + waveform select'},
        phase_accumulator={'tiles': 'x5y11.LE4..x5y14.LE7', 'width_bits': 31, 'rom_addr_slice': 'phase[30:21] -> ADDRA[12:3]'},
        sine_rom={'site': 'x8y27.EMB3', 'ed_id': '0x002B', 'depth': 1024, 'width': '9b (8b useful)', 'clka': 'M_0_17_24'},
        amplitude_dsp={'site': 'x16y13..x16y15 (MULT18)', 'port_a_wave': ['x16y13.D4..D7','x16y14.D0..D3'],
                       'port_b_amp': ['x16y13.B0..B3','x16y14.B4..B7'], 'product_out': ['x16y14.F4..F7','x16y15.F0..F3']},
        dac_output_iobs=[
            {'bit': 0, 'dsp_out': 'x16y14.F4', 'reg': 'x20y5.Q1', 'iob_pin': 'x22y0.A1'},
            {'bit': 1, 'dsp_out': 'x16y14.F5', 'reg': 'x15y6.Q2', 'iob_pin': 'x22y0.A0'},
            {'bit': 2, 'dsp_out': 'x16y14.F6', 'reg': 'x18y3.Q0', 'iob_pin': 'x23y0.A1'},
            {'bit': 3, 'dsp_out': 'x16y14.F7', 'reg': 'x20y5.Q0', 'iob_pin': 'x23y0.A0'},
            {'bit': 4, 'dsp_out': 'x16y15.F0', 'reg': 'x18y3.Q3', 'iob_pin': 'x21y0.A1'},
            {'bit': 5, 'dsp_out': 'x16y15.F1', 'reg': 'x18y3.Q2', 'iob_pin': 'x21y0.A0'},
            {'bit': 6, 'dsp_out': 'x16y15.F2', 'reg': 'x9y5.Q6',  'iob_pin': 'x2y0.A1'},
            {'bit': 7, 'dsp_out': 'x16y15.F3', 'reg': 'x9y5.Q7',  'iob_pin': 'x2y0.A0'},
        ]
    )
    with open(OUT / 'dds_pipeline.json', 'w') as f:
        json.dump(dds_summary, f, indent=2)

if __name__ == '__main__':
    main()
