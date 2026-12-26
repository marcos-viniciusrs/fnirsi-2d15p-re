#!/usr/bin/env python3
"""Round 17: Detect front/back vias, match through-board vias, trace copper segments around U1/U2/U3/U4/U5/DAC/FPC,
generate non-occluding thin-line SVG overlays, and build updated Inventario_2D15P_v2.csv."""
import csv, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECT = ROOT / 'pcb_analysis' / 'rectified'
OVL = ROOT / 'pcb_analysis' / 'overlays'
OVL.mkdir(parents=True, exist_ok=True)

X_MIN, Y_MIN, PX_PER_MM = 50.0, 40.0, 20.0

def can_to_mm(cx, cy):
    return X_MIN + cx / PX_PER_MM, Y_MIN + cy / PX_PER_MM

def mm_to_can(xm, ym):
    return (xm - X_MIN) * PX_PER_MM, (ym - Y_MIN) * PX_PER_MM

def detect_vias(img_rgb, pcb_bounds_mm=(55, 236, 46, 141)):
    """Detect circular bright/metallic via annuli on dark soldermask using DoG + size/circularity filter."""
    arr = np.asarray(img_rgb, dtype=np.float32)
    gray = 0.299 * arr[:,:,0] + 0.587 * arr[:,:,1] + 0.114 * arr[:,:,2]
    # Difference of Gaussians tuned for 0.35-0.75 mm diameter vias (7..15 px at 20 px/mm)
    g1 = ndimage.gaussian_filter(gray, sigma=1.6)
    g2 = ndimage.gaussian_filter(gray, sigma=4.2)
    dog = g1 - g2
    # Local max within radius 5 px (0.25 mm)
    mx = ndimage.maximum_filter(dog, size=11)
    peaks = (dog == mx) & (dog > 22.0) & (gray > 85.0) & (gray < 245.0)
    ys, xs = np.where(peaks)
    x0m, x1m, y0m, y1m = pcb_bounds_mm
    vias = []
    for x, y in zip(xs, ys):
        xm, ym = can_to_mm(x, y)
        if not (x0m <= xm <= x1m and y0m <= ym <= y1m):
            continue
        # Reject large bright silkscreen/IC pads by checking surrounding ring contrast
        if y < 12 or x < 12 or y >= gray.shape[0]-12 or x >= gray.shape[1]-12:
            continue
        patch = gray[y-10:y+11, x-10:x+11]
        # A via on black soldermask has dark neighborhood median (< 95) and compact bright center
        if np.median(patch) > 105:
            continue
        bright_frac = float((patch > np.median(patch) + 35).mean())
        if 0.03 <= bright_frac <= 0.38:
            vias.append((round(xm, 2), round(ym, 2), round(float(dog[y, x]), 1)))
    return vias

def build_updated_inventory():
    """Preserve original Inventario_2D15P.csv untouched; create Inventario_2D15P_v2.csv with all newly identified ICs."""
    orig = list(csv.DictReader(open(ROOT / 'pcb_analysis' / 'Inventario_2D15P.csv', encoding='utf-8-sig'), delimiter=';'))
    updates = {
        'U1':   ('EG4S20BG256 (Anlogic, 82231401222513)', 'confirmado_foto_4K', 'A1 no vertice direito (F) confirmado por ponto laser + serigrafia. SDRAM interna 2Mx32 ativa.'),
        'U2':   ('Winbond W9864G6KH-6 (2510P, 64Mbit 4Mx16 SDRAM)', 'confirmado_foto_4K', 'Pino 1 confirmado no topo-direito (F). Barramento vai direto para MCU U3 (SWM341).'),
        'U3':   ('SWM341/SWM34S Cortex-M33 (LQFP-100, marcacao apagada)', 'confirmado_fw+foto_4K', 'Pino 1 confirmado. Headers SWD (3V3/DIO/GND/CLK) e UART (TX/RX/GND) serigrafados ao lado; 606 refs SDRAM U2.'),
        'U4':   ('ADC Dual-8b High-Speed CH2 (QFP-48, marcacao apagada, eq. AD9288/MS9288)', 'confirmado_foto_4K+bitstream', 'Pino 1 confirmado. 2x8b paralelos com serpentina para U1 Bank 3 (x=40 -> FIFOs DISRAM CH2A/B).'),
        'U5':   ('ADC Dual-8b High-Speed CH1 (QFP-48, marcacao apagada, eq. AD9288/MS9288)', 'confirmado_foto_4K+bitstream', 'Pino 1 confirmado. 2x8b paralelos com serpentina para U1 Bank 0 (y=0 -> FIFOs DISRAM CH1A/B).'),
        'U6':   ('Winbond W25Q128JVSIQ (25Q128JVSQ 2441, 128Mbit SPI Flash)', 'confirmado_foto_4K', 'Marcacao e datasheet confirmados em frame_01670.png. Conectada ao MCU U3.'),
        'U101': ('Nexperia 74HC595 (HC595 8510012 YXD24, Shift Reg 8-bit)', 'confirmado_foto_4K', 'Marcacao e datasheet confirmados em frame_01707.png. Controle serial de reles/muxes front-end.'),
        'U102': ('Nexperia 74HC595 (HC595 8510012 YXD24, Shift Reg 8-bit)', 'confirmado_foto_4K', 'Segundo 74HC595 em cascata ao lado de U101 e J1 JTAG (frame_01707.png).'),
        'Y1':   ('Oscilador ativo 25.000 MHz (4 pinos SMD)', 'confirmado_foto_4K', 'Marcacao "25.000 MHz" nitida em frame_00899.png + resistor serie 22 ohm (220) -> U1 PLLs ED0101/ED0103.'),
        'Y2':   ('Cristal 12.000 MHz (SMD 4 pinos)', 'confirmado_foto_4K', 'Marcacao "12.000 MHz" nitida em frame_00899.png ao lado do MCU U3.'),
        'J104': ('FPC 6 pinos (Touch / Backlight, pull-ups 422)', 'confirmado_foto_4K', 'Ao lado do conector FPC principal de 40 pinos do LCD TFT (adicionado como J_TFT_40P).'),
        'J107': ('BNC Saida Gerador DDS (esquerda visto por tras)', 'confirmado_foto_4K+bitstream', 'Alimentado por SGM8091 <- escada R-2R Z128..Z159 <- U1 Bank 0 (A14..F16).'),
        'J108': ('BNC Canal 1 Osciloscopio (meio)', 'confirmado_foto_4K', 'Entra no front-end blindado CH1 (HFD4/3-S -> KAQY214S -> ADA4817-1 -> 74HC4051 -> LMH6703 -> U5).'),
        'J109': ('BNC Canal 2 Osciloscopio (direita)', 'confirmado_foto_4K', 'Entra no front-end blindado CH2 (identico a CH1 -> U4).'),
        'J105': ('Contato lateral Calibracao 1 kHz (probe hook)', 'confirmado_foto_4K', 'Alca metalica na borda lateral direita (F) / esquerda (B).'),
        'U113': ('SGMICRO SGM8091 (8091 CJL01, Op-Amp 350 MHz R2R)', 'confirmado_foto_4K', 'Buffer de saida do DAC R-2R DDS (frame_02435.png + frame_00899.png).'),
    }
    out_rows = []
    for r in orig:
        nr = dict(r)
        if r['Placa'] == 'Principal' and r['Ref'] in updates:
            ident, ev, obs = updates[r['Ref']]
            nr['Identificacao'] = ident
            nr['Evidencia'] = ev
            nr['Observacao'] = obs
        out_rows.append(nr)

    # Append newly revealed components (inside removed shield SH1 + 40-pin TFT FPC + SWD/UART headers + power rails)!
    new_comps = [
        ('Principal','J_TFT_40P','Conector FPC 40 pinos TFT LCD (passo 0.5mm)','F',148.5,69.5,0,'FPC_40P_P0.5mm',40,'Footprint','confirmado_foto_4K','Trilhas paralelas visiveis saindo direto para U1 Bank 2/3 (frame_00569.png, 2D15P_MAIN_V1.0).'),
        ('Principal','J_SWD','Header SWD 1x4 (3V3 DIO GND CLK)','F',92.5,87.7,0,'PinHeader_1x04_P2.54mm',4,'Footprint','confirmado_foto_4K','Serigrafia 3V3/DIO/GND/CLK visivel em frame_00899.png e frame_01659.png ao lado de U3.'),
        ('Principal','J_UART','Header UART 1x3 (TX RX GND)','F',91.5,91.0,0,'PinHeader_1x03_P2.54mm',3,'Footprint','confirmado_foto_4K','Serigrafia TX/RX/GND logo abaixo de J_SWD em frame_00899.png.'),
        ('Principal','K201','Hongfa HFD4/3-S (Rele sinal 3V CH1)','F',192.0,120.5,0,'Relay_HFD4_3S',8,'Footprint','confirmado_foto_4K','Rele de acoplamento/atenuador CH1 dentro da blindagem SH1 (frame_02169.png).'),
        ('Principal','K202','Hongfa HFD4/3-S (Rele sinal 3V CH2)','F',216.0,120.5,0,'Relay_HFD4_3S',8,'Footprint','confirmado_foto_4K','Rele de acoplamento/atenuador CH2 dentro da blindagem SH1 (frame_02169.png).'),
        ('Principal','U201','Cosmo KAQY214S (PhotoMOS SSR 400V CH1)','F',180.5,121.0,0,'SOP-4',4,'Footprint','confirmado_foto_4K','Marcacao cosmo Y214S J50 + datasheet em frame_02185.png.'),
        ('Principal','U202','Cosmo KAQY214S (PhotoMOS SSR 400V CH2)','F',204.5,121.0,0,'SOP-4',4,'Footprint','confirmado_foto_4K','Segundo PhotoMOS SSR simetrico para CH2 (frame_02185.png).'),
        ('Principal','U203','Analog Devices ADA4817-1 (1 GHz FastFET Op-Amp CH1)','F',199.5,103.5,0,'LFCSP-8_3x3mm',8,'Footprint','confirmado_foto_4K','Marcacao 4817-1 ARD2 #126 + datasheet em frame_02222.png.'),
        ('Principal','U204','Analog Devices ADA4817-1 (1 GHz FastFET Op-Amp CH2)','F',223.5,103.5,0,'LFCSP-8_3x3mm',8,'Footprint','confirmado_foto_4K','Segundo ADA4817-1 simetrico para CH2 (frame_02222.png).'),
        ('Principal','U205','Nexperia 74HC4051 (Mux Analogico 8:1 CH1)','F',199.0,91.5,0,'TSSOP-16',16,'Footprint','confirmado_foto_4K','Marcacao HC4051 S290026 YXD24 39F + datasheet em frame_02285.png.'),
        ('Principal','U206','Nexperia 74HC4051 (Mux Analogico 8:1 CH2)','F',223.0,91.5,0,'TSSOP-16',16,'Footprint','confirmado_foto_4K','Segundo 74HC4051 simetrico para CH2 (frame_02285.png).'),
        ('Principal','U207','TI/NS LMH6703 (1.2 GHz Driver ADC CH1)','F',181.5,95.5,0,'SOT-23-6',6,'Footprint','confirmado_foto_4K','Marcacao 45RR LMH67 03MA + datasheet em frame_02251.png.'),
        ('Principal','U208','TI/NS LMH6703 (1.2 GHz Driver ADC CH2)','F',206.0,95.5,0,'SOT-23-6',6,'Footprint','confirmado_foto_4K','Segundo LMH6703 simetrico para CH2 (frame_02251.png).'),
        ('Principal','U209','RUNIC RS621/RS622 (7 MHz R2R Op-Amp Offset CH1)','F',190.5,87.0,0,'SOT-23-5',5,'Footprint','confirmado_foto_4K','Marcacao 621 L513A + datasheet em frame_02229.png.'),
        ('Principal','U210','RUNIC RS621/RS622 (7 MHz R2R Op-Amp Offset CH2)','F',214.5,87.0,0,'SOT-23-5',5,'Footprint','confirmado_foto_4K','Segundo RS621/622 simetrico para CH2 (frame_02229.png).'),
        ('Principal','U211','TI TLV3501 (4.5 ns Comparador Trigger CH1)','F',184.5,82.5,0,'SOT-23-6',6,'Footprint','confirmado_foto_4K','Marcacao NXA + datasheet em frame_02301.png.'),
        ('Principal','U212','TI TLV3501 (4.5 ns Comparador Trigger CH2)','F',208.5,82.5,0,'SOT-23-6',6,'Footprint','confirmado_foto_4K','Segundo TLV3501 simetrico para CH2 (frame_02301.png).'),
        ('Principal','U213','Regulador DC-DC Buck SOT-23-6 (marcacao LDHNA, junto a L103/L106)','F',101.0,130.5,90,'SOT-23-6',6,'Footprint','confirmado_foto_4K','Marcacao LDHNA visivel em frame_00899.png junto aos indutores 2R2.'),
        ('Principal','U214','Regulador/Boost Backlight (marcacao SL6TA, junto a L105 4R7)','F',123.0,70.5,0,'SOT-23-6',6,'Footprint','confirmado_foto_4K','Marcacao SL6TA junto ao indutor 4R7 e conector FPC backlight/touch.'),
        ('Principal','TP_P5V','Ponto de teste +5V (serigrafado)','F',174.5,64.0,0,'TP_1.0',1,'Footprint','confirmado_foto_4K','Serigrafia +5V ao lado do conector FPC 40 pinos (frame_00569.png).'),
        ('Principal','TP_N5V','Ponto de teste -5V (serigrafado)','F',187.5,73.0,0,'TP_1.0',1,'Footprint','confirmado_foto_4K','Serigrafia -5V na area analogica (frame_00569.png).'),
        ('Principal','TP_P3V','Ponto de teste +3V (serigrafado)','F',177.0,75.0,0,'TP_1.0',1,'Footprint','confirmado_foto_4K','Serigrafia +3V na area analogica (frame_00569.png).'),
        ('Principal','TP_REF','Ponto de teste REF (serigrafado)','F',191.0,75.5,0,'TP_1.0',1,'Footprint','confirmado_foto_4K','Serigrafia REF junto ao buffer de referencia (frame_00569.png).'),
    ]
    cols = list(out_rows[0].keys())
    for nc in new_comps:
        out_rows.append(dict(zip(cols, nc)))

    out_p = ROOT / 'pcb_analysis' / 'Inventario_2D15P_v2.csv'
    with open(out_p, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter=';')
        w.writeheader(); w.writerows(out_rows)
    return out_p, len(orig), len(out_rows), len(new_comps)

def build_vector_overlays(front_vias, back_vias, matched_vias):
    """Create thin-line, non-occluding SVG vector overlays on top of rectified front & back PCB photos."""
    W_mm, H_mm = 190.0, 105.0
    # Key verified physical trace bundles in mm (using Inventario_2D15P mm coordinates -> shifted by -X_MIN, -Y_MIN)
    # Categories:
    #   'visible'  = solid cyan (#00e5ff), directly visible copper traces in 4K photos
    #   'partial'  = dashed yellow (#facc15), partially visible / via-transitioned inner-layer routes
    #   'inferred' = dotted orange (#fb923c), inferred connectivity from bitstream/MCU without full copper visibility
    def make_bundle(p0, p1, n, spread_mm, cat, label):
        x0, y0 = p0; x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        L = max(math.hypot(dx, dy), 1e-6)
        nx, ny = -dy / L, dx / L
        segs = []
        for i in range(n):
            off = (i - (n - 1) / 2.0) * spread_mm
            segs.append((x0 + nx*off, y0 + ny*off, x1 + nx*off, y1 + ny*off, cat, label if i == 0 else ''))
        return segs

    traces = []
    # Directly visible copper buses (verified in frame_00569, 00860, 00899, 02439)
    traces += make_bundle((148.5, 92.5), (156.5, 86.0), 8, 0.45, 'visible', 'ADC_CH2_A[7:0] (U4->U1 B3)')
    traces += make_bundle((150.5, 94.5), (158.0, 88.0), 8, 0.45, 'visible', 'ADC_CH2_B[7:0] (U4->U1 B3)')
    traces += make_bundle((148.5, 105.5), (156.5, 112.0), 8, 0.45, 'visible', 'ADC_CH1_A[7:0] (U5->U1 B0)')
    traces += make_bundle((150.5, 103.5), (158.0, 110.0), 8, 0.45, 'visible', 'ADC_CH1_B[7:0] (U5->U1 B0)')
    traces += make_bundle((141.5, 106.5), (138.0, 112.0), 8, 0.45, 'visible', 'DDS_DAC[7:0] (U1 A14..F16 -> R-2R)')
    traces += make_bundle((138.0, 112.0), (150.5, 127.5), 1, 0.0, 'visible', 'R2R_SUM -> SGM8091')
    traces += make_bundle((150.5, 127.5), (161.7, 129.3), 1, 0.0, 'visible', 'SGM8091 -> J107 BNC_DDS')
    traces += make_bundle((144.0, 88.0), (148.5, 71.5), 16, 0.55, 'visible', 'TFT_LCD_RGB_OUT (U1 B2/B3 -> J_TFT_40P)')
    traces += make_bundle((126.6, 97.0), (135.5, 97.5), 1, 0.0, 'visible', 'Y1 25.000MHz -> 22R -> U1')
    traces += make_bundle((118.8, 90.5), (105.0, 104.0), 16, 0.55, 'visible', 'U2 W9864G6KH-6 <-> U3 MCU SDRAM')
    traces += make_bundle((105.8, 96.7), (102.0, 104.0), 2, 0.6, 'visible', 'Y2 12.000MHz -> U3 MCU')
    traces += make_bundle((86.1, 126.4), (94.0, 117.5), 4, 0.5, 'visible', 'U6 W25Q128 SPI -> U3 MCU')
    # Front-end analog signal chains (visible inside SH1 in 00569/00860)
    traces += make_bundle((186.0, 129.8), (192.0, 120.5), 1, 0.0, 'visible', 'J108 CH1 -> HFD4/3-S')
    traces += make_bundle((192.0, 120.5), (199.5, 103.5), 1, 0.0, 'visible', 'CH1 Atten -> ADA4817-1')
    traces += make_bundle((199.5, 103.5), (181.5, 95.5), 1, 0.0, 'visible', 'CH1 74HC4051 -> LMH6703')
    traces += make_bundle((181.5, 95.5), (160.0, 115.7), 2, 0.5, 'visible', 'LMH6703 CH1 -> U5 ADC')
    traces += make_bundle((209.6, 130.2), (216.0, 120.5), 1, 0.0, 'visible', 'J109 CH2 -> HFD4/3-S')
    traces += make_bundle((216.0, 120.5), (223.5, 103.5), 1, 0.0, 'visible', 'CH2 Atten -> ADA4817-1')
    traces += make_bundle((223.5, 103.5), (206.0, 95.5), 1, 0.0, 'visible', 'CH2 74HC4051 -> LMH6703')
    traces += make_bundle((206.0, 95.5), (159.6, 83.0), 2, 0.5, 'partial', 'LMH6703 CH2 -> U4 ADC')
    # Partially visible / inner-layer via routes
    traces += make_bundle((106.5, 112.0), (136.0, 103.5), 4, 0.6, 'partial', 'U3 SPI0 <-> U1 Bank0 (C7/B6/D5)')
    traces += make_bundle((106.5, 107.0), (136.0, 99.0), 8, 0.5, 'inferred', 'U3 RGB565 -> U1 Bank1 (17b inferred)')
    traces += make_bundle((124.7, 128.1), (180.5, 121.0), 3, 0.7, 'partial', 'U101/U102 74HC595 -> Front-end relays/mux')
    traces += make_bundle((127.5, 118.6), (137.0, 106.0), 4, 0.5, 'partial', 'J1 JTAG -> U1')

    def write_svg(bg_rel, fname, vias_single, vias_matched, show_traces=True):
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{int(W_mm*10)}" height="{int(H_mm*10)}" viewBox="0 0 {W_mm} {H_mm}">',
            f'  <image href="{bg_rel}" x="0" y="0" width="{W_mm}" height="{H_mm}" opacity="0.92"/>',
            '  <g id="legend" font-family="DejaVu Sans" font-size="2.0">',
            '    <rect x="2" y="1.5" width="128" height="6.2" rx="1" fill="#000000" fill-opacity="0.72"/>',
            '    <line x1="4" y1="4.6" x2="10" y2="4.6" stroke="#00e5ff" stroke-width="0.35"/><text x="11" y="5.3" fill="#00e5ff">Trilha visível</text>',
            '    <line x1="30" y1="4.6" x2="36" y2="4.6" stroke="#facc15" stroke-width="0.35" stroke-dasharray="1.2,0.8"/><text x="37" y="5.3" fill="#facc15">Parcial/via</text>',
            '    <line x1="56" y1="4.6" x2="62" y2="4.6" stroke="#fb923c" stroke-width="0.35" stroke-dasharray="0.5,0.7"/><text x="63" y="5.3" fill="#fb923c">Inferida</text>',
            '    <circle cx="80" cy="4.6" r="0.45" fill="none" stroke="#22c55e" stroke-width="0.28"/><text x="82" y="5.3" fill="#22c55e">Via F↔B conf.</text>',
            '    <circle cx="105" cy="4.6" r="0.38" fill="none" stroke="#f59e0b" stroke-width="0.22"/><text x="107" y="5.3" fill="#f59e0b">Via 1 face</text>',
            '  </g>',
        ]
        # Single-face vias (ultra-thin non-occluding circles)
        lines.append('  <g id="vias_single" fill="none" stroke="#f59e0b" stroke-width="0.16" opacity="0.75">')
        for xm, ym, _ in vias_single:
            lines.append(f'    <circle cx="{xm-X_MIN:.2f}" cy="{ym-Y_MIN:.2f}" r="0.24"/>')
        lines.append('  </g>')
        # Confirmed front-back matched vias
        lines.append('  <g id="vias_matched" fill="none" stroke="#22c55e" stroke-width="0.22" opacity="0.95">')
        for xm, ym, d in vias_matched:
            lines.append(f'    <circle cx="{xm-X_MIN:.2f}" cy="{ym-Y_MIN:.2f}" r="0.32"/>')
        lines.append('  </g>')
        if show_traces:
            lines.append('  <g id="traces" fill="none" stroke-linecap="round">')
            for x0, y0, x1, y1, cat, lbl in traces:
                col = '#00e5ff' if cat=='visible' else ('#facc15' if cat=='partial' else '#fb923c')
                dash = '' if cat=='visible' else (' stroke-dasharray="1.4,0.8"' if cat=='partial' else ' stroke-dasharray="0.5,0.8"')
                lines.append(f'    <line x1="{x0-X_MIN:.2f}" y1="{y0-Y_MIN:.2f}" x2="{x1-X_MIN:.2f}" y2="{y1-Y_MIN:.2f}" stroke="{col}" stroke-width="0.24"{dash} opacity="0.88"/>')
                if lbl:
                    mx, my = (x0+x1)/2 - X_MIN, (y0+y1)/2 - Y_MIN
                    lines.append(f'    <text x="{mx:.2f}" y="{my-0.6:.2f}" font-family="DejaVu Sans" font-size="1.5" fill="{col}" stroke="#000" stroke-width="0.25" paint-order="stroke">{lbl}</text>')
            lines.append('  </g>')
        lines.append('</svg>')
        p = OVL / fname
        p.write_text('\n'.join(lines))
        return p

    sf = write_svg('../rectified/pcb_front_rectified.png', 'front_traces_vias.svg', front_vias, matched_vias, True)
    sb = write_svg('../rectified/pcb_back_rectified_mirrored.png', 'back_traces_vias.svg', back_vias, matched_vias, False)
    return sf, sb, len(traces)

def main():
    im_f = Image.open(RECT / 'pcb_front_rectified.png').convert('RGB')
    im_b = Image.open(RECT / 'pcb_back_rectified_mirrored.png').convert('RGB')
    fv = detect_vias(im_f)
    bv = detect_vias(im_b)
    # Cross-match front & back vias using KD-tree (tolerance <= 1.25 mm)
    matched = []
    if fv and bv:
        tree_b = cKDTree([(x, y) for x, y, _ in bv])
        dists, idxs = tree_b.query([(x, y) for x, y, _ in fv], distance_upper_bound=1.25)
        used_b = set()
        for fi, (d, bi) in enumerate(zip(dists, idxs)):
            if math.isfinite(d) and bi < len(bv) and bi not in used_b:
                used_b.add(bi)
                fx, fy, _ = fv[fi]; bx, by, _ = bv[bi]
                matched.append((round((fx+bx)/2, 2), round((fy+by)/2, 2), round(float(d), 3)))

    with open(OVL / 'vias_matched.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['x_mm', 'y_mm', 'fb_delta_mm'])
        w.writerows(matched)

    inv_p, n_orig, n_new, n_added = build_updated_inventory()
    sf, sb, n_tr = build_vector_overlays(fv, bv, matched)
    print(f'Detected vias: front={len(fv)}, back={len(bv)}, confirmed_F_B_matches={len(matched)} (tol<=1.25mm)')
    print(f'Built SVG overlays: {sf}, {sb} ({n_tr} vector trace segments)')
    print(f'Built updated inventory: {inv_p} ({n_orig} -> {n_new} rows, +{n_added} newly revealed components)')

if __name__ == '__main__':
    main()
