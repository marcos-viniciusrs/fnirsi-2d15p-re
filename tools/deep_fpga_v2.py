#!/usr/bin/env python3
"""Deep FPGA v0.7 analysis:
1. Decode CLK1_DISPLAY_IO (17 inputs + 26 outputs + H/V counters + EMB9K overlay)
2. Decode CLK6_AUX_IO (26-bit counter -> 1 kHz J105 probe comp? + x0y68.F0 + x0y69.B4)
3. Inspect the 9 missing MI FFs and check raw unmatched codes
4. Trace ADC clock outputs & remaining unclassified Bank 0/1/2/3 user IOBs
"""
import csv
import json
from pathlib import Path
from collections import defaultdict, Counter

BASE = Path('/home/marcos/Projetos/FNIRSI_2D15P_RE')
V07 = BASE / 'reconstruction' / 'v07'
LOG = BASE / 'logs' / 'I-deep_fpga_v2.log'


def load_csv(p):
    with open(p, newline='') as f:
        return list(csv.DictReader(f))


def main():
    iobs = load_csv(V07 / 'iobs.csv')
    les = load_csv(V07 / 'les.csv')
    chains = load_csv(V07 / 'carry_chains.csv')
    clocks = load_csv(V07 / 'clocks.csv')
    emb9 = load_csv(V07 / 'emb9_classified.csv')
    buses = load_csv(V07 / 'buses.csv')
    unmatched = load_csv(V07 / 'unmatched.csv')

    # Map clock sig -> domain
    sig2dom = {}
    for c in clocks:
        sig2dom[c['m_sig']] = c['domain']
        sig2dom[c['l_sig']] = c['domain']

    # Build quick netlist graph from les.csv
    # Columns in les.csv? Let's inspect keys
    le_keys = list(les[0].keys()) if les else []
    iob_keys = list(iobs[0].keys()) if iobs else []
    lines = []
    lines.append(f'les.csv cols: {le_keys} ({len(les)} rows)')
    lines.append(f'iobs.csv cols: {iob_keys} ({len(iobs)} rows)')
    lines.append(f'carry_chains.csv cols: {list(chains[0].keys()) if chains else []} ({len(chains)} rows)')

    # Build driver -> consumers and node -> le_row
    le_by_out = {}
    consumers = defaultdict(list)  # net -> list of (dst_node, pin)
    ff_by_q = {}
    for r in les:
        tile = f"x{r['x']}y{r['y']}"
        sl = r.get('slice', '')
        # Check format of les.csv
        q = r.get('q', '') or r.get('q_net', '')
        f_out = r.get('f', '') or r.get('f_net', '')
        if q:
            ff_by_q[q] = r
            le_by_out[q] = r
        if f_out:
            le_by_out[f_out] = r
        for inp_col in ('a', 'b', 'c', 'd', 'mi', 'ce', 'sr', 'e', 'i0', 'i1', 'i2', 'i3'):
            v = r.get(inp_col, '')
            if v and v not in ('0', '1', 'GND', 'VCC', '-', ''):
                consumers[v].append((f_out or q or f'{tile}.{sl}', inp_col, r))

    # 1. Inspect ALL user IOBs (non-SDRAM) grouped by subsystem/domain/bank
    lines.append('\n=== ALL 93 USER IOBs IN v07 ===')
    user_iobs = [r for r in iobs if 'SDRAM' not in r.get('role', '') and 'SDRAM' not in r.get('bus', '') and not r.get('ball', '').startswith('INT')]
    # Actually check how internal SDRAM IOBs are marked in iobs.csv
    sdram_iobs = [r for r in iobs if 'SDRAM' in (r.get('bus', '') + r.get('role', '') + r.get('group', '') + r.get('subsystem', ''))]
    non_sdram = [r for r in iobs if r not in sdram_iobs]
    lines.append(f'Total IOBs: {len(iobs)}, SDRAM-tagged: {len(sdram_iobs)}, Non-SDRAM: {len(non_sdram)}')
    for r in non_sdram:
        lines.append('  ' + ' | '.join(f'{k}={r[k]}' for k in iob_keys if r[k]))

    # 2. Inspect ALL carry chains in CLK1_DISPLAY_IO, CLK6_AUX_IO, CLK9_SLOW_AUX, CLK4_MEAS_CNT
    lines.append('\n=== CARRY CHAINS IN CLK1_DISPLAY_IO / CLK6_AUX_IO / CLK9_SLOW_AUX / CLK4_MEAS_CNT ===')
    for c in chains:
        dom = c.get('domain', '') or sig2dom.get(c.get('clk', ''), c.get('clk', ''))
        if any(k in dom for k in ('CLK1', 'CLK6', 'CLK9', 'CLK4', 'CLK5', 'M_3_17_21', 'L_15_16_28', 'M_3_4_21', 'L_10_15_28', 'M_4_14_20')):
            lines.append('  ' + ' | '.join(f'{k}={c[k]}' for k in c.keys() if c[k]))

    # 3. Inspect CLK1_DISPLAY_IO FFs & LUTs: find comparators / constants feeding carry chains or SR/CE of counters!
    lines.append('\n=== CLK1_DISPLAY_IO DETAILED ANALYSIS ===')
    clk1_sigs = {'M_3_17_21', 'L_15_16_28'}
    clk1_les = [r for r in les if r.get('clk', '') in clk1_sigs]
    lines.append(f'CLK1_DISPLAY_IO LEs: {len(clk1_les)}')
    # Find all SRs and CEs used in CLK1
    sr_cnt = Counter(r.get('sr', '') for r in clk1_les if r.get('sr', ''))
    ce_cnt = Counter(r.get('ce', '') for r in clk1_les if r.get('ce', ''))
    lines.append(f'Top CLK1 SR nets: {sr_cnt.most_common(12)}')
    lines.append(f'Top CLK1 CE nets: {ce_cnt.most_common(12)}')

    # Trace any 9-12 bit counters in CLK1 (same CE or SR, carry chain)
    # Also inspect CLK6_AUX_IO LEs completely (only 93 FFs!)
    lines.append('\n=== CLK6_AUX_IO COMPLETE DUMP (all LEs with clk in CLK6) ===')
    clk6_sigs = {'M_3_4_21', 'L_10_15_28'}
    clk6_les = [r for r in les if r.get('clk', '') in clk6_sigs]
    lines.append(f'CLK6_AUX_IO LEs: {len(clk6_les)}')
    for r in clk6_les:
        lines.append('  ' + ' '.join(f'{k}={r[k]}' for k in le_keys if r[k]))

    # 4. Inspect CLK9_SLOW_AUX completely (only 24 FFs!)
    lines.append('\n=== CLK9_SLOW_AUX COMPLETE DUMP ===')
    clk9_sigs = {'M_4_14_20', 'L_9_10_27'}
    clk9_les = [r for r in les if r.get('clk', '') in clk9_sigs]
    lines.append(f'CLK9_SLOW_AUX LEs: {len(clk9_les)}')
    for r in clk9_les:
        lines.append('  ' + ' '.join(f'{k}={r[k]}' for k in le_keys if r[k]))

    # 5. Inspect unmatched.csv for MI entries!
    lines.append('\n=== UNMATCHED MI ENTRIES IN unmatched.csv ===')
    mi_unm = [r for r in unmatched if 'MI' in r.get('dst', '') or 'M' in r.get('dst', '')]
    lines.append(f'Total unmatched rows: {len(unmatched)}, dst breakdown: {Counter(r["dst"] for r in unmatched).most_common(20)}')
    for r in unmatched:
        if r['dst'].startswith('MI') or r['dst'] in ('M0','M1','M2','M3','M4','M5','M6','M7'):
            lines.append(f'  x={r["x"]} y={r["y"]} dst={r["dst"]} code={r["code"]} reason={r["reason"]}')

    # Check the 9 specific FFs with missing MI from STATE.md
    mi_targets = {
        ('1','13'),('3','14'),('4','54'),('13','15'),('14','7'),
        ('15','13'),('21','21'),('23','20'),('25','21')
    }
    lines.append('\n=== SPECIFIC 9 MISSING MI FF TILES IN les.csv AND unmatched.csv ===')
    for r in les:
        if (r.get('x'), r.get('y')) in mi_targets:
            if not r.get('mi') or 'MI' in str(r.get('d', '')) or r.get('mux_d', '') == 'MI':
                lines.append('  LE: ' + ' '.join(f'{k}={r[k]}' for k in le_keys if r[k]))
    for r in unmatched:
        if (r.get('x'), r.get('y')) in mi_targets:
            lines.append('  UNM: ' + ' '.join(f'{k}={r[k]}' for k in r.keys()))

    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text('\n'.join(lines) + '\n')
    print(f'Wrote {LOG} ({len(lines)} lines)')
    print('iobs cols:', iob_keys)
    print('les cols:', le_keys)
    print('unmatched dst breakdown:', Counter(r['dst'] for r in unmatched).most_common(15))
    print('CLK6_AUX_IO LE count:', len(clk6_les), 'CLK9_SLOW_AUX LE count:', len(clk9_les))


if __name__ == '__main__':
    main()
