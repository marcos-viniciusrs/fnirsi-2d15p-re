#!/usr/bin/env python3
"""Round 12: EG4S20BG256 ball-to-tile calibration, v07 IOB & internal SDRAM pin map, 10-domain clock table, and DSP column x=16 inventory."""
import subprocess, re, csv, json, collections, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from fabric import cram

ARC = ROOT / 'architecture'
OUT = ROOT / 'reconstruction' / 'v07'

# Empirical anchor tables calibrated from 9 reference .bit + .adc designs (led, test_lcd, test_camera,
# VGA, NES, tang-vga, m1a_top, t073_master_top, slave_demo_physical) + EG4S20_DataSheet_V1.5 Table 2-2.
# Bank 0 (y=0, IO_BE1..IO_BE26): exact x-coordinate of each differential pair
BANK0_PAIR_TO_X = {
    'IO_BE1': 2,   'IO_BE2': 5,   'IO_BE3': 6,   'IO_BE4': 7,   'IO_BE5': 9,
    'IO_BE6': 9,   'IO_BE7': 10,  'IO_BE8': 12,  'IO_BE9': 14,  'IO_BE10': 15,
    'IO_BE11': 17, 'IO_BE12': 19, 'IO_BE13': 21, 'IO_BE14': 22, 'IO_BE15': 23,
    'IO_BE16': 25, 'IO_BE17': 26, 'IO_BE18': 28, 'IO_BE19': 29, 'IO_BE20': 30,
    'IO_BE21': 31, 'IO_BE22': 33, 'IO_BE23': 33, 'IO_BE24': 34, 'IO_BE25': 36,
    'IO_BE26': 37,
}
# Verified exact anchors from Bank 0 reference designs:
BANK0_VERIFIED_X = {2:'IO_BE1', 10:'IO_BE7', 12:'IO_BE8', 15:'IO_BE10', 17:'IO_BE11',
                    21:'IO_BE13', 22:'IO_BE14', 23:'IO_BE15', 25:'IO_BE16', 26:'IO_BE17',
                    28:'IO_BE18', 29:'IO_BE19', 30:'IO_BE20', 31:'IO_BE21', 34:'IO_BE24', 37:'IO_BE26'}

# Bank 1 (x=0, IO_L1..IO_L18 + K14/J14/H14): verified anchors from led, test_lcd, test_camera, tang-vga, slave_demo
BANK1_VERIFIED_Y = {
    59:'IO_L1', 56:'IO_L2', 53:'IO_L3', 50:'IO_L4', 47:'IO_L5',
    44:'IO_L6', 41:'IO_L7/8', 35:'IO_L_GCLKIOL_4_1(K14)', 32:'IO_L_1(J14/H14)',
    29:'IO_L9', 26:'IO_L10', 23:'IO_L11', 20:'IO_L12', 17:'IO_L13',
    14:'IO_L14', 11:'IO_L15', 8:'IO_L16', 5:'IO_L17/18',
}

# Bank 2 (y=71, IO_TE1..IO_TE19 + R3): verified anchors from led, test_camera, VGA, NES, m1a_top
BANK2_VERIFIED_X = {
    34:'IO_T_2(R3)', 31:'IO_TE3', 26:'IO_TE6', 23:'IO_TE8', 20:'IO_TE11(R7/T7)',
    18:'IO_TE12', 17:'IO_TE13', 14:'IO_TE15', 13:'IO_TE16', 10:'IO_TE17',
    9:'IO_T_2(L10/N11)', 3:'IO_TE18', 2:'IO_TE19',
}

# Bank 3 (x=40, IO_R1..IO_R24): verified anchors from test_lcd, test_camera, m1a_top, slave_demo
BANK3_VERIFIED_Y = {
    2:'IO_R1', 5:'IO_R2', 8:'IO_R3', 11:'IO_R4', 14:'IO_R5',
    17:'IO_R6/7', 20:'IO_R8/9', 23:'IO_R10', 26:'IO_R11', 29:'IO_R12',
    32:'IO_R12/13', 35:'IO_R14/15', 41:'IO_R16', 44:'IO_R17', 47:'IO_R18',
    53:'IO_R19/20', 56:'IO_R21', 59:'IO_R22/L4', 62:'IO_R23', 65:'IO_R24',
}

def parse_datasheet_pins():
    txt = subprocess.check_output(
        ['pdftotext', '-layout', str(ROOT / 'repositories/Anlogic_Doc_English/EG4S20_DataSheet_V1.5_english.pdf'), '-'],
        text=True
    )
    lines = txt.splitlines()
    start = next(i for i, l in enumerate(lines) if 'Table 2-2 EG4S20BG256' in l)
    end = next(i for i, l in enumerate(lines[start+1:], start+1) if 'Table 2-3' in l or '2.3 ' in l)
    pages = '\n'.join(lines[start:end]).split('\x0c')
    pat = re.compile(r'([A-T](?:1[0-6]|[1-9]))\s+(\d+)\s+(IO_[A-Za-z0-9_,]+)')
    rows = []
    pair_balls = collections.defaultdict(dict)
    for pg in pages:
        left, right = [], []
        for l in pg.splitlines():
            ms = list(pat.finditer(l))
            if len(ms) == 2:
                left.append((ms[0].group(1), int(ms[0].group(2)), ms[0].group(3)))
                right.append((ms[1].group(1), int(ms[1].group(2)), ms[1].group(3)))
            elif len(ms) == 1:
                (left if ms[0].start() < 35 else right).append((ms[0].group(1), int(ms[0].group(2)), ms[0].group(3)))
        for b, bk, desc in left + right:
            m = re.match(r'(IO_(?:BE|TE|L|R)\d+)(P|N)', desc)
            pair = m.group(1) if m else desc.split(',')[0]
            pol = m.group(2) if m else ''
            if m:
                pair_balls[pair][pol] = b
            tile_x = tile_y = ''
            conf = 'datasheet_only'
            if bk == 0 and pair in BANK0_PAIR_TO_X:
                tile_x = BANK0_PAIR_TO_X[pair]; tile_y = 0
                conf = 'verified_adc' if tile_x in BANK0_VERIFIED_X and BANK0_VERIFIED_X[tile_x] == pair else 'interpolated'
            elif bk == 1:
                for yy, lbl in BANK1_VERIFIED_Y.items():
                    if pair == lbl or b in lbl:
                        tile_x = 0; tile_y = yy; conf = 'verified_adc'; break
            elif bk == 2:
                for xx, lbl in BANK2_VERIFIED_X.items():
                    if pair == lbl or b in lbl:
                        tile_x = xx; tile_y = 71; conf = 'verified_adc'; break
            elif bk == 3:
                for yy, lbl in BANK3_VERIFIED_Y.items():
                    if pair == lbl or pair in lbl.split('/'):
                        tile_x = 40; tile_y = yy; conf = 'verified_adc'; break
            rows.append(dict(ball=b, bank=bk, pad_name=desc, pair=pair, pol=pol,
                             pad_idx=(0 if pol=='P' else 1 if pol=='N' else ''),
                             tile_x=tile_x, tile_y=tile_y, basis=conf))
    with open(ARC / 'eg4s20bg256_pinmap.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return rows, pair_balls

def lookup_ball(x, y, pin, pair_balls):
    # P -> idx 0 (A0/Q0/F0), N -> idx 1 (A1/Q1/F3)
    idx = 0 if pin in ('A0','Q0','F0','C0') else (1 if pin in ('A1','Q1','F3','C1') else -1)
    pol = 'P' if idx == 0 else ('N' if idx == 1 else '')
    if y == 0:
        pair = BANK0_VERIFIED_X.get(x)
        if not pair:
            for k, vx in BANK0_PAIR_TO_X.items():
                if vx == x: pair = k; break
        if pair and pair in pair_balls:
            return f"Bank0:{pair}{pol}({pair_balls[pair].get(pol,'?')})"
        return f"Bank0:x{x}y0"
    if y == 71:
        lbl = BANK2_VERIFIED_X.get(x, f'x{x}y71')
        pair = lbl.split('(')[0]
        if pair in pair_balls:
            return f"Bank2:{pair}{pol}({pair_balls[pair].get(pol,'?')})"
        return f"Bank2:{lbl}"
    if x == 0:
        # Check nearest io_side y (2,5,8,...)
        yy = y if (y - 2) % 3 == 0 else (y + 1 if (y - 1) % 3 == 0 else y - 1)
        lbl = BANK1_VERIFIED_Y.get(yy, f'y{yy}')
        pair = lbl.split('(')[0]
        if pair in pair_balls:
            return f"Bank1:{pair}{pol}({pair_balls[pair].get(pol,'?')})"
        return f"Bank1:{lbl}"
    if x == 40:
        yy = y if (y - 2) % 3 == 0 else (y + 1 if (y - 1) % 3 == 0 else y - 1)
        lbl = BANK3_VERIFIED_Y.get(yy, f'y{yy}')
        pair = lbl.split('(')[0]
        if pair in pair_balls:
            return f"Bank3:{pair}{pol}({pair_balls[pair].get(pol,'?')})"
        return f"Bank3:{lbl}"
    return ''

def analyze_v07_iobs(pair_balls):
    nets_list = json.load(open(OUT / 'refined' / 'nets.json'))
    nets = {r['source']: r['sinks'] for r in nets_list}
    with open(OUT / 'ffs.csv') as f: ffs = {r['q']: r for r in csv.DictReader(f)}

    sdram_oe_tiles = {d.split('.')[0] for d in nets.get('x23y61.Q6', [])}
    sdram_sr_tiles = {d.split('.')[0] for d in nets.get('x23y62.Q4', [])}
    sdram_ctrl_srcs = {'x20y58.F1','x21y58.F6','x17y61.F6','x17y61.F7','x22y61.F0','x22y61.F1',
                       'x30y58.F6','x35y60.F0','x40y40.CLKL_9_16_27'}

    # Collect per-(tile, sub_idx) inputs, outputs, enables
    edge_in = collections.defaultdict(list)
    edge_out = collections.defaultdict(list)
    for r in nets_list:
        s = r['source']
        if s.startswith('x') and 'y' in s and not s.endswith('.GND'):
            t, p = s.split('.'); x, y = map(int, t[1:].split('y'))
            if (x in (0,40) or y in (0,71)) and x not in (8,16,24,32):
                edge_in[(x,y,p)].extend(r['sinks'])
        for d in r['sinks']:
            if d.startswith('x') and 'y' in d and not s.endswith('.GND'):
                t, p = d.split('.'); x, y = map(int, t[1:].split('y'))
                if (x in (0,40) or y in (0,71)) and x not in (8,16,24,32):
                    edge_out[(x,y,p)].append(s)

    dac_tiles = {'x2y0','x21y0','x22y0','x23y0'}
    adc_fifo_map = {'x18y47':'ADC_CH1A','x17y48':'ADC_CH1A','x29y45':'ADC_CH1B','x30y46':'ADC_CH1B',
                    'x37y53':'ADC_CH2A','x37y54':'ADC_CH2A','x36y58':'ADC_CH2B','x37y59':'ADC_CH2B'}

    iob_rows = []
    # Inputs
    for (x,y,p), dsts in sorted(edge_in.items()):
        t = f'x{x}y{y}'
        if p.startswith('CLK'): continue
        if t in sdram_oe_tiles:
            grp = 'INTERNAL_SDRAM_DQ'
            ball = 'INTERNAL:EG_PHY_SDRAM_2M_32.DQ'
            direction = 'INOUT'
        elif t == 'x29y0' and p == 'Q1':
            grp = 'MCU_SPI_MOSI'; ball = lookup_ball(x,y,p,pair_balls); direction = 'IN'
        elif t == 'x31y0' and p == 'Q1':
            grp = 'MCU_SPI_CS_N'; ball = lookup_ball(x,y,p,pair_balls); direction = 'IN'
        elif len(dsts) == 1 and dsts[0].split('.')[0] in adc_fifo_map:
            grp = adc_fifo_map[dsts[0].split('.')[0]]; ball = lookup_ball(x,y,p,pair_balls); direction = 'IN'
        elif any(d.split('.')[1].startswith('MI') and ffs.get(d.replace('.MI','.Q'),{}).get('clock') in ('M_3_17_21','L_15_16_28') for d in dsts):
            grp = 'DOMAIN_M3_17_21_IN'; ball = lookup_ball(x,y,p,pair_balls); direction = 'IN'
        else:
            grp = 'USER_IN_OTHER'; ball = lookup_ball(x,y,p,pair_balls); direction = 'IN'
        iob_rows.append(dict(tile=t, pin=p, x=x, y=y, direction=direction, group=grp,
                             ball_estimate=ball, signal=f'{t}.{p}', peer=' '.join(dsts[:4])))

    # Outputs (skip C0/C1/SR0/SR1 control pins when already represented by A0/A1)
    for (x,y,p), srcs in sorted(edge_out.items()):
        t = f'x{x}y{y}'; src = srcs[0]
        if p not in ('A0','A1','B4'): continue
        if t in sdram_oe_tiles:
            continue # already captured as INOUT INTERNAL_SDRAM_DQ
        if t in sdram_sr_tiles or src in sdram_ctrl_srcs or (t in ('x0y22','x0y34','x0y40','x0y46','x40y40') and x in (0,40)):
            grp = 'INTERNAL_SDRAM_CLK' if 'CLK' in src else 'INTERNAL_SDRAM_ADDR_CTRL'
            ball = 'INTERNAL:EG_PHY_SDRAM_2M_32'
        elif t in dac_tiles:
            grp = 'DDS_DAC_OUT'; ball = lookup_ball(x,y,p,pair_balls)
        elif t == 'x36y0' and p == 'A0':
            grp = 'MCU_SPI_MISO'; ball = lookup_ball(x,y,p,pair_balls)
        elif src in ffs and ffs[src]['clock'] in ('M_3_17_21','L_15_16_28'):
            grp = 'DOMAIN_M3_17_21_OUT'; ball = lookup_ball(x,y,p,pair_balls)
        else:
            grp = 'USER_OUT_OTHER'; ball = lookup_ball(x,y,p,pair_balls)
        iob_rows.append(dict(tile=t, pin=p, x=x, y=y, direction='OUT', group=grp,
                             ball_estimate=ball, signal=src, peer=ffs.get(src,{}).get('clock','')))

    with open(OUT / 'iobs.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(iob_rows[0].keys()))
        w.writeheader(); w.writerows(iob_rows)
    return iob_rows

def build_clocks_and_dsps():
    nets_list = json.load(open(OUT / 'refined' / 'nets.json'))
    with open(OUT / 'ffs.csv') as f: ffs = {r['q']: r for r in csv.DictReader(f)}
    with open(OUT / 'carry_chains.csv') as f: chains = list(csv.DictReader(f))
    with open(OUT / 'emb9_ports.csv') as f: e9p = list(csv.DictReader(f))

    # 10 verified (M, L) clock pairs
    pairs = [
        ('CLK0_MAIN_SYS',   'M_13_17_26',  'L_8_16_22',  'PLL ED0103 ch1 (5x = 125 MHz @ 25 MHz ref)', 'Main acquisition, CH1 FIFO, SDRAM controller, trigger, DSP, EMB9K/32K'),
        ('CLK1_DISPLAY_IO', 'M_3_17_21',   'L_15_16_28', 'PLL ED0101 ch0/ch1/ch2 or external pixel clk', '17-in / 26-out subsystem (LCD/video overlay or front-end), 6 EMB9K, x16 DSPs'),
        ('CLK2_SPI_STROBE', 'M_0_6_24_29', 'L_5_7_18',   'Internal SPI byte-complete strobe clock',      'All 62 SPI write registers (0x01..0xA3)'),
        ('CLK3_SDRAM_RD',   'M_0_4_24',    'L_7_10_18',  'PLL output (candidate ED0101 ch0 100 MHz)',    '21-bit address counters (2M depth) & 2 EMB9K'),
        ('CLK4_MEAS_CNT',   'M_2_4_25',    'L_1_10_19',  'PLL output (candidate ED0103 ch0 25 MHz or ED0101 ch1)', 'Four 32-bit measurement/frequency counters'),
        ('CLK5_DDS',        'M_0_17_24',   'L_7_16_18',  'PLL ED0101 ch2 (5/2x = 62.5 MHz @ 25 MHz ref)', '31-bit DDS phase accumulator, sine ROM x8y27.EMB3, DSP x16y13..15, 8-bit DAC'),
        ('CLK6_AUX_IO',     'M_3_4_21',    'L_10_15_28', 'External/PLL clk (output on x0y69.B4)',        'Auxiliary timing / trigger / 26-bit counter (x0y68.F0 in)'),
        ('CLK7_SPI_SCLK',   'M_4_13_26',   'L_8_10_22',  'MCU SPI0 SCLK (mode 3, MSB-first)',           'SPI RX shift reg, cmd latch, bit counter, 11 falling-edge TX FFs -> MISO'),
        ('CLK8_SDRAM_CH2',  'M_14_17_20',  'L_9_16_27',  'PLL ED0103 ch2 (5x = 125 MHz phase-shifted)', 'Internal SDRAM CLK (x40y40.CLKL_9_16_27) & CH2 ADC DISRAM FIFO write clock'),
        ('CLK9_SLOW_AUX',   'M_4_14_20',   'L_9_10_27',  'PLL ch3/ch4 (1/5x = 5 MHz)',                  '24-bit slow timer / refresh / auxiliary counter'),
    ]
    clk_ff = collections.Counter(r['clock'] for r in ffs.values())
    clk_fall = collections.Counter(r['clock'] for r in ffs.values() if r['edge'] == 'fall')
    clk_chain = collections.Counter(c['top_clk'] for c in chains)
    clk_e9 = collections.defaultdict(set)
    for r in e9p:
        if r['port'] in ('clka','clkb') and r['net']:
            clk_e9[r['net']].add(r['site'])

    c_rows = []
    for name, mc, lc, src_est, role in pairs:
        c_rows.append(dict(
            domain=name, m_sig=mc, l_sig=lc,
            m_ffs=clk_ff[mc], l_ffs=clk_ff[lc], total_ffs=clk_ff[mc]+clk_ff[lc],
            falling_ffs=clk_fall[mc]+clk_fall[lc],
            carry_chains=clk_chain[mc]+clk_chain[lc],
            emb9_sites=len(clk_e9[mc]|clk_e9[lc]),
            source_hypothesis=src_est, role=role
        ))
    with open(OUT / 'clocks.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(c_rows[0].keys()))
        w.writeheader(); w.writerows(c_rows)

    # DSP column x=16 clustering into contiguous active y-blocks
    dsp_in = collections.defaultdict(list); dsp_out = collections.defaultdict(list)
    for r in nets_list:
        s = r['source']
        if s.startswith('x16y') and not s.endswith('.GND'):
            dsp_out[int(s.split('.')[0].split('y')[1])].append((s, r['sinks']))
        for d in r['sinks']:
            if d.startswith('x16y') and not s.endswith('.GND'):
                dsp_in[int(d.split('.')[0].split('y')[1])].append((d, s))
    # Group x=16 into 3-row DSP18/MULT18 slices (or contiguous active runs)
    ys = sorted(set(dsp_in)|set(dsp_out))
    blocks = []
    for y in ys:
        if blocks and y <= blocks[-1][-1] + 1:
            blocks[-1].append(y)
        else:
            blocks.append([y])
    d_rows = []
    for idx, blk in enumerate(blocks):
        ins = [x for y in blk for x in dsp_in[y]]
        outs = [x for y in blk for x in dsp_out[y]]
        clks = collections.Counter()
        for _, s in ins:
            if s in ffs: clks[ffs[s]['clock']] += 1
        d_rows.append(dict(
            dsp_cluster=f'DSP_C{idx:02d}', y_start=blk[0], y_end=blk[-1], rows=len(blk),
            in_pins=len(ins), out_pins=len(outs),
            dominant_clks=';'.join(f'{k}:{v}' for k,v in clks.most_common(3))
        ))
    with open(OUT / 'dsps.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(d_rows[0].keys()))
        w.writeheader(); w.writerows(d_rows)
    return c_rows, d_rows

if __name__ == '__main__':
    pin_rows, pair_balls = parse_datasheet_pins()
    print(f'Parsed {len(pin_rows)} EG4S20BG256 datasheet pins -> architecture/eg4s20bg256_pinmap.csv')
    iob_rows = analyze_v07_iobs(pair_balls)
    grp_cnt = collections.Counter((r['group'], r['direction']) for r in iob_rows)
    print(f'\n=== V07 IOB GROUPS ({len(iob_rows)} total) ===')
    for (g, d), n in sorted(grp_cnt.items()):
        sample = [f"{r['tile']}.{r['pin']}={r['ball_estimate']}" for r in iob_rows if r['group']==g and r['direction']==d][:4]
        print(f'  {g:26s} {d:5s} n={n:2d}  sample={sample}')
    c_rows, d_rows = build_clocks_and_dsps()
    print(f'\n=== V07 10 CLOCK DOMAINS (total FFs={sum(r["total_ffs"] for r in c_rows)}) ===')
    for r in c_rows:
        print(f"  {r['domain']:16s} {r['m_sig']:12s}+{r['l_sig']:11s} FFs={r['total_ffs']:4d} (fall={r['falling_ffs']:2d}) chains={r['carry_chains']:3d} emb9={r['emb9_sites']:2d}")
    print(f'\n=== V07 DSP COLUMN x=16 CLUSTERS ({len(d_rows)}) ===')
    for r in d_rows:
        print(' ', r)
