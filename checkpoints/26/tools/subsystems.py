#!/usr/bin/env python3
"""Round 13: Partial-evaluation SPI read-mux decoder, EMB9K/EMB32K subsystem classification, and full bus/block reconstruction."""
import csv, json, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'reconstruction' / 'v07'

E_GND_CODES = {'E4': '132', 'E5': '36', 'E6': '36', 'E7': '18'}
CMD_BITS = ['x14y41.Q3','x4y35.Q5','x13y38.Q3','x4y35.Q4','x4y35.Q7','x13y38.Q2','x14y41.Q2','x4y35.Q6']
TX_STAGE = ['x20y40.Q6','x22y39.Q2','x22y39.Q0','x20y40.Q5','x20y40.Q4','x13y37.Q6','x13y37.Q4','x20y40.Q7']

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
    le_by_tile_n = {(int(r['x']), int(r['y']), int(r['n'])): r for r in les}
    return ffs, les, nets, le_by_f, le_by_fx, le_by_tile_n

def eval_lut4_bit(init, a, b, c, d):
    return (init >> ((d << 3) | (c << 2) | (b << 1) | a)) & 1

def partial_eval_lut(le, is_fx, pin_vals, le_by_tile_n):
    """Partially evaluate a LUT (F or FX) given known 0/1 values in pin_vals.
    Returns: 0, 1, ('var', name), ('not', name), or ('expr', active_inputs_tuple)."""
    # Resolve inputs to 0, 1, or symbolic variable name
    s = int(le['s'])
    initf = int(le['initf'], 16); initg = int(le['initg'], 16)
    is_l = s >= 2; lut5 = le['lut5'] == '1'; sel_e = le['sel_e'] == '1'; sel_mi = le['sel_mi'] == '1'
    fxmode = int(le['fxmode'])

    if is_fx:
        # L-slice fxmode: 0->0, 1->LUTG, 2->SUM1, 3->FUNC6/FUNC7
        # M-slice fxmode: 1->MUX(MI, F0, F1) (for even LE n=0,2: MI selects F1 vs F0!)
        if not is_l and fxmode == 1:
            # M-slice F5 mux: fx[0] = MI0 ? F[1] : F[0]
            mi_v = pin_vals['MI']
            f0_v = pin_vals['F0']
            f1_v = pin_vals['F1']
            if mi_v == 0: return f0_v
            if mi_v == 1: return f1_v
            if f0_v == f1_v: return f0_v
            return ('mux', mi_v, f0_v, f1_v)
        elif is_l and fxmode == 1:
            # LUTG directly
            pass
        elif is_l and fxmode == 3:
            # FUNC6: MI0 ? F1 : F0
            mi_v = pin_vals['MI']
            f0_v = pin_vals['F0']; f1_v = pin_vals['F1']
            if mi_v == 0: return f0_v
            if mi_v == 1: return f1_v
            if f0_v == f1_v: return f0_v
            return ('mux', mi_v, f0_v, f1_v)
        else:
            return ('opaque', le['fx'])

    # Evaluate truth table over remaining symbolic pins!
    pins = ['A','B','C','D'] + (['E'] if (is_l and (lut5 or sel_e or is_fx)) else []) + (['MI'] if (is_l and sel_mi) else [])
    sym_pins = []
    fixed = {}
    for p in pins:
        v = pin_vals[p]
        if v in (0, 1):
            fixed[p] = v
        else:
            sym_pins.append((p, v))

    # Build truth table over unique symbolic variables
    uniq_vars = []
    for _, v in sym_pins:
        if v not in uniq_vars:
            uniq_vars.append(v)

    tt = []
    for mask in range(1 << len(uniq_vars)):
        assign = {u: (mask >> i) & 1 for i, u in enumerate(uniq_vars)}
        iv = {}
        for p in ('A','B','C','D','E','MI'):
            if p in fixed: iv[p] = fixed[p]
            elif p in pin_vals and pin_vals[p] in assign: iv[p] = assign[pin_vals[p]]
            elif p in pin_vals and pin_vals[p] in (0, 1): iv[p] = pin_vals[p]
            else: iv[p] = 1
        if is_l:
            in3 = iv['MI'] if sel_mi else iv['C']
            in4 = iv['E'] if sel_e else iv['D']
            if is_fx:
                out = eval_lut4_bit(initg, iv['A'], iv['B'], iv['C'], in4)
            else:
                lf = eval_lut4_bit(initf, iv['A'], iv['B'], in3, iv['D'])
                if lut5:
                    lg = eval_lut4_bit(initg, iv['A'], iv['B'], iv['C'], in4)
                    out = lg if iv['E'] else lf
                else:
                    out = lf
        else:
            out = eval_lut4_bit(initf, iv['A'], iv['B'], iv['C'], iv['D'])
        tt.append(out)

    if all(x == 0 for x in tt): return 0
    if all(x == 1 for x in tt): return 1
    # Check which variables actually matter
    active = []
    for vi, u in enumerate(uniq_vars):
        step = 1 << vi
        depends = any(tt[m] != tt[m | step] for m in range(len(tt)) if not (m & step))
        if depends:
            active.append((vi, u))
    if len(active) == 1:
        vi, u = active[0]
        v0 = tt[0]; v1 = tt[1 << vi]
        if v0 == 0 and v1 == 1: return u
        if v0 == 1 and v1 == 0: return ('not', u)
    # Preserve the reduced truth table. Equal supports can encode distinct functions.
    truth = 0
    for mask in range(1 << len(active)):
        index = sum(((mask >> j) & 1) << vi for j,(vi,_) in enumerate(active))
        truth |= tt[index] << mask
    return ('lut', truth, *(u for _, u in active))

def decode_spi_reads(ffs, le_by_f, le_by_fx, le_by_tile_n):
    # For each addr in 0..255, partially evaluate all 8 TX_STAGE D-inputs!
    # Note: x18y35.Q0 is in the root LUT x20y40.LE6 E-pin (probably byte/read enable!) - let's check both values of x18y35.Q0 or keep it symbolic!
    def peval_for_addr(addr):
        cmd_val = {CMD_BITS[b]: (addr >> b) & 1 for b in range(8)}
        cache = {}
        def eval_sig(sig, depth=0):
            if sig in cache: return cache[sig]
            if sig == '0': return 0
            if sig in ('1', '?'): return 1
            if sig in cmd_val: return cmd_val[sig]
            if depth > 14: return sig
            is_fx = sig in le_by_fx and sig not in le_by_f
            le = le_by_fx[sig] if is_fx else le_by_f.get(sig)
            if not le or le['cy'] == '1':
                cache[sig] = sig
                return sig
            pv = {}
            for p in ('A','B','C','D','E','MI'):
                v = le[p]
                pv[p] = eval_sig(v, depth+1) if v not in ('?','0','1') else (0 if v=='0' else 1)
            if is_fx and ((int(le['s']) < 2 and int(le['fxmode']) == 1) or (int(le['s']) >= 2 and int(le['fxmode']) == 3)):
                x, y, n = int(le['x']), int(le['y']), int(le['n'])
                # pair is (n, n+1) for even n
                le0 = le_by_tile_n.get((x, y, n))
                le1 = le_by_tile_n.get((x, y, n+1))
                pv['F0'] = eval_sig(le0['f'], depth+1) if le0 else 0
                pv['F1'] = eval_sig(le1['f'], depth+1) if le1 else 0
            res = partial_eval_lut(le, is_fx, pv, le_by_tile_n)
            cache[sig] = res
            return res

        # Also evaluate CE x18y40.F2 (check when read is active!)
        res_bits = [eval_sig(ffs[q]['d']) for q in TX_STAGE]
        return res_bits

    def flatten_vars(expr):
        if isinstance(expr, int): return set()
        if isinstance(expr, str): return {expr}
        if isinstance(expr, tuple):
            out = set()
            for x in expr[1:]: out |= flatten_vars(x)
            return out
        return set()

    mcu_regs = {}
    with open(ROOT / 'reports' / 'registradores.csv') as f:
        for r in csv.DictReader(f):
            mcu_regs[int(r['address'], 16)] = r

    # Evaluate all 256 addresses; group distinct read signatures!
    by_sig = collections.defaultdict(list)
    all_rows = []
    for addr in range(256):
        bits = peval_for_addr(addr)
        # Collect non-control source leaves (excluding x18y35.Q0, x3y33.Q4, etc.)
        sig_key = tuple(str(b) for b in bits)
        by_sig[sig_key].append(addr)
        all_rows.append((addr, bits))

    # Identify default/idle signature (the most common one!)
    default_sig = max(by_sig.items(), key=lambda kv: len(kv[1]))[0]
    with (OUT / 'spi_tx_expressions.json').open('w') as f:
        json.dump(dict(stages=TX_STAGE, cmd_lsb_first=CMD_BITS,
                       expressions={f'0x{a:02X}': bits for a,bits in all_rows}), f)
    read_rows = []
    for addr, bits in all_rows:
        sig_key = tuple(str(b) for b in bits)
        mcu = mcu_regs.get(addr, {})
        if sig_key != default_sig or mcu.get('direction') == 'R':
            leaves = sorted(set().union(*(flatten_vars(b) for b in bits)))
            # filter out SPI timing control signals
            ctrl = {'x18y35.Q0','x3y33.Q4','x18y40.Q4'}
            data_leaves = [v for v in leaves if v not in ctrl]
            clks = collections.Counter(ffs[v]['clock'] for v in data_leaves if v in ffs)
            read_rows.append(dict(
                addr=f'0x{addr:02X}',
                is_default=int(sig_key == default_sig),
                data_sources=len(data_leaves),
                source_clks=';'.join(f'{k}:{v}' for k,v in clks.most_common(3)),
                sample_sources=' '.join(data_leaves[:8]),
                all_sources=' '.join(data_leaves),
                mcu_dir=mcu.get('direction',''),
                mcu_meaning=mcu.get('meaning',''),
            ))
    with open(OUT / 'spi_read_regs.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(read_rows[0].keys()))
        w.writeheader(); w.writerows(read_rows)
    return read_rows, len(by_sig)

def analyze_memories(ffs, nets):
    # EMB32K analysis
    with open(OUT / 'emb32.csv') as f: e32 = list(csv.DictReader(f))
    with open(OUT / 'emb32_ports.csv') as f: e32p = list(csv.DictReader(f))
    e32_by_site = collections.defaultdict(lambda: {'in': [], 'out': [], 'clks': collections.Counter()})
    for r in e32p:
        net = r['net']
        if not net or net.endswith('.GND'): continue
        s = r['site']
        if r['dir'] == 'in':
            e32_by_site[s]['in'].append((r['term'], net))
            if net in ffs: e32_by_site[s]['clks'][ffs[net]['clock']] += 1
        else:
            e32_by_site[s]['out'].append((r['term'], net, r['sinks']))
            for sk in r['sinks'].split():
                if '.' not in sk: continue
                dt, dp = sk.split('.')
                if dp.startswith('MI') and f'{dt}.Q{dp[2:]}' in ffs:
                    e32_by_site[s]['clks'][ffs[f'{dt}.Q{dp[2:]}']['clock']] += 1
    e32_summary = []
    for r in e32:
        s = r['site']
        info = e32_by_site[s]
        e32_summary.append(dict(site=s, id=r.get('id',''), ed_start=r.get('ed_start', r.get('eds','')),
                                in_nets=len(info['in']), out_nets=len(info['out']),
                                clks=dict(info['clks'].most_common(3))))

    # EMB9K functional classification
    with open(OUT / 'emb9.csv') as f: e9 = list(csv.DictReader(f))
    with open(OUT / 'emb9_ports.csv') as f: e9p = list(csv.DictReader(f))
    e9_ports = collections.defaultdict(dict)
    for r in e9p:
        if r['net'] and not r['net'].endswith('.GND'):
            e9_ports[r['site']][r['port']] = r['net']
    e9_cls = []
    for r in e9:
        if r['active'] != '1': continue
        s = r['site']; pm = e9_ports[s]
        clka = pm.get('clka',''); clkb = pm.get('clkb','')
        na = sum(1 for k in pm if k.startswith('addra_'))
        ndia = sum(1 for k in pm if k.startswith('dia_'))
        ndoa = sum(1 for k in pm if k.startswith('doa_'))
        ndob = sum(1 for k in pm if k.startswith('dob_'))
        if s == 'x8y27.EMB3':
            role = 'DDS_SINE_ROM_1024x9'
        elif clka == 'M_3_17_21' and clkb == 'M_4_13_26':
            role = 'DISPLAY_TO_SPI_LINE_BUF_512x16'
        elif clka == 'M_13_17_26' and clkb == 'M_3_17_21':
            role = 'SYS_TO_DISPLAY_WAVE_BUF' if na <= 10 else 'SYS_TO_DISPLAY_PERSIST_MAP'
        elif clka == 'M_0_4_24' and clkb == 'M_13_17_26':
            role = 'SDRAM_RD_CDC_BUF_128x18'
        elif r['fifo'] == '1':
            role = 'SYS_HW_FIFO_9K'
        elif na == 13 and ndia == 1:
            role = 'SYS_DEEP_BUF_8Kx1_BANK32'
        elif na == 12 and ndia == 2:
            role = 'SYS_WAVE_BUF_4Kx2_BANK8'
        else:
            role = 'SYS_MISC_9K'
        e9_cls.append(dict(site=s, wid=r['wid'], rid=r['rid'], clka=clka, clkb=clkb,
                           fifo=r['fifo'], addra=na, dia=ndia, doa=ndoa, dob=ndob, role=role))
    with open(OUT / 'emb9_classified.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(e9_cls[0].keys()))
        w.writeheader(); w.writerows(e9_cls)
    return e9_cls, e32_summary

def export_buses():
    # Master verified bus table (green=bitstream, blue=datasheet/MCU, orange=inference)
    buses = [
        dict(bus='MCU_SPI0', width='4 (1+1+1+1)', direction='IN/OUT', src='U3 SWM341 SPI0', dst='U1 Bank0 (C7/B6/D5 + SCLK)',
             clock='CLK7_SPI_SCLK + CLK2_SPI_STROBE', evidence='bitstream+MCU', confidence='alta',
             notes='SPI Mode 3 MSB-first; 68 write regs + decoded read mux; CS_N=x31y0.Q1, MOSI=x29y0.Q1, MISO=x36y0.A0'),
        dict(bus='SPI_RX_BYTE', width='8', direction='INTERNAL', src='SPI RX shift reg (x22y6..x15y49)', dst='68 SPI write register banks (459 FFs)',
             clock='CLK2_SPI_STROBE (M_0_6_24_29/L_5_7_18)', evidence='bitstream', confidence='alta',
             notes='SHIFT_Q direct and buffered paths'),
        dict(bus='DDS_FTW', width='31', direction='INTERNAL', src='SPI regs 0x10..0x13', dst='Phase accum x5y11.LE4..x5y14.LE7',
             clock='CLK5_DDS (62.5 MHz)', evidence='bitstream+MCU', confidence='alta',
             notes='31-bit phase increment; f_out = FTW * 62.5 MHz / 2^31 matches MCU formula to 0.15%'),
        dict(bus='DDS_ROM_ADDR', width='10', direction='INTERNAL', src='Phase accum [30:21] (1-cycle pipe)', dst='x8y27.EMB3 ADDRA[12:3]',
             clock='CLK5_DDS (62.5 MHz)', evidence='bitstream', confidence='alta',
             notes='1024-entry sine ROM ED 0x002B'),
        dict(bus='DDS_ROM_DATA', width='8 (of 9)', direction='INTERNAL', src='x8y27.EMB3 DOA[7:0]', dst='Waveform shaper -> DSP x16y13..14 Port A',
             clock='CLK5_DDS (62.5 MHz)', evidence='bitstream', confidence='alta',
             notes='Multiplied by 8-bit amplitude reg 0x15 in MULT18 DSP'),
        dict(bus='DDS_DAC_OUT', width='8', direction='OUT', src='DSP x16y14..15 P[15:8] -> 8 FFs', dst='U1 Bank0 (A14,B14,B15,B16,C15,C16,E16,F16)',
             clock='CLK5_DDS (62.5 MHz)', evidence='bitstream+datasheet', confidence='alta',
             notes='8-bit parallel DAC output next to SMD resistor matrix Z128..Z159'),
        dict(bus='ADC_CH1A_DATA', width='8', direction='IN', src='U4 Dual-8b ADC Port A (Bank0 y=0)', dst='DISRAM FIFO x18y47 + x17y48 (16x8)',
             clock='CLK0_MAIN_SYS (125 MHz)', evidence='bitstream', confidence='alta',
             notes='8 parallel inputs -> MC1_DISRAM 16x8 FIFO'),
        dict(bus='ADC_CH1B_DATA', width='8', direction='IN', src='U4 Dual-8b ADC Port B (Bank0 y=0)', dst='DISRAM FIFO x29y45 + x30y46 (16x8)',
             clock='CLK0_MAIN_SYS (125 MHz)', evidence='bitstream', confidence='alta',
             notes='8 parallel inputs -> MC1_DISRAM 16x8 FIFO (2x interleaved CH1 = 16b/clk)'),
        dict(bus='ADC_CH2A_DATA', width='8', direction='IN', src='U5 Dual-8b ADC Port A (Bank3 x=40)', dst='DISRAM FIFO x37y53 + x37y54 (16x8)',
             clock='CLK8_SDRAM_CH2 (125 MHz ph) -> CLK0_MAIN_SYS', evidence='bitstream', confidence='alta',
             notes='8 parallel inputs -> MC1_DISRAM 16x8 async CDC FIFO'),
        dict(bus='ADC_CH2B_DATA', width='8', direction='IN', src='U5 Dual-8b ADC Port B (Bank3 x=40)', dst='DISRAM FIFO x36y58 + x37y59 (16x8)',
             clock='CLK8_SDRAM_CH2 (125 MHz ph) -> CLK0_MAIN_SYS', evidence='bitstream', confidence='alta',
             notes='8 parallel inputs -> MC1_DISRAM 16x8 async CDC FIFO (2x interleaved CH2 = 16b/clk)'),
        dict(bus='CAL_DSP_BUS', width='16+16 (multi-ch)', direction='INTERNAL', src='ADC FIFOs + SPI cal regs 0x76..0x85, 0x9C..0xA3', dst='DSP_C03 (x16y40..57 MULT18)',
             clock='CLK0_MAIN_SYS (125 MHz)', evidence='bitstream', confidence='alta',
             notes='Real-time vertical gain/offset calibration multipliers'),
        dict(bus='INT_SDRAM_DQ', width='32', direction='INOUT', src='U1 SDRAM Controller (x=0/x=40 OE=x23y61.Q6)', dst='EG_PHY_SDRAM_2M_32 (stacked die)',
             clock='CLK0_MAIN_SYS / CLK8_SDRAM_CH2 (125 MHz)', evidence='bitstream+datasheet', confidence='alta',
             notes='32-bit internal 64-Mbit (2M x 32) SDRAM data bus'),
        dict(bus='INT_SDRAM_ADDR_CTRL', width='20+1 CLK', direction='OUT', src='U1 SDRAM Controller (SR=x23y62.Q4)', dst='EG_PHY_SDRAM_2M_32 (stacked die)',
             clock='CLK8_SDRAM_CH2 (x40y40.CLKL_9_16_27)', evidence='bitstream+datasheet', confidence='alta',
             notes='ADDR[10:0], BA[1:0], RAS/CAS/WE/CS/CKE/DQM + dedicated phase-shifted CLK'),
        dict(bus='SDRAM_RD_PTRS', width='21 x 2', direction='INTERNAL', src='SPI regs 0x94..0x96 (21b), 0x98..0x9A (21b)', dst='CLK3_SDRAM_RD 21-bit counters (2M depth)',
             clock='CLK3_SDRAM_RD (M_0_4_24/L_7_10_18)', evidence='bitstream+MCU', confidence='alta',
             notes='Modular ring-buffer read pointers matching 2^21 = 2M words of internal SDRAM'),
        dict(bus='DEEP_BRAM_BANK', width='32 (8Kx32) + 16 (4Kx16)', direction='INTERNAL', src='Capture/Decimation/Trigger', dst='32 EMB9K (8Kx1) + 8 EMB9K (4Kx2) + 16 EMB32K',
             clock='CLK0_MAIN_SYS (125 MHz)', evidence='bitstream', confidence='alta',
             notes='On-chip waveform capture, decimation, pre/post trigger, and persistence buffers'),
        dict(bus='DISPLAY_RGB_IN', width='17 (16+1)', direction='IN', src='U3 MCU LCDC (inferred: Bank1 x=0 + Bank0 x5/7/9)', dst='CLK1_DISPLAY_IO 4-stage pipeline + overlay',
             clock='CLK1_DISPLAY_IO (M_3_17_21/L_15_16_28)', evidence='bitstream+inference', confidence='media',
             notes='17 inputs into 4-stage FF delay line + DSP_C00/C01 blending; feeds TFT & SPI 0x5A/5B line buf'),
        dict(bus='DISPLAY_RGB_OUT', width='26', direction='OUT', src='CLK1_DISPLAY_IO (x17..19y2..5 + 6 EMB9K)', dst='U1 Bank3 x=40 + Bank2 y=71 -> TFT LCD',
             clock='CLK1_DISPLAY_IO (M_3_17_21/L_15_16_28)', evidence='bitstream+inference', confidence='media',
             notes='26 registered outputs on Bank3/Bank2; 512x16 EMB9K taps line buffer to SPI M_4_13_26'),
        dict(bus='SPI_LINE_READOUT', width='8 (512x16->1024x8)', direction='INTERNAL', src='1 EMB9K (CLKA=M_3_17_21, CLKB=M_4_13_26)', dst='SPI TX mux (cmd 0x5A/0x5B)',
             clock='CLK1_DISPLAY_IO -> CLK7_SPI_SCLK', evidence='bitstream+MCU', confidence='alta',
             notes='400 words x 16-bit scanline readout observed in MCU emulation'),
        dict(bus='MEAS_COUNTERS', width='32 x 4', direction='INTERNAL', src='Trigger/edge detectors', dst='4 x 32-bit carry chains (L160,L177,L211,L225)',
             clock='CLK4_MEAS_CNT (M_2_4_25/L_1_10_19)', evidence='bitstream', confidence='alta',
             notes='Hardware frequency/period/duty measurement counters feeding SPI read block'),
        dict(bus='EXT_SDRAM_U2_MCU', width='16 DQ + 12 A + 2 BA + ctrl', direction='MCU<->U2', src='U3 SWM341 SDRAMC (606 refs to 0x80xxxxxx)', dst='U2 W9864G6KH-6 (64 Mbit 4Mx16)',
             clock='MCU SDRAM CLK', evidence='MCU+datasheet+negative_bitstream', confidence='alta',
             notes='Not wired to U1 FPGA (U1 uses internal 2Mx32 SDRAM); wired to U3 SWM341 for GUI framebuffer'),
    ]
    with open(OUT / 'buses.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(buses[0].keys()))
        w.writeheader(); w.writerows(buses)
    return buses

def main():
    ffs, les, nets, le_by_f, le_by_fx, le_by_tile_n = load_v07()
    r_rows, n_sigs = decode_spi_reads(ffs, le_by_f, le_by_fx, le_by_tile_n)
    print(f'=== SPI READ MUX PARTIAL EVALUATION: {n_sigs} distinct output signatures ===')
    mcu_reads = [r for r in r_rows if r['mcu_dir'] == 'R']
    print(f'--- MCU READ COMMANDS ({len(mcu_reads)} addrs) ---')
    for r in mcu_reads:
        print(f"  {r['addr']} srcs={r['data_sources']:2d} clks={r['source_clks']:28s} sample={r['sample_sources'][:42]:42s} | {r['mcu_meaning'][:35]}")

    e9_cls, e32_sum = analyze_memories(ffs, nets)
    print('\n=== 54 EMB9K CLASSIFIED BY ROLE ===')
    for role, cnt in collections.Counter(r['role'] for r in e9_cls).most_common():
        print(f'  {role:34s}: {cnt:2d}')
    print('\n=== 16 EMB32K SUMMARY ===')
    for r in e32_sum:
        print(f"  {r['site']:12s} id={r['id']:2s} ed={r['ed_start']:3s} in={r['in_nets']:2d} out={r['out_nets']:2d} clks={r['clks']}")

    buses = export_buses()
    print(f'\nExported {len(buses)} reconstructed buses -> reconstruction/v07/buses.csv')

if __name__ == '__main__':
    main()
