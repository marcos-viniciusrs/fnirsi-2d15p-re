#!/usr/bin/env python3
"""Round 11a: Carry-chain & LUT semantics verification (L-slice & M-slice), E-pin GND resolution, and LED cycle-accurate simulation."""
import csv, json, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'reconstruction'

# Verified E-pin GND codes from LED counter + v07/v06 unresolved_E
E_GND_CODES = {'E4': '132', 'E5': '36', 'E6': '36', 'E7': '18'}

def eval_lut4(init_val, a, b, c, d):
    return (init_val >> ((d << 3) | (c << 2) | (b << 1) | a)) & 1

def load_case(case):
    d = OUT / case
    with open(d / 'ffs.csv') as f:
        ffs = {r['q']: r for r in csv.DictReader(f)}
    with open(d / 'les.csv') as f:
        les = list(csv.DictReader(f))
    ue_path = d / 'refined' / 'unresolved_E.csv'
    patched = 0
    unpatched = 0
    if ue_path.exists():
        with open(ue_path) as f:
            ue = {(r['x'], r['y'], r['dst']): r['code'] for r in csv.DictReader(f)}
        for r in les:
            k = (r['x'], r['y'], f"E{r['n']}")
            if r['E'] == '?' and k in ue:
                if E_GND_CODES.get(f"E{r['n']}") == ue[k]:
                    r['E'] = '0'
                    patched += 1
                else:
                    unpatched += 1
    return ffs, les, patched, unpatched

def simulate_led():
    ffs, les, patched, unpatched = load_case('led')
    le_map = {(int(r['x']), int(r['y']), int(r['n'])): r for r in les}
    rip_cols = collections.defaultdict(list)
    for (x, y, n), r in le_map.items():
        if r['cy'] == '1':
            rip_cols[x].append((y, n, r))
    for x in rip_cols:
        rip_cols[x].sort()

    def eval_comb(q_state, rst_n=1):
        vals = dict(q_state)
        vals['0'] = 0; vals['1'] = 1; vals['?'] = 1; vals['x0y11.Q1'] = rst_n
        for x, items in rip_cols.items():
            ci = 0
            for y, n, r in items:
                a = vals[r['A']]; b = vals[r['B']]; c = vals[r['C']]; d = vals[r['D']]
                e = vals[r['E']]; mi = vals.get(r['MI'], 1)
                in3 = mi if r['sel_mi'] == '1' else c
                in4 = e if r['sel_e'] == '1' else d
                initf = int(r['initf'], 16); initg = int(r['initg'], 16)
                prog0 = eval_lut4(initf, a, b, in3, d)
                gen0 = eval_lut4(initf, a, b, 0, 0)
                prog1 = eval_lut4(initg, a, b, c, in4)
                gen1 = eval_lut4(initg, a, b, 0, 0)
                sum0 = prog0 ^ ci
                co0 = ci if prog0 else gen0
                sum1 = prog1 ^ co0
                co1 = co0 if prog1 else gen1
                vals[r['f']] = sum0; vals[r['fx']] = sum1
                ci = co1
        for _ in range(12):
            changed = False
            for (x, y, n), r in le_map.items():
                if r['cy'] == '1' or (r['initf'] == '0000' and r['initg'] == '0000'):
                    continue
                if any(r[p] not in vals for p in ('A', 'B', 'C', 'D', 'E')):
                    continue
                a = vals[r['A']]; b = vals[r['B']]; c = vals[r['C']]; d = vals[r['D']]; e = vals[r['E']]
                mi = vals.get(r['MI'], 1)
                initf = int(r['initf'], 16); initg = int(r['initg'], 16)
                if int(r['s']) >= 2:
                    in3 = mi if r['sel_mi'] == '1' else c
                    in4 = e if r['sel_e'] == '1' else d
                    lf = eval_lut4(initf, a, b, in3, d)
                    lg = eval_lut4(initg, a, b, c, in4)
                    fval = (lg if e else lf) if r['lut5'] == '1' else lf
                else:
                    fval = eval_lut4(initf, a, b, c, d)
                if vals.get(r['f']) != fval:
                    vals[r['f']] = fval
                    changed = True
            if not changed:
                break
        return vals

    def step(q_state, rst_n=1):
        vals = eval_comb(q_state, rst_n)
        nxt = {}
        for q, r in ffs.items():
            sr = vals[r['sr']]
            nxt[q] = int(r['reset']) if (r['sync'] == '1' and sr == 1) else vals[r['d']]
        return nxt, vals

    count_bits = [
        'x20y28.Q4','x20y28.Q5','x20y28.Q0','x19y30.Q6','x21y31.Q4','x18y30.Q0','x19y31.Q2',
        'x20y29.Q2','x21y31.Q2','x21y29.Q0','x20y28.Q3','x21y29.Q1','x20y28.Q1','x21y31.Q3','x20y29.Q3',
        'x18y30.Q1','x21y30.Q0','x21y31.Q5','x19y30.Q7','x20y30.Q3','x21y31.Q1','x21y31.Q0','x20y30.Q2',
        'x20y28.Q2'
    ]
    # Check reset + 5 cycles + rollover across 3 shift states
    st = {q: 0 for q in ffs}
    st, _ = step(st, rst_n=0)
    fsm_qs = ['x19y29.Q4', 'x19y30.Q0', 'x19y30.Q2', 'x19y30.Q4', 'x21y30.Q4']
    reset_fsm = [st[q] for q in fsm_qs]
    counts_seq = []
    for _ in range(5):
        counts_seq.append(sum(st[q] << i for i, q in enumerate(count_bits)))
        st, _ = step(st, rst_n=1)

    rollover_trace = []
    for phase in range(4):
        for i, q in enumerate(count_bits):
            st[q] = (0x6E35FF >> i) & 1
        st, v1 = step(st, rst_n=1) # lands on 0x6E3600
        c1 = sum(st[q] << i for i, q in enumerate(count_bits))
        st, v2 = step(st, rst_n=1) # rolls over to 0 and shifts LED
        c2 = sum(st[q] << i for i, q in enumerate(count_bits))
        rollover_trace.append(dict(phase=phase, hit=hex(c1), sr=v2['x21y30.F1'], after=c2,
                                   shift_cnt=(st['x19y29.Q4'] << 1) | st['x19y30.Q0'],
                                   rgb_led=[st['x21y30.Q4'], st['x19y30.Q2'], st['x19y30.Q4']]))
    return dict(patched_E=patched, unpatched_E=unpatched, reset_fsm=reset_fsm,
                counts_seq=counts_seq, rollover_trace=rollover_trace)

def extract_carry_chains(case='v07'):
    ffs, les, patched, unpatched = load_case(case)
    # Group ripple LEs by (x, half='M' if n<4 else 'L') and contiguous (y, n)
    by_col = collections.defaultdict(list)
    for r in les:
        if r['cy'] == '1':
            half = 'M' if int(r['n']) < 4 else 'L'
            by_col[(int(r['x']), half)].append((int(r['y']), int(r['n']), r))
    chains = []
    for (x, half), items in sorted(by_col.items()):
        items.sort()
        # Split into chains whenever a starter pattern appears or gap in y/n
        cur = []
        base_n = 0 if half == 'M' else 4
        for y, n, r in items:
            slot = y * 4 + (n - base_n)
            is_start = (half == 'L' and r['initf'] in ('000A', '0000', '000F') and r['fp'] == '0')
            if cur:
                prev_slot = cur[-1][0] * 4 + (cur[-1][1] - base_n)
                if slot != prev_slot + 1 or is_start:
                    chains.append((x, half, cur))
                    cur = []
            cur.append((y, n, r))
        if cur:
            chains.append((x, half, cur))

    rows = []
    pattern_counts = collections.Counter()
    for cid, (x, half, items) in enumerate(chains):
        bits = 0
        inits = collections.Counter()
        clks = collections.Counter()
        for y, n, r in items:
            if half == 'L':
                bits += int(r['fp']) + int(r['fxp'])
                inits[f"{r['initf']}/{r['initg']}"] += 1
            else:
                bits += int(r['fp']) + int(r['fxp'])
                inits[r['initf']] += 1
            for p in ('A', 'B'):
                if r[p] in ffs:
                    clks[ffs[r[p]]['clock']] += 1
        top_pat = inits.most_common(1)[0][0]
        pattern_counts[(half, top_pat)] += 1
        rows.append(dict(
            chain_id=f'{half}{cid:03d}', x=x, half=half,
            y_start=items[0][0], n_start=items[0][1],
            y_end=items[-1][0], n_end=items[-1][1],
            les=len(items), active_outputs=bits,
            top_init=top_pat,
            top_clk=clks.most_common(1)[0][0] if clks else ''
        ))
    out_csv = OUT / case / 'carry_chains.csv'
    with open(out_csv, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return dict(case=case, patched_E=patched, unpatched_E=unpatched,
                total_chains=len(rows),
                l_chains=sum(1 for r in rows if r['half']=='L'),
                m_chains=sum(1 for r in rows if r['half']=='M'),
                top_patterns=pattern_counts.most_common(12),
                longest=sorted(rows, key=lambda r: -r['active_outputs'])[:15])

if __name__ == '__main__':
    led_res = simulate_led()
    print('=== LED SIMULATION VERIFICATION ===')
    print(json.dumps(led_res, indent=2))
    v07_res = extract_carry_chains('v07')
    print('\n=== V07 CARRY CHAINS SUMMARY ===')
    print(f"patched_E={v07_res['patched_E']} unpatched_E={v07_res['unpatched_E']} chains={v07_res['total_chains']} (L={v07_res['l_chains']}, M={v07_res['m_chains']})")
    print('top_patterns:', v07_res['top_patterns'])
    print('longest chains:')
    for r in v07_res['longest']:
        print(' ', r)
    v06_res = extract_carry_chains('v06')
    print(f"\nv06: patched_E={v06_res['patched_E']} unpatched_E={v06_res['unpatched_E']} chains={v06_res['total_chains']} (L={v06_res['l_chains']}, M={v06_res['m_chains']})")
