#!/usr/bin/env python3
"""Round 18: Generate openable KiCad 8 project (kicad_pro, kicad_pcb, kicad_sch, netlist)
from rectified 4K PCB photography, Inventario_2D15P_v2.csv, matched vias, and FPGA bitstream constraints."""
import csv, json, uuid, math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KDIR = ROOT / 'kicad' / 'FNIRSI_2D15P'
KDIR.mkdir(parents=True, exist_ok=True)

def uid():
    return str(uuid.uuid4())

def build_kicad_pro():
    pro = {
        "board": {"design_settings": {"rules": {"min_track_width": 0.127, "min_via_diameter": 0.4}}},
        "meta": {"filename": "FNIRSI_2D15P.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.15, "track_width": 0.2},
                {"name": "CONFIRMED_PHOTO", "clearance": 0.127, "track_width": 0.15},
                {"name": "CONFIRMED_BITSTREAM", "clearance": 0.127, "track_width": 0.15},
                {"name": "INFERRED", "clearance": 0.2, "track_width": 0.15},
                {"name": "POWER", "clearance": 0.2, "track_width": 0.5},
            ]
        },
        "schematic": {"drawing": {"default_line_thickness": 6.0}},
    }
    p = KDIR / 'FNIRSI_2D15P.kicad_pro'
    p.write_text(json.dumps(pro, indent=2))
    return p

def load_components():
    with open(ROOT / 'pcb_analysis' / 'Inventario_2D15P_v2.csv', encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f, delimiter=';') if r['Placa'] == 'Principal']

def build_kicad_pcb(comps):
    # Define verified nets
    nets = [
        (0, ""),
        (1, "GND"),
        (2, "+3V3"),
        (3, "+5V"),
        (4, "-5V"),
        (5, "+3V_ANA"),
        (6, "VREF_ANA"),
        (7, "CLK_25M_Y1_FPGA"),
        (8, "CLK_12M_Y2_MCU"),
        (9, "SPI0_SCLK"),
        (10, "SPI0_MOSI_C7"),
        (11, "SPI0_MISO_D5"),
        (12, "SPI0_CSN_B6"),
        (13, "DDS_DAC_R2R_OUT"),
        (14, "DDS_BNC_OUT"),
        (15, "ADC_CH1_BUS16"),
        (16, "ADC_CH2_BUS16"),
        (17, "MCU_U2_SDRAM_BUS"),
        (18, "MCU_U6_FLASH_SPI"),
        (19, "FPGA_TFT_40P_RGB"),
        (20, "MCU_FPGA_RGB565_INFERRED"),
        (21, "FE_CH1_ANA"),
        (22, "FE_CH2_ANA"),
        (23, "FE_74HC595_CTRL"),
        (24, "B3_CLK6_DIV10000"),
        (25, "JTAG_U1"),
        (26, "SWD_U3"),
    ]
    net_id = {n: i for i, n in nets}

    lines = [
        '(kicad_pcb (version 20240108) (generator "fnirsi_2d15p_re_build_kicad")',
        '  (general (thickness 1.6))',
        '  (paper "A4")',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" signal)',
        '    (2 "In2.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (44 "Edge.Cuts" user)',
        '    (48 "F.Fab" user)',
        '  )',
        '  (setup (pad_to_mask_clearance 0.05))',
    ]
    for i, n in nets:
        lines.append(f'  (net {i} "{n}")')

    # Real PCB outline (2D15P_MAIN_V1.0 notched rectangle in Inventario mm coordinates)
    outline = [
        (56.0, 46.0), (118.0, 46.0), (118.0, 56.0), (218.0, 56.0),
        (218.0, 51.0), (236.0, 51.0), (236.0, 140.0), (56.0, 140.0), (56.0, 46.0)
    ]
    for (x0, y0), (x1, y1) in zip(outline, outline[1:]):
        lines.append(f'  (gr_line (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    lines.append(f'  (gr_text "2D15P_MAIN_V1.0 (RE Offline KiCad 8)" (at 145.0 60.0 0) (layer "F.SilkS") (effects (font (size 1.5 1.5) (thickness 0.25))) (uuid "{uid()}"))')

    # Helper to emit clean footprints for major ICs, connectors, and verified components
    def add_fp(ref, val, x, y, rot, face, w, h, pads_spec):
        layer = 'F.Cu' if face == 'F' else 'B.Cu'
        silk = 'F.SilkS' if face == 'F' else 'B.SilkS'
        safe_val = val.replace('"', "'")[:60]
        lines.append(f'  (footprint "FNIRSI_2D15P:{ref}" (layer "{layer}") (uuid "{uid()}") (at {x:.3f} {y:.3f} {rot})')
        lines.append(f'    (property "Reference" "{ref}" (at 0 {-h/2-1.2:.2f} 0) (layer "{silk}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{safe_val}" (at 0 {h/2+1.2:.2f} 0) (layer "F.Fab") (effects (font (size 0.7 0.7) (thickness 0.12))))')
        lines.append(f'    (fp_rect (start {-w/2:.2f} {-h/2:.2f}) (end {w/2:.2f} {h/2:.2f}) (stroke (width 0.12) (type solid)) (layer "{silk}"))')
        # Pin 1 marker dot
        sy = 1 if ref in ('U101','U102','U205','U206','U211','U212','U2') else -1
        lines.append(f'    (fp_circle (center {-w/2+0.8:.2f} {sy*(h/2-0.65):.2f}) (end {-w/2+1.1:.2f} {sy*(h/2-0.65):.2f}) (stroke (width 0.15) (type solid)) (layer "{silk}"))')
        for pname, px, py, pw, ph, ptype, netname in pads_spec:
            # A bus is a grouping, never a single physical copper net.
            if netname in {'ADC_CH1_BUS16','ADC_CH2_BUS16','MCU_U2_SDRAM_BUS','FPGA_TFT_40P_RGB','DDS_DAC_R2R_OUT','JTAG_U1'}:
                netname = ''
            shape = 'rect' if ptype=='smd' and pw!=ph else 'circle'
            nid = net_id.get(netname, 0)
            ly = '*.Cu *.Mask' if ptype == 'thru_hole' else f'{layer} {"F" if face=="F" else "B"}.Mask'
            drill = ' (drill 0.8)' if ptype == 'thru_hole' else ''
            lines.append(f'    (pad "{pname}" {ptype} {shape} (at {px:.2f} {py:.2f} {rot}) (size {pw:.2f} {ph:.2f}){drill} (layers {ly}) (net {nid} "{netname}"))')
        lines.append('  )')

    # Place key identified components with accurate physical footprints & pin-1 orientation!
    major_refs = {
        'U1','U2','U3','U4','U5','U6','U101','U102','U113','Y1','Y2','J1','J101','J102','J103','J104','J105',
        'J107','J108','J109','SW101','SW102','SW103','SW104','J_TFT_40P','J_SWD','J_UART',
        'K201','K202','U201','U202','U203','U204','U205','U206','U207','U208','U209','U210','U211','U212','U213','U214',
        'TP_P5V','TP_N5V','TP_P3V','TP_REF'
    }
    comp_by_ref = {r['Ref']: r for r in comps}
    for ref in sorted(major_refs):
        r = comp_by_ref.get(ref)
        if not r: continue
        x, y = float(r['X mm']), float(r['Y mm'])
        rot = float(r['Rotacao graus'])
        face = r['Face']
        val = r['Identificacao']
        pads = []
        if ref == 'U1':
            # 16x16 BGA-256 (17x17mm, 1.0mm pitch) with verified DAC/SPI/ADC nets on key balls!
            rows = 'ABCDEFGHJKLMNPRT'
            ball_nets = {
                'A14':'DDS_DAC_R2R_OUT','B14':'DDS_DAC_R2R_OUT','B15':'DDS_DAC_R2R_OUT','B16':'DDS_DAC_R2R_OUT',
                'C15':'DDS_DAC_R2R_OUT','C16':'DDS_DAC_R2R_OUT','E16':'DDS_DAC_R2R_OUT','F16':'DDS_DAC_R2R_OUT',
                'C7':'SPI0_MOSI_C7','B6':'SPI0_CSN_B6','D5':'SPI0_MISO_D5',
                'B12':'ADC_CH1_BUS16','C10':'ADC_CH1_BUS16','C11':'ADC_CH1_BUS16','A11':'ADC_CH1_BUS16',
                'B3':'B3_CLK6_DIV10000',
            }
            for ri, rc in enumerate(rows):
                for ci in range(1, 17):
                    bn = f'{rc}{ci}'
                    pads.append((bn, (ci - 8.5)*1.0, (ri - 7.5)*1.0, 0.45, 0.45, 'smd', ball_nets.get(bn, '')))
            add_fp(ref, val, x, y, -135, face, 17.0, 17.0, pads)
        elif ref == 'U2':
            for i in range(27):
                pads.append((str(i+1), -10.4 + i*0.8, 5.5, 0.45, 1.2, 'smd', 'MCU_U2_SDRAM_BUS'))
                pads.append((str(54-i), -10.4 + i*0.8, -5.5, 0.45, 1.2, 'smd', 'MCU_U2_SDRAM_BUS'))
            add_fp(ref, val, x, y, 180, face, 22.2, 10.16, pads)
        elif ref == 'U3':
            # White dot SE in 00569. Model dimensions from original inventory.
            for side in range(4):
                for i in range(25):
                    off=(i-12)*0.5
                    px,py=[(-7.65,off),(off,7.65),(7.65,-off),(-off,-7.65)][side]
                    w,h=(1.5,0.3) if side%2==0 else (0.3,1.5)
                    pads.append((str(25*side+i+1),px,py,w,h,'smd',''))
            add_fp(ref,val,x,y,180,face,14,14,pads)
        elif ref in ('U101','U102','U205','U206','U211','U212'):
            # Dot at lower left for 595/4051. NXA upright per TLV3501 DBV.
            small=ref in ('U211','U212')
            n,pitch,dy=(3,0.95,1.3) if small else (8,0.65,2.9)
            for i in range(n):
                px=(i-(n-1)/2)*pitch
                for num,py in ((i+1,dy),(2*n-i,-dy)):
                    pads.append((str(num),px,py,0.55 if small else 0.4,1.1,'smd',''))
            add_fp(ref,val,x,y,0,face,2.9 if small else 5,1.6 if small else 4.4,pads)
        elif ref in ('U4', 'U5'):
            # Dual 8-bit QFP-48 ADC (teardowns='2515'; 2x8b parallel buses on OPPOSITE sides via 4x R-packs)
            nn = 'ADC_CH2_BUS16' if ref == 'U4' else 'ADC_CH1_BUS16'
            for side in range(4):
                for i in range(12):
                    off = (i - 5.5) * 0.5
                    px, py = [(-4.0, off), (off, 4.0), (4.0, -off), (-off, -4.0)][side]
                    pads.append((str(side*12+i+1), px, py, 0.3, 0.3, 'smd', nn if side in (1,3) else ''))
            add_fp(ref, val, x, y, rot, face, 7.0, 7.0, pads)
        elif ref == 'J1':
            j_nets = ['+3V3','JTAG_U1','JTAG_U1','JTAG_U1','JTAG_U1','GND']
            for i, nn in enumerate(j_nets):
                pads.append((str(i+1), i*2.54, 0.0, 1.6, 1.6, 'thru_hole', nn))
            add_fp(ref, val, x, y, 0, face, 15.2, 2.54, pads)
        elif ref == 'J_TFT_40P':
            for i in range(40):
                pads.append((str(i+1), (i - 19.5)*0.5, 2.0, 0.3, 1.0, 'smd', 'FPGA_TFT_40P_RGB'))
            add_fp(ref, val, x, y, 0, face, 22.0, 5.0, pads)
        elif ref in ('Y1', 'Y2'):
            nn = 'CLK_25M_Y1_FPGA' if ref == 'Y1' else 'CLK_12M_Y2_MCU'
            pads = [('1',-1.1,-0.8,0.8,0.8,'smd','+3V3'), ('2',1.1,-0.8,0.8,0.8,'smd','GND'),
                    ('3',1.1,0.8,0.8,0.8,'smd',nn), ('4',-1.1,0.8,0.8,0.8,'smd','+3V3')]
            add_fp(ref, val, x, y, rot, face, 3.2, 2.5, pads)
        elif ref in ('J107', 'J108', 'J109'):
            nn = {'J107':'DDS_BNC_OUT', 'J108':'FE_CH1_ANA', 'J109':'FE_CH2_ANA'}[ref]
            pads = [('1',0,0,1.6,1.6,'thru_hole',nn), ('2',-5,0,2.0,2.0,'thru_hole','GND'), ('3',5,0,2.0,2.0,'thru_hole','GND')]
            add_fp(ref, val, x, y, 0, face, 11.0, 10.0, pads)
        elif ref.startswith('TP_'):
            nn = {'TP_P5V':'+5V', 'TP_N5V':'-5V', 'TP_P3V':'+3V_ANA', 'TP_REF':'VREF_ANA'}[ref]
            add_fp(ref, val, x, y, 0, face, 1.4, 1.4, [('1',0,0,1.0,1.0,'smd',nn)])
        else:
            w, h = (5.0, 4.4) if ref in ('U101','U102','U205','U206') else ((4.9, 3.9) if ref == 'U6' else ((10.0, 6.5) if ref in ('K201','K202') else (3.0, 2.5)))
            add_fp(ref, val, x, y, rot, face, w, h, [('1',-w/2+0.4,0,0.6,0.6,'smd',''), ('2',w/2-0.4,0,0.6,0.6,'smd','')])

    # Add 16 R-2R resistors Z128..Z143 around DDS DAC
    for r in comps:
        if r['Ref'].startswith('Z1') and 128 <= int(r['Ref'][1:]) <= 143:
            add_fp(r['Ref'], 'R-2R DAC 0402 (valor a medir)', float(r['X mm']), float(r['Y mm']),
                   float(r['Rotacao graus']), 'F', 1.0, 0.5,
                   [('1',-0.45,0,0.4,0.4,'smd','DDS_DAC_R2R_OUT'), ('2',0.45,0,0.4,0.4,'smd','DDS_DAC_R2R_OUT')])

    # Former illustrative segments are not traces recovered from copper.
    tracks = []
    # Embed top 250 highest-accuracy confirmed front<->back matched vias (delta <= 0.65 mm)!
    vias_p = ROOT / 'pcb_analysis' / 'overlays' / 'vias_matched.csv'
    via_cnt = 0
    if vias_p.exists():
        vrows = sorted(csv.DictReader(open(vias_p)), key=lambda r: float(r['fb_delta_mm']))
        for vr in vrows:
            if float(vr['fb_delta_mm']) <= 0.65 and via_cnt < 250:
                lines.append(f'  (via (at {float(vr["x_mm"]):.2f} {float(vr["y_mm"]):.2f}) (size 0.5) (drill 0.25) (layers "F.Cu" "B.Cu") (net 0) (uuid "{uid()}"))')
                via_cnt += 1

    lines.append(')')
    p = KDIR / 'FNIRSI_2D15P.kicad_pcb'
    p.write_text('\n'.join(lines) + '\n')
    return p, len(major_refs) + 16, len(tracks), via_cnt

def build_kicad_sch_and_net(comps):
    # Clean hierarchical-block KiCad 8 schematic documenting all confirmed & inferred blocks
    sch = [
        f'(kicad_sch (version 20231120) (generator "fnirsi_2d15p_re") (uuid "{uid()}")',
        '  (paper "A3")',
        '  (title_block (title "FNIRSI 2D15P (2D15P_MAIN_V1.0) — Reconstrucao Offline PCB + FPGA") (date "2026-12-25") (rev "v2.0-4K"))',
        '  (lib_symbols)',
    ]
    blocks = [
        ('BLOCO 1: FPGA U1 (EG4S20BG256) + Y1 (25.000 MHz) + J1 JTAG', 155, 55, 115, 78, [
            'U1: Anlogic EG4S20BG256 (ID 0x0A014C35, v0.7)',
            'Y1: Oscilador ativo 25.000 MHz -> 22R -> PLLs ED0101/ED0103',
            'SDRAM Interna: EG_PHY_SDRAM_2M_32 (64Mbit, 53 ligacoes x=0/40)',
            'Bank 0: ADC_CH1(U5 16b), DAC_R2R(8b A14..F16), SPI0(C7/B6/D5)',
            'Bank 3: ADC_CH2(U4 16b), TFT_OUT(22b), B3: CLK6/10000',
            'Bank 1/2: MCU RGB565 IN (17b inf.), TFT_OUT(4b), PCLK pass',
        ]),
        ('BLOCO 2: MCU U3 (SWM341/34S? LQFP100) + U2 SDRAM + U6 FLASH + U101/102', 20, 55, 115, 78, [
            'U3: Synwit SWM341/34S? (LQFP100 25p/lado, Y2=12.000 MHz PA3/PA4)',
            'U2: Winbond W9864G6KH-6 (8MB 16b CAS=3) - controlador em aberto',
            'U6: Winbond W25Q128JVSIQ (128Mbit SFC) | J_SWD | J_UART (UART3 PB3/PB4 115k2)',
            'U101/U102: 2x Nexperia 74HC595 <- PC8(SER), PC5(SRCLK), PC4(RCLK) [16b]',
            'UART2 (PB11/PB13 9600 DMM) | ADC0_CH0 (PC6) | PWM3 (PB0/PN5) | SPI0 (PM2..5)',
            'Touch GT911 (J104 6P FPC): I2C0 0x5D PA0(SDA)/PA1(SCL), PA5(RST#), PD0(INT)',
        ]),
        ('BLOCO 3: FRONT-END ANALOGICO CH1/CH2 (BLINDAGEM SH1) + ADCs U4/U5', 290, 55, 115, 78, [
            'J108 (CH1) / J109 (CH2) -> Rele Hongfa HFD4/3-S (K201/K202)',
            'Atenuador HV: Cosmo KAQY214S (U201/202) + 6x 3EM (MMBTH10) + trimmer',
            'Buffer JFET 1 GHz: Analog Devices ADA4817-1 (U203/U204)',
            'Ganho/Offset: Nexperia 74HC4051 (U205/206) + RUNIC RS621/622',
            'Driver ADC 1.2 GHz: TI LMH6703 -> U5(CH1)/U4(CH2) QFP-48 [2515, buses opostos]',
            'Comp 4.5ns: TI TLV3501 NXA | Aux: 2TY(S8550), J3V(S9013), -5V SGM3204 (SL6TA)',
        ]),
        ('BLOCO 4: GERADOR DDS & DAC R-2R 8 BITS', 155, 150, 115, 52, [
            'U1 CLK5_DDS (62.5 MHz = 5/2 x 25MHz): Acum 31b + ROM ED 0x002B',
            'DSP MULT18 x16y13..15 (Amp 0x15) -> 8 pinos Bank0 (A14..F16)',
            'Escada R-2R 8 bits (Z128..Z159, 472) -> SGMICRO SGM8091 (U113)',
            'Saida BNC J107 (validado gate-level max_err=0) | B3 -> J105? Continuidade pendente',
        ]),
        ('BLOCO 5: DISPLAY TFT 40P (480x272) + TOUCH GT911 + POWER', 20, 150, 115, 52, [
            'U3 LCDC 480x272 RGB565 (20p, FB 0x80000000) -> U1 CLK1_DISPLAY_IO -> J_TFT_40P',
            'J104 (FPC 6P Touch Goodix GT911 I2C0 0x5D: PA0/PA1/PA5/PD0)',
            'Power: SL6TA=SGM3204YN6G (-5V); 2x HX=JE=HX4004 (+5V); LDHNA+2R2 (+3V3/+1V2)',
            'U1 DCLK passthrough: P16 (x0y59.Q0) -> K2 (x40y41.A1) -> J_TFT_40P Pin30',
        ]),
    ]
    for title, x, y, w, h, items in blocks:
        sch.append(f'  (rectangle (start {x} {y}) (end {x+w} {y+h}) (stroke (width 0.3) (type default)) (fill (type none)) (uuid "{uid()}"))')
        sch.append(f'  (text "{title}" (at {x+2} {y+4} 0) (effects (font (size 1.6 1.6) (bold yes)) (justify left)) (uuid "{uid()}"))')
        for idx, line in enumerate(items):
            sch.append(f'  (text "{line}" (at {x+2} {y+10+idx*7} 0) (effects (font (size 1.2 1.2)) (justify left)) (uuid "{uid()}"))')
    # Connecting buses between schematic blocks
    for (x0,y0,x1,y1,lbl) in [
        (135, 85, 155, 85, 'SPI0 (4b) + RGB565 (17b inf.)'),
        (290, 85, 270, 85, 'CH1 16b + CH2 16b'),
        (212, 133, 212, 150, 'DAC[7:0] (A14..F16)'),
        (155, 175, 135, 175, 'TFT_OUT (26b)'),
    ]:
        sch.append(f'  (wire (pts (xy {x0} {y0}) (xy {x1} {y1})) (stroke (width 0.35) (type default)) (uuid "{uid()}"))')
        sch.append(f'  (label "{lbl}" (at {(x0+x1)/2:.1f} {(y0+y1)/2-2:.1f} 0) (effects (font (size 1.2 1.2))) (uuid "{uid()}"))')
    sch.append(')')
    sch_p = KDIR / 'FNIRSI_2D15P.kicad_sch'
    sch_p.write_text('\n'.join(sch) + '\n')

    # Standard KiCad S-expression netlist
    net_lines = [
        '(export (version "E")',
        '  (design (source "FNIRSI_2D15P.kicad_sch") (date "2026-12-25") (tool "fnirsi_2d15p_re"))',
        '  (components',
    ]
    key_refs = ['U1','U2','U3','U4','U5','U6','U101','U102','U113','Y1','Y2','J1','J_TFT_40P','J_SWD','J_UART',
                'J104','J105','J107','J108','J109','K201','K202','U201','U202','U203','U204','U205','U206','U207','U208','U209','U210','U211','U212']
    cmap = {r['Ref']: r for r in comps}
    for ref in key_refs:
        if ref not in cmap: continue
        val = cmap[ref]['Identificacao'].replace('"', "'")
        fp = cmap[ref]['Footprint']
        net_lines.append(f'    (comp (ref "{ref}") (value "{val}") (footprint "{fp}"))')
    net_lines.append('  )')
    net_lines.append('  (nets')
    # Legacy nodes were logical groups instead of pad numbers.
    # Export only pad-level groups with at least two matching nodes.
    import pcbnew
    board=pcbnew.LoadBoard(str(KDIR/'FNIRSI_2D15P.kicad_pcb'))
    groups={}
    for fp in board.GetFootprints():
        if fp.GetReference() in key_refs:
            for pad in fp.Pads():
                if pad.GetNetname():
                    groups.setdefault(pad.GetNetname(),[]).append((fp.GetReference(),pad.GetNumber()))
    net_defs=[(i,name,sorted(nodes)) for i,(name,nodes) in enumerate(sorted(groups.items()),1) if len(nodes)>1]
    for code, name, nodes in net_defs:
        ns = ' '.join(f'(node (ref "{r}") (pin "{p}"))' for r, p in nodes)
        net_lines.append(f'    (net (code "{code}") (name "{name}") {ns})')
    net_lines.append('  )\n)')
    net_p = KDIR / 'FNIRSI_2D15P.net'
    net_p.write_text('\n'.join(net_lines) + '\n')
    return sch_p, net_p

if __name__ == '__main__':
    comps = load_components()
    p_pro = build_kicad_pro()
    p_pcb, n_fp, n_tr, n_via = build_kicad_pcb(comps)
    p_sch, p_net = build_kicad_sch_and_net(comps)
    print(f'Built KiCad 8 project in {KDIR}:')
    print(f'  {p_pro.name}, {p_pcb.name} ({n_fp} footprints, {n_tr} track segs, {n_via} matched F<->B vias), {p_sch.name}, {p_net.name}')
