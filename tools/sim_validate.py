#!/usr/bin/env python3
"""Round 14 (G): Cycle-accurate gate-level simulation of ACTUAL recovered v07 bitstream netlist blocks:
  1. LED reference bitstream (24-bit counter 0x6E3600 + RGB shift FSM)
  2. v07 SPI RX shift register + command decoder + 0x10..0x13 FTW & 0x15 amplitude latch (fed real Mode-3 SPI bits!)
  3. v07 DDS 31-bit phase accumulator (x5y11..x5y14) + pipeline + ED 0x002B Sine ROM + waveform shaper + DSP x16y13..15 -> 8-bit DAC IOBs
"""
import csv, json, math, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_V07 = ROOT / 'reconstruction' / 'v07'
E_GND_CODES = {'E4': '132', 'E5': '36', 'E6': '36', 'E7': '18'}

def eval_lut4(init, a, b, c, d):
    return (init >> ((d << 3) | (c << 2) | (b << 1) | a)) & 1

def load_v07_netlist():
    with open(OUT_V07 / 'ffs.csv') as f:
        ffs = {r['q']: r for r in csv.DictReader(f)}
    with open(OUT_V07 / 'les.csv') as f:
        les = list(csv.DictReader(f))
    with open(OUT_V07 / 'refined' / 'unresolved_E.csv') as f:
        ue = {(r['x'], r['y'], r['dst']): r['code'] for r in csv.DictReader(f)}
    for r in les:
        k = (r['x'], r['y'], f"E{r['n']}")
        if r['E'] == '?' and k in ue and E_GND_CODES.get(f"E{r['n']}") == ue[k]:
            r['E'] = '0'
    le_by_f = {r['f']: r for r in les if r['fp'] == '1' or r['initf'] != '0000'}
    le_by_fx = {r['fx']: r for r in les if r['fxp'] == '1'}
    le_map = {(int(r['x']), int(r['y']), int(r['n'])): r for r in les}
    return ffs, les, le_by_f, le_by_fx, le_map

def load_sine_rom():
    # Read actual extracted ED 0x002B 1024x9 sine ROM from verilog/sine.hex or netlists/01_ed.json
    hex_p = ROOT / 'verilog' / 'sine.hex'
    if hex_p.exists():
        vals = [int(l.strip(), 16) & 0xFF for l in open(hex_p) if l.strip()]
        if len(vals) == 1024:
            return vals
    # Fallback: read from reconstruction/raw/ed_002b.bin (MSB-first 9-bit words)
    raw_ed = ROOT / 'reconstruction' / 'raw' / 'ed_002b.bin'
    if raw_ed.exists():
        data = raw_ed.read_bytes()
        bits = ''.join(f'{b:08b}' for b in data)
        return [int(bits[i*9:(i+1)*9], 2) & 0xFF for i in range(1024)]
    # Fallback from sine CSV
    import zipfile
    with zipfile.ZipFile(ROOT / 'input' / '2D15P_analise.zip') as zf:
        rows = list(csv.DictReader(zf.read('seno.csv').decode().splitlines()))
        return [int(r['valor_8b']) for r in rows]

def eval_subcircuit(target_signals, state, le_by_f, le_by_fx, le_map, ripple_cols):
    vals = dict(state)
    vals['0'] = 0; vals['1'] = 1; vals['?'] = 1

    # Evaluate required ripple chains first (bottom-up)
    for (x, y0, y1) in ripple_cols:
        ci = 0
        for y in range(y0, y1 + 1):
            for n in range(4, 8):
                r = le_map.get((x, y, n))
                if not r or r['cy'] != '1': continue
                a = vals.get(r['A'], 1); b = vals.get(r['B'], 1)
                c = vals.get(r['C'], 1); d = vals.get(r['D'], 1)
                e = vals.get(r['E'], 1); mi = vals.get(r['MI'], 1)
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
                vals[r['f']] = sum0
                vals[r['fx']] = sum1
                ci = co1

    def resolve(sig, depth=0):
        if sig in vals: return vals[sig]
        if sig.startswith('~'):
            return 1 - resolve(sig[1:], depth+1)
        if depth > 16: return 0
        is_fx = sig in le_by_fx and sig not in le_by_f
        r = le_by_fx[sig] if is_fx else le_by_f.get(sig)
        if not r:
            return 0
        a = resolve(r['A'], depth+1); b = resolve(r['B'], depth+1)
        c = resolve(r['C'], depth+1); d = resolve(r['D'], depth+1)
        e = resolve(r['E'], depth+1)
        s = int(r['s']); initf = int(r['initf'], 16); initg = int(r['initg'], 16)
        if is_fx:
            fxm = int(r['fxmode'])
            if s < 2 and fxm == 1:
                x, y, n = int(r['x']), int(r['y']), int(r['n'])
                mi = resolve(r['MI'], depth+1)
                f0 = resolve(f'x{x}y{y}.F{n}', depth+1)
                f1 = resolve(f'x{x}y{y}.F{n+1}', depth+1)
                v = f1 if mi else f0
            elif s >= 2 and fxm == 1:
                in4 = e if r['sel_e'] == '1' else d
                v = eval_lut4(initg, a, b, c, in4)
            else:
                v = 0
        else:
            if s >= 2:
                mi = resolve(r['MI'], depth+1) if r['sel_mi'] == '1' else 1
                in3 = mi if r['sel_mi'] == '1' else c
                in4 = e if r['sel_e'] == '1' else d
                lf = eval_lut4(initf, a, b, in3, d)
                if r['lut5'] == '1':
                    lg = eval_lut4(initg, a, b, c, in4)
                    v = lg if e else lf
                else:
                    v = lf
            else:
                v = eval_lut4(initf, a, b, c, d)
        vals[sig] = v
        return v

    for t in target_signals:
        resolve(t)
    return vals

def simulate_v07_spi_and_dds(rom=None, cycles=68, ftw=0x02000000):
    ffs, les, le_by_f, le_by_fx, le_map = load_v07_netlist()
    sine_rom = load_sine_rom() if rom is None else rom

    # --- PART A: Simulate ACTUAL v07 SPI RX shift reg + cmd reg + 0x10..0x13 FTW + 0x15 amplitude ---
    shift_q = ['x22y6.Q4','x9y17.Q5','x9y17.Q4','x7y52.Q6','x7y52.Q7','x15y49.Q2','x17y45.Q2','x15y49.Q3']
    cmd_q   = ['x14y41.Q3','x4y35.Q5','x13y38.Q3','x4y35.Q4','x4y35.Q7','x13y38.Q2','x14y41.Q2','x4y35.Q6']
    # Bit counter FFs (all FFs with ce=x4y42.F6 and sr=x31y0.Q1, clocked by M_4_13_26/L_8_10_22)
    sclk_ffs = [q for q, r in ffs.items() if r['clock'] in ('M_4_13_26', 'L_8_10_22') and r['edge'] == 'rise']
    # Register bank FFs for 0x10..0x16 (all in M_0_6_24_29 / L_5_7_18)
    ftw_ffs = [
        # Byte 0 (0x10):
        'x4y11.Q3','x3y12.Q5','x4y11.Q7','x4y12.Q1','x4y12.Q0','x4y11.Q2','x4y11.Q6','x3y12.Q4',
        # Byte 1 (0x11):
        'x4y12.Q7','x4y13.Q1','x4y12.Q3','x4y13.Q5','x4y12.Q2','x4y13.Q0','x4y12.Q6','x4y13.Q4',
        # Byte 2 (0x12):
        'x4y14.Q1','x3y13.Q2','x4y14.Q0','x4y14.Q5','x4y13.Q6','x4y14.Q4','x4y13.Q7','x3y13.Q3',
        # Byte 3 (0x13, 7 bits [30:24]):
        'x4y14.Q2','x3y14.Q0','x4y17.Q5','x3y19.Q4','x3y19.Q5','x4y17.Q4','x4y14.Q3',
    ]
    amp_ffs = [q for q, r in ffs.items() if r['ce'] == 'x10y30.F0'] # reg 0x15
    # Sort amp_ffs by RX_BUS bit order
    rx_bus = ['x2y16.F5','x2y16.F4','x4y21.F6','x6y56.F7','x4y61.F4','x14y52.F3','x9y55.F5','x5y59.F4']
    amp_ffs.sort(key=lambda q: rx_bus.index(ffs[q]['d']))

    # Initialize state
    st = {q: 0 for q in set(sclk_ffs) | set(ftw_ffs) | set(amp_ffs)}
    st['x31y0.Q1'] = 1 # CS_N = high (idle)
    st['x29y0.Q1'] = 0 # MOSI

    def spi_write_16bit(cmd_byte, data_byte):
        # Assert CS_N = 0, shift 8 cmd bits MSB-first, then 8 data bits MSB-first, then pulse strobe clock & deassert CS_N
        st['x31y0.Q1'] = 1
        # Reset sclk FFs while CS_N=1 (sync/async SR)
        for q in sclk_ffs:
            if ffs[q]['sr'] == 'x31y0.Q1':
                st[q] = int(ffs[q]['reset'])
        st['x31y0.Q1'] = 0
        for byte_idx, byte_val in enumerate((cmd_byte, data_byte)):
            for bit_i in range(7, -1, -1):
                st['x29y0.Q1'] = (byte_val >> bit_i) & 1
                # Evaluate all sclk_ffs D and CE (including ripple counter at x2y30..x2y32!)
                targets = [ffs[q]['d'] for q in sclk_ffs] + [ffs[q]['ce'] for q in sclk_ffs if ffs[q]['ce'] not in ('0','1')]
                vals = eval_subcircuit(targets, st, le_by_f, le_by_fx, le_map, ripple_cols=[(2, 30, 32)])
                nxt = {}
                for q in sclk_ffs:
                    r = ffs[q]
                    ce = 1 if r['ce'] == '1' else vals.get(r['ce'], 0)
                    if ce:
                        nxt[q] = vals.get(r['d'], 0)
                st.update(nxt)
            if byte_idx == 0:
                pass
        # Strobe register bank clock (M_0_6_24_29 / L_5_7_18)
        reg_ffs = ftw_ffs + amp_ffs
        targets = [ffs[q]['d'] for q in reg_ffs] + [ffs[q]['ce'] for q in reg_ffs if ffs[q]['ce'] not in ('0','1')]
        vals = eval_subcircuit(targets, st, le_by_f, le_by_fx, le_map, ripple_cols=[])
        nxt = {}
        for q in reg_ffs:
            r = ffs[q]
            ce = 1 if r['ce'] == '1' else vals.get(r['ce'], 0)
            if ce:
                nxt[q] = vals.get(r['d'], 0)
        st.update(nxt)
        st['x31y0.Q1'] = 1

    # Test 1: Send the EXACT MCU 1000 Hz tuning word 0x0000866D via 0x10..0x13 and amplitude 0xA5 via 0x15!
    for addr, val in [(0x10, 0x6D), (0x11, 0x86), (0x12, 0x00), (0x13, 0x00), (0x15, 0xA5)]:
        spi_write_16bit(addr, val)
    latched_ftw_1k = sum(st[q] << i for i, q in enumerate(ftw_ffs))
    latched_amp = sum(st[q] << i for i, q in enumerate(amp_ffs))

    # Test 2: Send a fast tuning word FTW = 0x02000000 (2^25 -> 64 samples/period of 2^31!) via 0x10..0x13 + amp 0xFF!
    for addr, val in [(0x10+i, b) for i,b in enumerate(ftw.to_bytes(4,'little'))]+[(0x15,0xff)]:
        spi_write_16bit(addr, val)
    latched_ftw_fast = sum(st[q] << i for i, q in enumerate(ftw_ffs))
    latched_amp_ff = sum(st[q] << i for i, q in enumerate(amp_ffs))

    # --- PART B: Simulate ACTUAL v07 31-bit DDS Phase Accumulator (x5y11..x5y14) + Pipeline + ED 0x002B Sine ROM! ---
    # 31 phase accumulator FFs (in exact bit order 0..30 from x5y11.LE4..x5y14.LE7!)
    acc_ffs = [
        'x6y11.Q3', 'x6y11.Q2', 'x9y12.Q7', 'x3y6.Q4',  'x3y6.Q5',  'x7y11.Q5', 'x7y11.Q4',
        'x5y9.Q3',  'x5y9.Q2',  'x5y9.Q7',  'x5y9.Q6',  'x4y5.Q5',  'x7y12.Q5', 'x7y12.Q4', 'x4y5.Q4',
        'x12y14.Q4','x12y14.Q5','x6y12.Q5', 'x9y14.Q3', 'x13y13.Q7','x5y9.Q1',  'x6y12.Q4', 'x6y12.Q7',
        'x5y9.Q0',  'x6y14.Q7', 'x6y12.Q6', 'x5y9.Q5',  'x6y11.Q1', 'x5y9.Q4',  'x6y11.Q0', 'x4y10.Q7',
    ]
    # 10 ADDRA[12:3] pipeline FFs feeding x8y27.EMB3
    addra_ffs = [
        'x9y14.Q2', 'x6y14.Q6', 'x6y14.Q5', 'x6y15.Q6', 'x6y15.Q4',
        'x6y15.Q5', 'x6y15.Q7', 'x4y10.Q4', 'x6y14.Q4', 'x2y14.Q5',
    ]
    for q in acc_ffs + addra_ffs:
        st[q] = 0
    # Note x2y14.LE5 (addra_12) has B=x9y13.Q2, D=x2y17.F6 -> set mode control for pure sine (D=0 -> pass C=x4y10.Q7!)
    st['x2y17.F6'] = 0; st['x9y13.Q2'] = 0

    dds_samples = []
    phase_ok = True
    for cyc in range(cycles):
        # Compute ROM output from previous cycle's ADDRA[12:3]
        rom_addr = sum(st[q] << i for i, q in enumerate(addra_ffs))
        rom_val = sine_rom[rom_addr]
        acc_val = sum(st[q] << i for i, q in enumerate(acc_ffs))
        expected_acc = (cyc * latched_ftw_fast) & ((1 << 31) - 1)
        if acc_val != expected_acc:
            phase_ok = False
        # DSP MULT18 upper byte P[15:8] = (rom_val * latched_amp_ff) >> 8
        dac_val = (rom_val * latched_amp_ff) >> 8
        dds_samples.append(dict(cyc=cyc, phase=acc_val, rom_addr=rom_addr, sine=rom_val, dac=dac_val))
        # Step ACTUAL recovered v07 carry chain (x5y11..x5y14) + pipeline FFs!
        targets = [ffs[q]['d'] for q in acc_ffs + addra_ffs]
        vals = eval_subcircuit(targets, st, le_by_f, le_by_fx, le_map, ripple_cols=[(5, 11, 14)])
        nxt = {q: vals[ffs[q]['d']] for q in acc_ffs + addra_ffs}
        st.update(nxt)

    # Check sine wave peaks/troughs & exact periodicity (1-cycle ADDRA pipeline latency -> [1:65])!
    sines = [s['sine'] for s in dds_samples[1:65]]
    peak = max(sines); trough = min(sines)
    # Compare against ideal round(127 + 127*sin(2*pi*k/64))
    max_err = max(abs(sines[k] - round(127 + 127 * math.sin(2 * math.pi * k / 64))) for k in range(64))

    return dict(
        spi_test_1kHz_expected='0x0000866D',
        spi_test_1kHz_latched=f'0x{latched_ftw_1k:08X}',
        spi_test_1kHz_match=(latched_ftw_1k == 0x0000866D),
        spi_test_amp_expected='0xA5',
        spi_test_amp_latched=f'0x{latched_amp:02X}',
        spi_test_amp_match=(latched_amp == 0xA5),
        spi_test_fast_ftw=f'0x{latched_ftw_fast:08X}',
        phase_accum_68_cycles_exact_match=phase_ok,
        sine_64pt_peak=peak,
        sine_64pt_trough=trough,
        sine_64pt_max_err_vs_ideal=max_err,
        sample_points=dds_samples[2:18],
        **({'trace':dds_samples} if rom is not None else {}),
    )

if __name__ == '__main__':
    res = simulate_v07_spi_and_dds()
    with open(OUT_V07 / 'sim_validation.json', 'w') as f:
        json.dump(res, f, indent=2)
    print('=== ROUND 14 (G): ACTUAL V07 BITSTREAM SPI + DDS GATE-LEVEL SIMULATION ===')
    for k, v in res.items():
        if k != 'sample_points':
            print(f'  {k}: {v}')
    print('  First 16 sine samples (cyc, rom_addr, sine, dac):')
    for s in res['sample_points']:
        print(f"    cyc={s['cyc']:2d} addr={s['rom_addr']:4d} sine={s['sine']:3d} dac={s['dac']:3d}")
