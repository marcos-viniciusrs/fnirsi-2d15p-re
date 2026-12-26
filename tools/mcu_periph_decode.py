#!/usr/bin/env python3
"""Decode complete SWM341VET6 peripheral & PORT/GPIO initialization from FNIRSI 2D15P firmware.
Emulates Reset_Handler -> __main -> main() in Unicorn with SWM341 Boot ROM stub (0x11000000)
and official Synwit SWM341_Lib headers (vendor/SWM341_Lib/).
"""
import re
import json
import csv
import struct
from pathlib import Path
from collections import defaultdict, Counter

import capstone as cs
from unicorn import (
    Uc, UcError, UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB,
    UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE,
    UC_MEM_WRITE, UC_PROT_ALL
)
from unicorn.arm_const import *

BASE = Path('/home/marcos/Projetos/FNIRSI_2D15P_RE')
SDK = BASE / 'vendor' / 'SWM341_Lib'
OUT = BASE / 'reconstruction' / 'mcu'
LOG = BASE / 'logs' / 'H-mcu_periph_decode.log'


def parse_swm341_h():
    txt = (SDK / 'SWM341.h').read_text(errors='ignore')
    txt_nc = re.sub(r'/\*.*?\*/', '', txt, flags=re.S)
    txt_nc = re.sub(r'//.*', '', txt_nc)

    consts = {}
    for line in txt_nc.splitlines():
        m = re.match(r'^\s*#define\s+(\w+_BASE)\s+(.+)$', line)
        if not m:
            continue
        name, expr = m.group(1), m.group(2).strip()
        expr = re.sub(r'\(\s*uint32_t\s*\)', '', expr)
        try:
            consts[name] = int(eval(expr, {"__builtins__": None}, consts))
        except Exception:
            pass

    periphs = {}
    for m in re.finditer(r'#define\s+(\w+)\s+\(\(\s*(\w+_TypeDef)\s*\*\s*\)\s*(\w+)\s*\)', txt_nc):
        pname, tname, bname = m.groups()
        if bname in consts:
            periphs[pname] = (tname, consts[bname])

    structs = {}
    for m in re.finditer(r'typedef\s+struct\s*\{([^{}]*)\}\s*(\w+_TypeDef)\s*;', txt_nc, flags=re.S):
        body, tname = m.groups()
        off = 0
        fields = {}
        body_clean = '\n'.join(l for l in body.splitlines() if not l.lstrip().startswith('#'))
        for stmt in body_clean.split(';'):
            stmt = stmt.strip()
            if not stmt:
                continue
            fm = re.search(r'(uint32_t|uint16_t|uint8_t)\s+(\w+)(?:\[(\d+)\])?$', stmt)
            if not fm:
                continue
            typ, fname, arr = fm.groups()
            sz = {'uint32_t': 4, 'uint16_t': 2, 'uint8_t': 1}[typ]
            cnt = int(arr) if arr else 1
            if not fname.startswith('RESERVED'):
                if cnt == 1:
                    fields[off] = fname
                else:
                    for i in range(cnt):
                        fields[off + i * sz] = f'{fname}[{i}]'
            off += sz * cnt
        structs[tname] = (off, fields)

    addr_map = {}
    for pname, (tname, base) in sorted(periphs.items(), key=lambda kv: kv[1][1]):
        if tname in structs:
            sz, fields = structs[tname]
            for off, fname in fields.items():
                addr_map[base + off] = f'{pname}.{fname}'

    port_offs = {'A': 0x00, 'B': 0x10, 'C': 0x20, 'D': 0x30, 'E': 0x40, 'M': 0x80, 'N': 0x90}
    for pl, po in port_offs.items():
        addr_map[0x400A0000 + po] = f'PORT{pl}.FUNC0'
        addr_map[0x400A0004 + po] = f'PORT{pl}.FUNC1'
        addr_map[0x400A0100 + po] = f'PORT{pl}.PULLU'
        addr_map[0x400A0200 + po] = f'PORT{pl}.PULLD'
        addr_map[0x400A0300 + po] = f'PORT{pl}.INEN'
        addr_map[0x400A0400 + po] = f'PORT{pl}.OPEND'
        addr_map[0x400A0500 + po] = f'PORT{pl}.WAKE'

    return consts, periphs, structs, addr_map


def parse_port_h():
    txt = (SDK / 'SWM341_port.h').read_text(errors='ignore')
    mux = defaultdict(list)
    for m in re.finditer(r'#define\s+PORT([A-Z])_PIN(\d+)_([A-Z0-9_]+)\s+(\d+)', txt):
        port, pin, fname, val = m.groups()
        mux[(port, int(pin), int(val))].append(fname)
    return mux


def load_firmware():
    import sys
    sys.path.insert(0, str(BASE / 'tools'))
    from versions import descriptors
    full = next((BASE / 'firmware').glob('2D15P*.bin')).read_bytes()
    descs = list(descriptors(full))
    app_info = next(i for i in descs if i[0].startswith('APP'))
    return full, descs, app_info


def decode_lcd(lcd_regs):
    out = {}
    cr = lcd_regs.get('LCD.CR', 0)
    crh = lcd_regs.get('LCD.CRH', 0)
    crv = lcd_regs.get('LCD.CRV', 0)
    if cr or crh or crv:
        out['CR_hex'] = hex(cr)
        out['CRH_hex'] = hex(crh)
        out['CRV_hex'] = hex(crv)
        out['CLKDIV'] = (cr & 0x3F) + 2
        out['CLKINV'] = (cr >> 6) & 1
        out['FORMAT'] = 'RGB888' if ((cr >> 16) & 1) else 'RGB565'
        out['SEREN'] = (cr >> 17) & 1
        out['MPUEN'] = (cr >> 18) & 1
        out['VSYNCINV'] = (cr >> 19) & 1
        out['HSYNCINV'] = (cr >> 20) & 1
        out['HSW'] = (crh & 0xFF) + 1
        out['HBP'] = ((crh >> 8) & 0xFF) + 1
        out['H_PIX'] = ((crh >> 16) & 0x3FF) + 1
        out['HFP'] = ((crh >> 26) & 0x3F) + 1
        out['VSW'] = (crv & 0xFF) + 1
        out['VBP'] = ((crv >> 8) & 0xFF) + 1
        out['V_PIX'] = ((crv >> 16) & 0x3FF) + 1
        out['VFP'] = ((crv >> 26) & 0x3F) + 1
        # Layer 1
        l1_cr = lcd_regs.get('LCD.L1_CR', 0)
        l1_wh = lcd_regs.get('LCD.L1_WH', 0)
        l1_addr = lcd_regs.get('LCD.L1_ADDR', 0)
        if l1_wh or l1_addr:
            out['L1_CR_hex'] = hex(l1_cr)
            out['L1_W'] = (l1_wh & 0x3FF) + 1
            out['L1_H'] = ((l1_wh >> 16) & 0x3FF) + 1
            out['L1_ADDR'] = hex(l1_addr)
    return out


def decode_sdramc(sd_regs):
    out = {}
    cfg = sd_regs.get('SDRAMC.CFG', 0)
    tim = sd_regs.get('SDRAMC.TIM', 0)
    if cfg or tim:
        out['CFG_hex'] = hex(cfg)
        out['TIM_hex'] = hex(tim)
        out['CLKDIV'] = 2 if (cfg & 1) else 1
        out['CAS'] = 3 if ((cfg >> 1) & 1) else 2
        out['HIGHFREQ'] = (cfg >> 2) & 1
        sz_code = (cfg >> 3) & 3
        out['SIZE_MB'] = {0: 8, 1: 16, 2: 32}.get(sz_code, f'code_{sz_code}')
        out['tRCD'] = tim & 3
        out['tRC'] = (tim >> 2) & 0xF
        out['tRP'] = (tim >> 6) & 3
        out['t100US'] = (tim >> 8) & 0x7FFF
    return out


def decode_sys_clk(sys_regs):
    out = {}
    clksel = sys_regs.get('SYS.CLKSEL', 0)
    pllcr = sys_regs.get('SYS.PLLCR', 0)
    plldiv = sys_regs.get('SYS.PLLDIV', 0)
    if clksel or pllcr or plldiv:
        out['CLKSEL_hex'] = hex(clksel)
        out['PLLCR_hex'] = hex(pllcr)
        out['PLLDIV_hex'] = hex(plldiv)
        # PLLDIV: FBDIV[8:0], INDIV[20:16], OUTDIV[25:24] (0=/2, 1=/4, 2=/8)
        fbdiv = plldiv & 0x1FF
        indiv = (plldiv >> 16) & 0x1F
        outdiv_code = (plldiv >> 24) & 3
        outdiv = {0: 2, 1: 4, 2: 8}.get(outdiv_code, 2)
        out['PLL_INDIV'] = indiv
        out['PLL_FBDIV'] = fbdiv
        out['PLL_OUTDIV'] = outdiv
        if indiv:
            # Assuming 12 MHz XTAL (Y2 = 12.000 MHz on PCB!)
            # SWM341 PLL: Fout = (Fref / INDIV) * 4 * FBDIV / OUTDIV (check SWM341_Lib formula)
            out['F_PLL_MHz_if_12MHz_xtal'] = round(12.0 / indiv * 4.0 * fbdiv / outdiv, 3)
    return out


def emulate_boot(app, va, addr_map, periphs, max_steps=1200000):
    sp0, reset_pc = struct.unpack_from('<II', app, 0)
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M33)
    u.mem_map(0x00000000, 0x00100000, UC_PROT_ALL)
    u.mem_write(va, app)
    u.mem_map(0x11000000, 0x00010000, UC_PROT_ALL)  # SWM341 Boot ROM stub
    # Fill Boot ROM with `bx lr` (0x4770) so any ROM call returns cleanly
    u.mem_write(0x11000000, b'\x70\x47' * 0x8000)
    u.mem_map(0x20000000, 0x00080000, UC_PROT_ALL)  # SRAM
    u.mem_map(0x40000000, 0x00100000, UC_PROT_ALL)  # Peripherals
    u.mem_map(0xE0000000, 0x00100000, UC_PROT_ALL)  # SCS/NVIC
    u.mem_map(0x80000000, 0x00800000, UC_PROT_ALL)  # SDRAM 8MB
    u.mem_map(0x88000000, 0x00004000, UC_PROT_ALL)  # SDRAMC regs
    u.mem_map(0x70000000, 0x01000000, UC_PROT_ALL)  # SFC Flash 16MB

    # Seed ready status bits
    u.mem_write(0x40043804, struct.pack('<I', 1))      # UART3 TX ready
    u.mem_write(0x40044008, struct.pack('<I', 0x000E)) # SPI0 STAT
    u.mem_write(0x40044808, struct.pack('<I', 0x000E)) # SPI1 STAT

    u.reg_write(UC_ARM_REG_C1_C0_2, 0xf << 20)
    u.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    u.reg_write(UC_ARM_REG_SP, sp0)
    u.reg_write(UC_ARM_REG_LR, 0xFFFFFFFE)

    md = cs.Cs(cs.CS_ARCH_ARM, cs.CS_MODE_THUMB | cs.CS_MODE_MCLASS)

    writes = []
    reads = Counter()
    pc_hits = Counter()
    rom_calls = []
    skipped_loops = []
    fn_trace = []

    # Track per-function calls inside main
    def on_mem(uc, access, addr, size, value, ud):
        pc = uc.reg_read(UC_ARM_REG_PC)
        name = addr_map.get(addr, f'0x{addr:08x}')
        if access == UC_MEM_WRITE:
            writes.append((pc, addr, name, size, value))
            if name == 'SYS.PLLCR':
                uc.mem_write(addr, struct.pack('<I', value | (1 << 31)))
            elif name == 'SYS.XTALCR':
                uc.mem_write(addr, struct.pack('<I', value | (1 << 31)))
            elif name == 'SDRAMC.CR' and (value & 2):
                uc.mem_write(addr, struct.pack('<I', value & ~2))
            elif name == 'LCD.START' and (value & 2):
                uc.mem_write(addr, struct.pack('<I', value & ~2))
            elif name == 'SFC.GO':
                uc.mem_write(addr, struct.pack('<I', 0))
            elif name == 'SFC.CFG':
                pass
            elif 'DMA2D.CR' in name:
                uc.mem_write(addr, struct.pack('<I', value & ~1))
        else:
            reads[(pc, addr, name)] += 1
            cnt = reads[(pc, addr, name)]
            if cnt in (6, 12, 18):
                cur = struct.unpack('<I', uc.mem_read(addr, 4))[0]
                if 'SYS.PLLCR' in name:
                    uc.mem_write(addr, struct.pack('<I', cur | (1 << 31)))
                elif 'SPI' in name and 'STAT' in name:
                    uc.mem_write(addr, struct.pack('<I', 0x0000000E))
                elif 'UART' in name and 'FIFO' in name:
                    uc.mem_write(addr, struct.pack('<I', 0x00000000))
                elif 'SDRAMC' in name:
                    uc.mem_write(addr, struct.pack('<I', 0))
                elif 'SFC.SR' in name:
                    uc.mem_write(addr, struct.pack('<I', 0))
                elif 'I2C' in name and 'SR' in name:
                    # I2C ready / TIP=0, RXACK=0, IF=1
                    uc.mem_write(addr, struct.pack('<I', 0x00000001))
                elif 'I2C' in name and 'CR' in name:
                    uc.mem_write(addr, struct.pack('<I', 0))
                elif 'ADC' in name:
                    uc.mem_write(addr, struct.pack('<I', 0xFFFFFFFF))
                elif 'LCD.START' in name:
                    uc.mem_write(addr, struct.pack('<I', 0))
                else:
                    uc.mem_write(addr, struct.pack('<I', cur ^ 0xFFFFFFFF))

    steps = [0]
    last_pcs = []
    # Track recent writes count to detect pure delay loops
    last_write_step = [0]
    in_main = [False]

    def on_code(uc, addr, size, ud):
        steps[0] += 1
        if addr == 0x3fd24:
            in_main[0] = True
        if 0x11000000 <= addr < 0x11010000:
            rom_calls.append((hex(addr), hex(uc.reg_read(UC_ARM_REG_R0)), hex(uc.reg_read(UC_ARM_REG_R1)), hex(uc.reg_read(UC_ARM_REG_R2)), hex(uc.reg_read(UC_ARM_REG_LR))))
            uc.reg_write(UC_ARM_REG_R0, 0)
            return
        if steps[0] > max_steps:
            uc.emu_stop()
            return
        pc_hits[addr] += 1
        # Fast-forward pure delay loops when in main()
        if in_main[0] and pc_hits[addr] in (400, 800, 1200):
            # Check if this instruction is a backward conditional branch
            raw = bytes(uc.mem_read(addr, size))
            ins_list = list(md.disasm(raw, addr))
            if ins_list:
                ins = ins_list[0]
                if ins.mnemonic.startswith('b') and ins.mnemonic != 'bl' and ins.mnemonic != 'blx' and ins.mnemonic != 'bx':
                    m = re.search(r'#0x([0-9a-f]+)', ins.op_str)
                    if m and int(m.group(1), 16) < addr:
                        # Skip past this backward branch!
                        skipped_loops.append((hex(addr), f'{ins.mnemonic} {ins.op_str}', pc_hits[addr]))
                        uc.reg_write(UC_ARM_REG_PC, (addr + size) | 1)
                        return
        if len(last_pcs) > 30:
            last_pcs.pop(0)
        last_pcs.append(addr)

    u.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem, begin=0x40000000, end=0x400fffff)
    u.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem, begin=0x88000000, end=0x88003fff)
    u.hook_add(UC_HOOK_CODE, on_code)

    err = None
    try:
        u.emu_start(reset_pc | 1, 0xFFFFFFFE)
    except UcError as e:
        err = f'{e} @ PC=0x{u.reg_read(UC_ARM_REG_PC):08x}'

    # Snapshot all non-zero peripheral regs
    final_regs = {}
    for pname, (_, base) in periphs.items():
        if not ((0x40000000 <= base < 0x400ff000) or (0x88000000 <= base < 0x88003000)):
            continue
        span = 0x10 if pname.startswith('PORT') else 0x100
        nz = {}
        for off in range(0, span, 4):
            v = struct.unpack('<I', u.mem_read(base + off, 4))[0]
            if v != 0:
                rname = addr_map.get(base + off, f'{pname}+0x{off:x}')
                nz[rname] = v
        if nz:
            final_regs[pname] = nz

    port_offs = {'A': 0x00, 'B': 0x10, 'C': 0x20, 'D': 0x30, 'E': 0x40, 'M': 0x80, 'N': 0x90}
    for pl, po in port_offs.items():
        pname = f'PORT{pl}'
        for rbase, rfield in [(0x400A0100, 'PULLU'), (0x400A0200, 'PULLD'), (0x400A0300, 'INEN'), (0x400A0400, 'OPEND')]:
            v = struct.unpack('<I', u.mem_read(rbase + po, 4))[0]
            if v != 0:
                final_regs.setdefault(pname, {})[f'{pname}.{rfield}'] = v

    return {
        'steps': steps[0],
        'err': err,
        'in_main': in_main[0],
        'rom_calls': rom_calls[:20],
        'skipped_loops': skipped_loops[:40],
        'writes_count': len(writes),
        'writes': writes,
        'final_regs': final_regs,
        'last_pcs': [hex(x) for x in last_pcs[-15:]],
    }


def decode_all_pins(final_regs, port_mux):
    pins = []
    for pl in ['A', 'B', 'C', 'D', 'E', 'M', 'N']:
        pname = f'PORT{pl}'
        gname = f'GPIO{pl}'
        pregs = final_regs.get(pname, {})
        gregs = final_regs.get(gname, {})
        f0 = pregs.get(f'{pname}.FUNC0', 0)
        f1 = pregs.get(f'{pname}.FUNC1', 0)
        inen = pregs.get(f'{pname}.INEN', 0)
        pullu = pregs.get(f'{pname}.PULLU', 0)
        pulld = pregs.get(f'{pname}.PULLD', 0)
        opend = pregs.get(f'{pname}.OPEND', 0)
        gdir = gregs.get(f'{gname}.DIR', 0)
        godr = gregs.get(f'{gname}.ODR', 0)
        gint = gregs.get(f'{gname}.INTEN', 0)
        for pin in range(16):
            fv = ((f0 >> (pin * 4)) & 0xF) if pin < 8 else ((f1 >> ((pin - 8) * 4)) & 0xF)
            ie = (inen >> pin) & 1
            pu = (pullu >> pin) & 1
            pd = (pulld >> pin) & 1
            od = (opend >> pin) & 1
            dr = (gdir >> pin) & 1
            ov = (godr >> pin) & 1
            it = (gint >> pin) & 1
            if fv or ie or pu or pd or od or dr or ov or it:
                names = port_mux.get((pl, pin, fv), [f'FUNC_{fv}'])
                pins.append({
                    'pin': f'P{pl}{pin}',
                    'port': pname,
                    'bit': pin,
                    'func_val': fv,
                    'func_name': '/'.join(names),
                    'in_en': ie,
                    'pull_up': pu,
                    'pull_dn': pd,
                    'open_drain': od,
                    'gpio_dir': 'OUT' if dr else 'IN',
                    'gpio_odr': ov,
                    'gpio_inten': it,
                })
    return pins


def main():
    consts, periphs, structs, addr_map = parse_swm341_h()
    port_mux = parse_port_h()
    full, descs, (app_name, app_off, app) = load_firmware()
    va = 0x12000

    res = emulate_boot(app, va, addr_map, periphs, max_steps=1500000)
    pins = decode_all_pins(res['final_regs'], port_mux)
    lcd_dec = decode_lcd(res['final_regs'].get('LCD', {}))
    sdram_dec = decode_sdramc(res['final_regs'].get('SDRAMC', {}))
    sys_dec = decode_sys_clk(res['final_regs'].get('SYS', {}))

    # Group unique peripheral writes by (periph_prefix)
    periph_write_counts = Counter()
    periph_first_pc = {}
    for pc, addr, name, sz, val in res['writes']:
        p = name.split('.')[0]
        periph_write_counts[p] += 1
        if p not in periph_first_pc:
            periph_first_pc[p] = hex(pc)

    lines = []
    lines.append(f'=== SWM341 Boot Emulation (Reset -> __main -> main @ 0x3fd24) ===')
    lines.append(f'Steps={res["steps"]}, in_main={res["in_main"]}, MMIO_writes={res["writes_count"]}, err={res["err"]}')
    lines.append(f'ROM calls: {res["rom_calls"]}')
    lines.append(f'Skipped delay loops ({len(res["skipped_loops"])}): {res["skipped_loops"][:20]}')
    lines.append(f'Last PCs: {res["last_pcs"]}')
    lines.append('\n=== MMIO Write Counts by Peripheral ===')
    for p, cnt in periph_write_counts.most_common():
        lines.append(f'  {p:16s}: {cnt:5d} writes  (first @ {periph_first_pc[p]})')

    lines.append('\n=== DECODED SYSTEM CLOCK (SYS) ===')
    lines.append(json.dumps(sys_dec, indent=2))
    lines.append('\n=== DECODED LCD CONTROLLER (LCDC) ===')
    lines.append(json.dumps(lcd_dec, indent=2))
    lines.append('\n=== DECODED SDRAM CONTROLLER (SDRAMC) ===')
    lines.append(json.dumps(sdram_dec, indent=2))

    lines.append(f'\n=== DECODED MCU PINOUT ({len(pins)} CONFIGURED PINS!) ===')
    for p in pins:
        lines.append(
            f"  {p['pin']:5s} | func={p['func_val']:2d} | {p['func_name']:24s} | "
            f"dir={p['gpio_dir']:3s} odr={p['gpio_odr']} in={p['in_en']} pu={p['pull_up']} pd={p['pull_dn']} od={p['open_drain']} irq={p['gpio_inten']}"
        )

    lines.append('\n=== ALL NON-ZERO FINAL PERIPHERAL REGISTERS ===')
    for pname, regs in sorted(res['final_regs'].items()):
        lines.append(f'  [{pname}]')
        for rname, val in sorted(regs.items()):
            lines.append(f'    {rname:24s} = 0x{val:08x}')

    # Also log first 200 distinct (pc, reg) MMIO writes to see exact init sequence!
    lines.append('\n=== INIT SEQUENCE (first 200 unique PC+REG writes) ===')
    seen_pr = set()
    seq_cnt = 0
    for pc, addr, name, sz, val in res['writes']:
        k = (pc, name)
        if k in seen_pr:
            continue
        seen_pr.add(k)
        lines.append(f'  @0x{pc:06x}: {name:24s} = 0x{val:08x}')
        seq_cnt += 1
        if seq_cnt >= 250:
            break

    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text('\n'.join(lines) + '\n')

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'swm341_pinmux.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['pin', 'port', 'bit', 'func_val', 'func_name', 'gpio_dir', 'gpio_odr', 'in_en', 'pull_up', 'pull_dn', 'open_drain', 'gpio_inten'])
        w.writeheader()
        for p in pins:
            w.writerow(p)

    summary = {
        'firmware_app': app_name,
        'steps': res['steps'],
        'mmio_writes': res['writes_count'],
        'err': res['err'],
        'rom_calls': res['rom_calls'],
        'periph_write_counts': dict(periph_write_counts),
        'sys_clk': sys_dec,
        'lcd': lcd_dec,
        'sdramc': sdram_dec,
        'logical_mux_entries': len(pins),
        'final_regs': {k: {rk: hex(rv) for rk, rv in v.items()} for k, v in res['final_regs'].items()},
    }
    (OUT / 'swm341_periph_init.json').write_text(json.dumps(summary, indent=2))

    # Compact console output
    print(f'Steps={res["steps"]}, MMIO_writes={res["writes_count"]}, err={res["err"]}')
    print('Active periphs:', periph_write_counts.most_common(25))
    print('SYS_CLK:', sys_dec)
    print('LCD:', lcd_dec)
    print('SDRAMC:', sdram_dec)
    print(f'\n=== {len(pins)} CONFIGURED MCU PINS ===')
    for p in pins:
        print(f"  {p['pin']:5s} -> {p['func_name']:24s} (f={p['func_val']:2d}, dir={p['gpio_dir']}, odr={p['gpio_odr']}, pu={p['pull_up']}, pd={p['pull_dn']}, od={p['open_drain']}, irq={p['gpio_inten']})")


if __name__ == '__main__':
    main()
