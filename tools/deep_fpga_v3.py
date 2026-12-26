#!/usr/bin/env python3
"""Deep FPGA v0.7 decode using ffs.csv + les.csv + iobs.csv + carry_chains.csv:
1. CLK1_DISPLAY_IO: classify all 17 inputs & 26 outputs, extract counter wrap constants (480? 272? 400?)
2. CLK6_AUX_IO: extract 26-bit counter wrap constant -> verify 1 kHz probe comp J105 on B3 (x40y2.A0)
3. CLK9_SLOW_AUX: extract 24-bit counter role & consumers
4. Resolve/classify the 9 missing-MI FFs and check all remaining USER_IN_OTHER / USER_OUT_OTHER IOBs
"""
import csv
import json
from pathlib import Path
from collections import defaultdict, Counter

BASE = Path('/home/marcos/Projetos/FNIRSI_2D15P_RE')
V07 = BASE / 'reconstruction' / 'v07'
LOG = BASE / 'logs' / 'I-deep_fpga_v3.log'


def load_csv(p):
    with open(p, newline='') as f:
        return list(csv.DictReader(f))


def eval_lut4(init_hex, a, b, c, d):
    v = int(init_hex, 16)
    idx = (a & 1) | ((b & 1) << 1) | ((c & 1) << 2) | ((d & 1) << 3)
    return (v >> idx) & 1


def find_counter_wrap_const(chain_qs, les_by_out, ffs_by_q, consumers):
    """For a binary counter chain Q[0..N-1], find its synchronous clear (SR) or load condition
    and evaluate what counter value triggers SR/CE/comparator!"""
    q_set = set(chain_qs)
    q_idx = {q: i for i, q in enumerate(chain_qs)}
    # Check SR of FFs in this chain
    srs = Counter(ffs_by_q[q]['sr'] for q in chain_qs if q in ffs_by_q)
    ces = Counter(ffs_by_q[q]['ce'] for q in chain_qs if q in ffs_by_q)
    # Find LUTs whose inputs are ONLY from chain_qs or other LUTs derived from chain_qs
    # BFS forward from chain_qs through LUTs up to 3 levels to find equality comparators
    q_derived = {}  # net -> set of bit indices it depends on
    for q in chain_qs:
        q_derived[q] = {q_idx[q]}

    lut_nodes = []
    for _ in range(4):
        changed = False
        for out_net, le in les_by_out.items():
            if not out_net.endswith(('.F0','.F1','.F2','.F3','.F4','.F5','.F6','.F7')):
                continue
            if out_net in q_derived:
                continue
            inps = [le[k] for k in ('A','B','C','D') if le[k] and le[k] != '?']
            if not inps:
                continue
            if all(inp in q_derived for inp in inps):
                deps = set()
                for inp in inps:
                    deps |= q_derived[inp]
                q_derived[out_net] = deps
                lut_nodes.append((out_net, le, deps))
                changed = True
        if not changed:
            break

    # Find the node with largest dependency set (likely full-width comparator!)
    best = sorted(lut_nodes, key=lambda x: -len(x[2]))[:5]
    # Try to find exact matching integer(s) for each comparator node (by backtracking bit assignments!)
    # Better: for each LUT in the cone, check if it's a single-minterm (AND of literals) or single-maxterm (NAND/OR)!
    def minterms(le):
        init = int(le['initf'], 16)
        inps = [le[k] for k in ('A','B','C','D')]
        used = [i for i, x in enumerate(inps) if x and x != '?']
        # Evaluate over 2^len(used) combos (for unused inputs, pull to 1 per tri1!)
        ones = []
        zeros = []
        for mask in range(1 << len(used)):
            bits = [1, 1, 1, 1]
            for j, ui in enumerate(used):
                bits[ui] = (mask >> j) & 1
            val = eval_lut4(le['initf'], *bits)
            asgn = {inps[ui]: bits[ui] for ui in used}
            (ones if val else zeros).append(asgn)
        return ones, zeros

    # Propagate required values backward from a root net = target_val (1 or 0)
    def solve_unique(net, target_val, depth=0):
        if depth > 6:
            return None
        if net in q_idx:
            return {q_idx[net]: target_val}
        le = les_by_out.get(net)
        if not le:
            return None
        ones, zeros = minterms(le)
        cands = ones if target_val == 1 else zeros
        if len(cands) != 1:
            return None
        res = {}
        for inp, req_v in cands[0].items():
            sub = solve_unique(inp, req_v, depth + 1)
            if sub is None:
                return None
            for k, v in sub.items():
                if k in res and res[k] != v:
                    return None
                res[k] = v
        return res

    solved = []
    for net, le, deps in best:
        for tv in (1, 0):
            s = solve_unique(net, tv)
            if s and len(s) >= 6:
                val = sum((v << k) for k, v in s.items())
                solved.append((net, tv, len(s), val, sorted(s.keys())))
    return {
        'srs': srs.most_common(3),
        'ces': ces.most_common(3),
        'top_cones': [(n, len(d)) for n, _, d in best],
        'solved_constants': solved,
    }


def main():
    iobs = load_csv(V07 / 'iobs.csv')
    les = load_csv(V07 / 'les.csv')
    ffs = load_csv(V07 / 'ffs.csv')
    chains = load_csv(V07 / 'carry_chains.csv')
    clocks = load_csv(V07 / 'clocks.csv')
    emb9 = load_csv(V07 / 'emb9_classified.csv')

    sig2dom = {}
    for c in clocks:
        sig2dom[c['m_sig']] = c['domain']
        sig2dom[c['l_sig']] = c['domain']

    ffs_by_q = {r['q']: r for r in ffs}
    les_by_out = {}
    consumers = defaultdict(list)
    for r in les:
        if r['f']:
            les_by_out[r['f']] = r
        if r['q']:
            les_by_out[r['q']] = r
        for col in ('A', 'B', 'C', 'D', 'E', 'MI'):
            v = r[col]
            if v and v != '?':
                consumers[v].append((r['f'], col))
    for r in ffs:
        for col in ('d', 'ce', 'sr'):
            v = r.get(col, '')
            if v and v not in ('', '?', '0', '1', 'GND', 'VCC'):
                consumers[v].append((r['q'], col))

    lines = []
    lines.append(f'ffs.csv cols: {list(ffs[0].keys())} ({len(ffs)} rows)')

    # === 1. ALL NON-SDRAM IOBs (93 user IOBs) WITH FULL DETAIL ===
    lines.append('\n=== ALL 93 USER IOBs GROUPED BY FUNCTION ===')
    by_grp = defaultdict(list)
    for r in iobs:
        if 'SDRAM' in r['group']:
            continue
        by_grp[r['group']].append(r)
    for grp, rows in sorted(by_grp.items()):
        lines.append(f'\n[{grp}] ({len(rows)} IOBs)')
        for r in rows:
            # Also trace peer's clock domain if peer is an FF or LUT
            peer = r['peer']
            extra = ''
            if r['direction'] == 'OUT' and peer in ffs_by_q:
                ff = ffs_by_q[peer]
                dom = sig2dom.get(ff['clk'], ff['clk'])
                extra = f' | drv_clk={dom} d={ff["d"]} ce={ff["ce"]} sr={ff["sr"]}'
            elif r['direction'] == 'OUT' and peer in les_by_out:
                le = les_by_out[peer]
                inps = [le[k] for k in ('A','B','C','D') if le[k] != '?']
                extra = f' | drv_LUT init={le["initf"]} inps={inps}'
            lines.append(f"  {r['tile']:7s}.{r['pin']:3s} {r['direction']:3s} {r['ball_estimate']:24s} peer={peer}{extra}")

    # === 2. DECODE ALL CARRY CHAINS IN CLK1_DISPLAY_IO, CLK6_AUX_IO, CLK9_SLOW_AUX ===
    # Reconstruct ordered Q bits of each carry chain
    les_by_xy_n = {(int(r['x']), int(r['y']), int(r['n'])): r for r in les}
    lines.append('\n=== CARRY CHAIN COUNTER CONSTANTS (CLK1_DISPLAY_IO, CLK6_AUX_IO, CLK9_SLOW_AUX, CLK4_MEAS_CNT) ===')
    for ch in chains:
        dom = sig2dom.get(ch['top_clk'], ch['top_clk'])
        if dom not in ('CLK1_DISPLAY_IO', 'CLK6_AUX_IO', 'CLK9_SLOW_AUX', 'CLK4_MEAS_CNT', 'CLK5_DDS'):
            continue
        x = int(ch['x'])
        ys, ns = int(ch['y_start']), int(ch['n_start'])
        ye, ne = int(ch['y_end']), int(ch['n_end'])
        # Collect LEs along y from ys..ye in the same half (0..3 or 4..7)
        half_ns = (0, 1, 2, 3) if ch['half'] in ('L', '0', 'low') or ns < 4 else (4, 5, 6, 7)
        qs = []
        for y in range(ys, ye + 1):
            for n in half_ns:
                if y == ys and n < ns:
                    continue
                if y == ye and n > ne:
                    continue
                le = les_by_xy_n.get((x, y, n))
                if le and le['q'] in ffs_by_q:
                    qs.append(le['q'])
        info = find_counter_wrap_const(qs, les_by_out, ffs_by_q, consumers)
        lines.append(f"  {ch['chain_id']} [{dom:15s}] x={x} y={ys}..{ye} len={ch['les']} Qs={len(qs)} init={ch['top_init']}")
        lines.append(f"    SR={info['srs']} CE={info['ces']} top_cones={info['top_cones'][:3]}")
        for sc in info['solved_constants']:
            lines.append(f"    >>> COMPARATOR: {sc[0]} == {sc[1]} when {sc[2]}-bit value == {sc[3]} (0x{sc[3]:x}) [bits {sc[4][0]}..{sc[4][-1]}]")

    # === 3. TRACE x40y2.A0 (B3), x0y68.F0, x0y69.B4, x14y71.A1, x40y0.A1 ===
    lines.append('\n=== TRACE AUXILIARY IOBs (B3 / x0y68 / x0y69 / x14y71 / x40y0 / x0y59) ===')
    for target in ['x40y2', 'x0y68', 'x0y69', 'x14y71', 'x40y0', 'x0y59', 'x40y41']:
        for r in iobs:
            if r['tile'] == target:
                lines.append(f"  IOB {r['tile']}.{r['pin']} ({r['direction']}) ball={r['ball_estimate']} peer={r['peer']}")
                # Trace backward 2 hops if OUT, forward 2 hops if IN
                if r['direction'] == 'OUT':
                    cur = r['peer']
                    for hop in range(3):
                        if cur in ffs_by_q:
                            ff = ffs_by_q[cur]
                            lines.append(f"    hop{hop} FF {cur}: clk={sig2dom.get(ff['clk'],ff['clk'])} d={ff['d']} ce={ff['ce']} sr={ff['sr']}")
                            cur = ff['d']
                        elif cur in les_by_out:
                            le = les_by_out[cur]
                            inps = {k: le[k] for k in ('A','B','C','D') if le[k] != '?'}
                            lines.append(f"    hop{hop} LUT {cur}: init={le['initf']} inps={inps}")
                            break
                        else:
                            break
                else:
                    sig = r['signal']
                    lines.append(f"    consumers of {sig}: {consumers.get(sig, [])[:12]}")

    # === 4. INSPECT ALL 9 MISSING-MI FFs IN ffs.csv & THEIR CONSUMERS ===
    lines.append('\n=== THE 9 MISSING-MI FFs ===')
    missing_mi = [r for r in ffs if r['d'] in ('', '?', 'MI', 'MISSING') or 'missing' in str(r).lower() or r['d'].endswith('.MI')]
    # Also check specifically the 9 tiles
    nine = {'x1y13.Q4','x3y14.Q2','x4y54.Q6','x13y15.Q2','x14y7.Q6','x15y13.Q2','x21y21.Q6','x23y20.Q4','x25y21.Q6'}
    for q in sorted(nine):
        ff = ffs_by_q.get(q)
        le = les_by_out.get(q)
        cons = consumers.get(q, [])
        lines.append(f"  {q}: FF={ff}")
        if le:
            lines.append(f"    LE: fp={le['fp']} qp={le['qp']} initf={le['initf']} A={le['A']} B={le['B']} C={le['C']} D={le['D']} MI={le['MI']} sel_mi={le['sel_mi']}")
        lines.append(f"    consumers ({len(cons)}): {cons[:8]}")

    # === 5. CLASSIFY THE 17 INPUTS & 26 OUTPUTS OF CLK1_DISPLAY_IO ===
    lines.append('\n=== CLK1_DISPLAY_IO: 17 INPUTS FANOUT & 26 OUTPUTS FANIN ===')
    disp_ins = [r for r in iobs if r['group'] == 'DOMAIN_M3_17_21_IN']
    disp_outs = [r for r in iobs if r['group'] == 'DOMAIN_M3_17_21_OUT']
    lines.append(f'Display INs: {len(disp_ins)}, Display OUTs: {len(disp_outs)}')
    for r in disp_ins:
        # Follow input -> first FF -> consumers of first FF
        peer = r['peer']  # e.g. x1y3.MI7 -> FF is x1y3.Q7
        ff_q = peer.replace('.MI', '.Q')
        cons1 = consumers.get(ff_q, [])
        # Follow one more FF stage if pipeline reg
        next_info = []
        for dst, pin in cons1[:6]:
            if dst in les_by_out:
                le = les_by_out[dst]
                next_info.append(f"{dst}({pin},init={le['initf']},q={le['q']})")
            else:
                next_info.append(f"{dst}({pin})")
        lines.append(f"  IN  {r['tile']:6s}.{r['pin']} {r['ball_estimate']:22s} -> {ff_q:10s} (fanout={len(cons1):2d}): {', '.join(next_info[:4])}")

    # Check which EMB9K outputs feed which of the 26 display outputs!
    for r in disp_outs:
        drv = r['peer']
        # Trace back 2 hops to see if driven by LUT/MUX/EMB9K or sync counter!
        if drv in ffs_by_q:
            ff = ffs_by_q[drv]
            d_src = ff['d']
            d_desc = d_src
            if d_src in les_by_out:
                le = les_by_out[d_src]
                inps = [le[k] for k in ('A','B','C','D') if le[k] != '?']
                d_desc = f"LUT({le['initf']}, {inps})"
            lines.append(f"  OUT {r['tile']:6s}.{r['pin']} {r['ball_estimate']:22s} <- {drv:10s} (ce={ff['ce']}, sr={ff['sr']}) D={d_desc}")
        else:
            lines.append(f"  OUT {r['tile']:6s}.{r['pin']} {r['ball_estimate']:22s} <- {drv}")

    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text('\n'.join(lines) + '\n')
    print(f'Wrote {LOG} ({len(lines)} lines)')


if __name__ == '__main__':
    main()
