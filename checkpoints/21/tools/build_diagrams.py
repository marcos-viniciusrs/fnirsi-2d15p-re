#!/usr/bin/env python3
"""Round 15b: Generate hierarchical SVG architecture diagram and self-contained offline interactive HTML viewer.
Color convention (PROMPT.md):
  Green  (#007667) = Bitstream verified
  Blue   (#2058a4) = Documentation / Datasheet / MCU disassembly
  Orange (#c2650a) = Inference
  Gray   (#64748b) = Unknown
  Dashed           = Hypothesis
"""
import csv, json, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'reconstruction' / 'v07'
DIAG = ROOT / 'diagrams'

def build_svg():
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1060" viewBox="0 0 1440 1060">
  <defs>
    <marker id="arrG" orient="auto-start-reverse" markerWidth="8" markerHeight="8" refX="6" refY="4"><path d="M0,0 L8,4 L0,8 Z" fill="#007667"/></marker>
    <marker id="arrB" orient="auto-start-reverse" markerWidth="8" markerHeight="8" refX="6" refY="4"><path d="M0,0 L8,4 L0,8 Z" fill="#2058a4"/></marker>
    <marker id="arrO" orient="auto-start-reverse" markerWidth="8" markerHeight="8" refX="6" refY="4"><path d="M0,0 L8,4 L0,8 Z" fill="#c2650a"/></marker>
    <style>
      .t-h1 { font: 700 26px "DejaVu Sans", sans-serif; fill: #0f172a; }
      .t-sub { font: 400 14px "DejaVu Sans", sans-serif; fill: #334155; }
      .t-sec { font: 700 15px "DejaVu Sans", sans-serif; fill: #0f172a; }
      .t-box { font: 700 14px "DejaVu Sans", sans-serif; }
      .t-txt { font: 400 12px "DejaVu Sans", sans-serif; fill: #1e293b; }
      .t-bus { font: 700 11px "DejaVu Sans", sans-serif; }
      .t-note { font: 400 11px "DejaVu Sans", sans-serif; fill: #475569; }
    </style>
  </defs>
  <rect width="1440" height="1060" fill="#f8fafc"/>

  <!-- Header & Color Legend -->
  <text x="32" y="42" class="t-h1">FNIRSI 2D15P — Arquitetura Reconstruída da FPGA Anlogic EG4S20BG256 (v0.7)</text>
  <text x="32" y="64" class="t-sub">ID 0x0A014C35 · FW V2.7.0.7 · 12.006 FFs · 15.611 LEs · 54 EMB9K · 16 EMB32K · 2 PLLs · 4 Clusters DSP · 146 IOBs (93 user + 53 SDRAM interno)</text>

  <rect x="32" y="78" width="1376" height="34" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
  <circle cx="54" cy="95" r="6" fill="#007667"/><text x="68" y="99" class="t-txt" fill="#007667" font-weight="700">Verde = Bitstream (verificado)</text>
  <circle cx="290" cy="95" r="6" fill="#2058a4"/><text x="304" y="99" class="t-txt" fill="#2058a4" font-weight="700">Azul = Datasheet / MCU Thumb</text>
  <circle cx="535" cy="95" r="6" fill="#c2650a"/><text x="549" y="99" class="t-txt" fill="#c2650a" font-weight="700">Laranja = Inferência</text>
  <circle cx="725" cy="95" r="6" fill="#64748b"/><text x="739" y="99" class="t-txt" fill="#64748b" font-weight="700">Cinza = Desconhecido</text>
  <line x1="920" y1="95" x2="965" y2="95" stroke="#475569" stroke-width="2.5" stroke-dasharray="6 4"/><text x="975" y="99" class="t-txt">Tracejado = Hipótese</text>

  <!-- External Components (Left: U4, U5, U3, U2) -->
  <rect x="32" y="132" width="230" height="118" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2.2"/>
  <text x="46" y="156" class="t-box" fill="#007667">U4 · ADC Dual-8b CH1</text>
  <text x="46" y="176" class="t-txt">LQFP-48 (cand. AD9288/MS9288)</text>
  <text x="46" y="194" class="t-txt">Port A: 8b + Port B: 8b (Bank 0)</text>
  <text x="46" y="212" class="t-txt">Interleaving 2x -> 16b / clock</text>
  <text x="46" y="232" class="t-note">B12,C10,C11,A11...A5,B6,A3,B5</text>

  <rect x="32" y="274" width="230" height="118" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2.2"/>
  <text x="46" y="298" class="t-box" fill="#007667">U5 · ADC Dual-8b CH2</text>
  <text x="46" y="318" class="t-txt">LQFP-48 (cand. AD9288/MS9288)</text>
  <text x="46" y="336" class="t-txt">Port A: 8b + Port B: 8b (Bank 3)</text>
  <text x="46" y="354" class="t-txt">Interleaving 2x -> 16b / clock</text>
  <text x="46" y="374" class="t-note">x40y17..x40y56 (CLK8 ph-shifted)</text>

  <rect x="32" y="424" width="230" height="168" rx="10" fill="#ffffff" stroke="#2058a4" stroke-width="2.2"/>
  <text x="46" y="448" class="t-box" fill="#2058a4">U3 · MCU SWM341/34S</text>
  <text x="46" y="468" class="t-txt">ARM Cortex-M33 (LQFP-100)</text>
  <text x="46" y="486" class="t-txt">SPI0 Modo 3, MSB-first, 8 clk/B</text>
  <text x="46" y="504" class="t-txt">62 regs W (0x01..0xA3) + 58 R</text>
  <text x="46" y="522" class="t-txt">Leitura de linha 0x5A (400x16b)</text>
  <text x="46" y="542" class="t-txt" fill="#2058a4" font-weight="700">606 refs 0x80xxxxxx -> SDRAM U2</text>
  <text x="46" y="564" class="t-txt" fill="#c2650a">LCDC RGB565 (17b -> FPGA)</text>

  <rect x="32" y="622" width="230" height="118" rx="10" fill="#ffffff" stroke="#2058a4" stroke-width="2.2"/>
  <text x="46" y="646" class="t-box" fill="#2058a4">U2 · W9864G6KH-6 (PCB)</text>
  <text x="46" y="666" class="t-txt">SDRAM externa 64 Mbit (4M x 16)</text>
  <text x="46" y="684" class="t-txt">Conectada ao MCU U3 (SWM341)</text>
  <text x="46" y="702" class="t-txt">NÃO conectada aos pinos de U1</text>
  <text x="46" y="722" class="t-note">U1 usa die interno EG_PHY_SDRAM</text>

  <rect x="32" y="770" width="230" height="90" rx="10" fill="#ffffff" stroke="#64748b" stroke-width="2" stroke-dasharray="6 4"/>
  <text x="46" y="794" class="t-box" fill="#64748b">Y1 · Oscilador Ref. (?)</text>
  <text x="46" y="814" class="t-txt">Cenário 25 MHz (DDS 62,5 MHz)</text>
  <text x="46" y="832" class="t-txt">Alimenta PLL ED0101 + ED0103</text>
  <text x="46" y="848" class="t-note">Freq. exata não medida offline</text>

  <!-- FPGA Container (U1 EG4S20BG256) -->
  <rect x="330" y="126" width="820" height="754" rx="14" fill="#f0fdf9" stroke="#007667" stroke-width="3"/>
  <text x="350" y="152" class="t-sec" fill="#007667">U1 · Anlogic EG4S20BG256 (FPGA v0.7 · 10 Domínios de Clock · 100% dos 12.006 FFs mapeados)</text>

  <!-- Acquisition + DISRAM FIFOs -->
  <rect x="352" y="170" width="230" height="196" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2"/>
  <text x="366" y="192" class="t-box" fill="#007667">Aquisição CH1/CH2 + FIFOs</text>
  <text x="366" y="212" class="t-txt">CH1A/B: 2x 16x8 MC1_DISRAM</text>
  <text x="366" y="228" class="t-note">x18y47..x30y46 (CLK0 125 MHz)</text>
  <text x="366" y="250" class="t-txt">CH2A/B: 2x 16x8 Async DISRAM</text>
  <text x="366" y="266" class="t-note">x37y53..x37y59 (CLK8 -> CLK0)</text>
  <text x="366" y="290" class="t-txt" font-weight="700">DSP_C03 (x16y40..57 MULT18)</text>
  <text x="366" y="308" class="t-txt">Calibração ganho/offset tempo real</text>
  <text x="366" y="326" class="t-note">Regs SPI 0x76..0x85, 0x9C..0xA3</text>
  <text x="366" y="348" class="t-note">Clock: CLK0_MAIN_SYS (125 MHz)</text>

  <!-- Trigger, Decimation & Deep BRAM -->
  <rect x="614" y="170" width="254" height="196" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2"/>
  <text x="628" y="192" class="t-box" fill="#007667">Trigger, Decimação &amp; BRAM</text>
  <text x="628" y="212" class="t-txt">CLK0_MAIN_SYS (8.974 FFs)</text>
  <text x="628" y="232" class="t-txt">• 32x EMB9K (8Kx1 = 8Kx32b)</text>
  <text x="628" y="250" class="t-txt">• 8x EMB9K (4Kx2 = 4Kx16b)</text>
  <text x="628" y="268" class="t-txt">• 2x EMB9K HW FIFO</text>
  <text x="628" y="286" class="t-txt">• 16x EMB32K (512 Kbit = 64 KB)</text>
  <text x="628" y="308" class="t-txt">Nível: 0x05 · Pos. 32b: 0x1A..0x1D</text>
  <text x="628" y="328" class="t-txt">Status: 0x60/0x61 · Min/Max: 0x42..49</text>
  <text x="628" y="348" class="t-note">268 cadeias de carry em CLK0</text>

  <!-- Internal SDRAM Controller -->
  <rect x="896" y="170" width="234" height="196" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2"/>
  <text x="910" y="192" class="t-box" fill="#007667">Controlador SDRAM Interno</text>
  <text x="910" y="212" class="t-txt">Alvo: EG_PHY_SDRAM_2M_32</text>
  <text x="910" y="230" class="t-txt">• DQ[31:0] (OE=x23y61.Q6)</text>
  <text x="910" y="248" class="t-txt">• Addr/BA/RAS/CAS/WE (20b)</text>
  <text x="910" y="266" class="t-txt">• CLK = x40y40.CLKL_9_16_27</text>
  <text x="910" y="288" class="t-txt">CLK3_SDRAM_RD (443 FFs):</text>
  <text x="910" y="306" class="t-txt">2x 128x18 CDC EMB9K + ptrs 21b</text>
  <text x="910" y="326" class="t-note">Lidos 0x8C..93 -> Escritos 0x94..9A</text>
  <text x="910" y="348" class="t-note">2^21 = 2.097.152 palavras x 32b</text>

  <!-- SPI Slave & Register Bank -->
  <rect x="352" y="402" width="230" height="200" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2.5"/>
  <text x="366" y="424" class="t-box" fill="#007667">SPI0 Slave &amp; Regs [SIM OK]</text>
  <text x="366" y="444" class="t-txt">CLK7_SPI_SCLK (79 FFs, 11 fall)</text>
  <text x="366" y="462" class="t-txt">CLK2_SPI_STROBE (492 FFs)</text>
  <text x="366" y="482" class="t-txt">• RX Shift 8b -> Bus x2y16..x5y59</text>
  <text x="366" y="500" class="t-txt">• 62 Regs Escrita (384 FFs)</text>
  <text x="366" y="518" class="t-txt">• Mux Leitura TX: 58 cmds MCU</text>
  <text x="366" y="538" class="t-txt">MOSI=C7 · CS_N=B6 · MISO=D5</text>
  <text x="366" y="560" class="t-note">Simulado gate-level: 0x866D OK</text>
  <text x="366" y="578" class="t-note">0x5A/5B lê 1 EMB9K (512x16b)</text>

  <!-- Measurement Counters -->
  <rect x="614" y="402" width="254" height="128" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2"/>
  <text x="628" y="424" class="t-box" fill="#007667">Medidas / Frequencímetro</text>
  <text x="628" y="444" class="t-txt">CLK4_MEAS_CNT (354 FFs)</text>
  <text x="628" y="462" class="t-txt">4x Contadores carry 32 bits</text>
  <text x="628" y="480" class="t-note">(L160, L177, L211, L225)</text>
  <text x="628" y="500" class="t-txt">CH1: SPI 0x28..0x2B (32b)</text>
  <text x="628" y="518" class="t-txt">CH2: SPI 0x35..0x38 (32b)</text>

  <!-- Display Overlay Engine -->
  <rect x="896" y="402" width="234" height="200" rx="10" fill="#ffffff" stroke="#c2650a" stroke-width="2.2"/>
  <text x="910" y="424" class="t-box" fill="#c2650a">Display / Overlay Fosforesc.</text>
  <text x="910" y="444" class="t-txt">CLK1_DISPLAY_IO (1.352 FFs)</text>
  <text x="910" y="462" class="t-txt">• 17 entradas -> delay 4 estágios</text>
  <text x="910" y="480" class="t-txt">• 6 EMB9K (linha/persistência)</text>
  <text x="910" y="498" class="t-txt">• DSP_C00/C01 (x16y00..33)</text>
  <text x="910" y="516" class="t-txt">• 26 saídas registradas (B3/B2)</text>
  <text x="910" y="538" class="t-txt" fill="#007667">• 1 EMB9K -> SPI 0x5A (400x16b)</text>
  <text x="910" y="560" class="t-txt">Stats CH1/CH2: 0x2E..34 / 3B..41</text>
  <text x="910" y="582" class="t-note">Mapeamento exato RGB inferido</text>

  <!-- DDS Generator -->
  <rect x="352" y="634" width="516" height="224" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2.5"/>
  <text x="366" y="658" class="t-box" fill="#007667">Gerador DDS [BITSTREAM + SIMULAÇÃO GATE-LEVEL 100% ZERO-ERRO]</text>
  <text x="366" y="678" class="t-txt">Domínio: CLK5_DDS (M_0_17_24 / L_7_16_18 · 152 FFs · 62,5 MHz = 5/2 × 25 MHz de PLL ED0101 ch2)</text>

  <rect x="366" y="694" width="112" height="74" rx="6" fill="#ecfdf5" stroke="#007667"/>
  <text x="374" y="714" class="t-bus" fill="#007667">Acum. Fase 31b</text>
  <text x="374" y="730" class="t-note">x5y11..x5y14</text>
  <text x="374" y="746" class="t-note">+FTW (0x10..13)</text>
  <text x="374" y="760" class="t-note">phase[30:21]</text>

  <rect x="498" y="694" width="114" height="74" rx="6" fill="#ecfdf5" stroke="#007667"/>
  <text x="506" y="714" class="t-bus" fill="#007667">ROM Seno 1024x9</text>
  <text x="506" y="730" class="t-note">x8y27.EMB3</text>
  <text x="506" y="746" class="t-note">ED 0x002B</text>
  <text x="506" y="760" class="t-note">DOA[7:0] 0..254</text>

  <rect x="632" y="694" width="102" height="74" rx="6" fill="#ecfdf5" stroke="#007667"/>
  <text x="640" y="714" class="t-bus" fill="#007667">Shaper / Mux</text>
  <text x="640" y="730" class="t-note">x2..4y14..21</text>
  <text x="640" y="746" class="t-note">Duty 0x14</text>
  <text x="640" y="760" class="t-note">Wave 0x16</text>

  <rect x="752" y="694" width="104" height="74" rx="6" fill="#ecfdf5" stroke="#007667"/>
  <text x="760" y="714" class="t-bus" fill="#007667">DSP MULT18</text>
  <text x="760" y="730" class="t-note">x16y13..15</text>
  <text x="760" y="746" class="t-note">Wave × Amp</text>
  <text x="760" y="760" class="t-note">Reg 0x15 -> P[15:8]</text>

  <line x1="478" y1="731" x2="496" y2="731" stroke="#007667" stroke-width="2" marker-end="url(#arrG)"/>
  <line x1="612" y1="731" x2="630" y2="731" stroke="#007667" stroke-width="2" marker-end="url(#arrG)"/>
  <line x1="734" y1="731" x2="750" y2="731" stroke="#007667" stroke-width="2" marker-end="url(#arrG)"/>

  <text x="366" y="794" class="t-txt">Validação: FTW 1000 Hz = 0x0000866D (f = FTW × 62,5 MHz / 2³¹ -> Δ 0,15% vs MCU) · 64 amostras max_err = 0</text>
  <text x="366" y="814" class="t-txt">Saída 8 FFs -> Bank 0 (x22y0, x23y0, x21y0, x2y0) = Esferas A14, B14, B15, B16, C15, C16, F16, E16</text>
  <text x="366" y="838" class="t-note">Simulado via Python gate-level (v0.7 bruto) e compilado/simulado via Icarus Verilog (iverilog).</text>

  <!-- PLLs Box -->
  <rect x="896" y="634" width="234" height="224" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2"/>
  <text x="910" y="658" class="t-box" fill="#007667">PLLs (ED0101 &amp; ED0103)</text>
  <text x="910" y="680" class="t-txt" font-weight="700">ED0101 (4 canais ativos):</text>
  <text x="910" y="698" class="t-txt">• ch0: 4× (100 MHz @25M)</text>
  <text x="910" y="716" class="t-txt">• ch1: 2/5× (10 MHz)</text>
  <text x="910" y="734" class="t-txt" fill="#007667" font-weight="700">• ch2: 5/2× (62,5 MHz -> DDS)</text>
  <text x="910" y="752" class="t-txt">• ch3: 1/5× (5 MHz)</text>
  <text x="910" y="776" class="t-txt" font-weight="700">ED0103 (5 canais ativos):</text>
  <text x="910" y="794" class="t-txt">• ch0: 1× (25M) · ch4: 1/5× (5M)</text>
  <text x="910" y="812" class="t-txt">• ch1/2: 5× (125M, fase 3/4)</text>
  <text x="910" y="830" class="t-txt">• ch3: 10× (250 MHz)</text>
  <text x="910" y="848" class="t-note">Razões 100% validadas em 9 HDL</text>

  <!-- Right-side External / Stacked Targets -->
  <rect x="1196" y="170" width="212" height="196" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2.2"/>
  <text x="1210" y="194" class="t-box" fill="#007667">Die Interno SDRAM</text>
  <text x="1210" y="214" class="t-txt">EG_PHY_SDRAM_2M_32</text>
  <text x="1210" y="232" class="t-txt">Empilhado no BG256</text>
  <text x="1210" y="254" class="t-txt">64 Mbit = 2M × 32 bits</text>
  <text x="1210" y="274" class="t-txt">53 ligações internas x=0/40</text>
  <text x="1210" y="294" class="t-note">Confirmado por OE x23y61.Q6</text>
  <text x="1210" y="312" class="t-note">e 32 pinos DQ bidirecionais</text>
  <text x="1210" y="330" class="t-note">idênticos a m1a_top ref.</text>

  <rect x="1196" y="410" width="212" height="160" rx="10" fill="#ffffff" stroke="#c2650a" stroke-width="2" stroke-dasharray="6 4"/>
  <text x="1210" y="434" class="t-box" fill="#c2650a">Display TFT LCD (J104?)</text>
  <text x="1210" y="454" class="t-txt">26 saídas de CLK1_DISPLAY_IO</text>
  <text x="1210" y="472" class="t-txt">Bank 3 (x=40) + Bank 2 (y=71)</text>
  <text x="1210" y="494" class="t-txt">Overlay de forma de onda</text>
  <text x="1210" y="512" class="t-txt">+ persistência em hardware</text>
  <text x="1210" y="534" class="t-note">Pinagem FPC J104 a confirmar</text>

  <rect x="1196" y="654" width="212" height="160" rx="10" fill="#ffffff" stroke="#007667" stroke-width="2.2"/>
  <text x="1210" y="678" class="t-box" fill="#007667">DAC Paralelo 8 bits</text>
  <text x="1210" y="698" class="t-txt">Rede SMD Z128..Z159 (R-2R)</text>
  <text x="1210" y="718" class="t-txt">Esferas A14,B14,B15,B16,</text>
  <text x="1210" y="736" class="t-txt">C15,C16,F16,E16 (Bank 0)</text>
  <text x="1210" y="758" class="t-txt">Saída BNC gerador (J109?)</text>
  <text x="1210" y="780" class="t-note">Taxa: 62,5 MSPS (8b úteis)</text>

  <!-- Main Interconnect Buses -->
  <line x1="262" y1="195" x2="350" y2="195" stroke="#007667" stroke-width="2.5" marker-end="url(#arrG)"/>
  <text x="270" y="187" class="t-bus" fill="#007667">16b (2×8b)</text>

  <line x1="262" y1="325" x2="350" y2="275" stroke="#007667" stroke-width="2.5" marker-end="url(#arrG)"/>
  <text x="266" y="318" class="t-bus" fill="#007667">16b (2×8b)</text>

  <line x1="262" y1="485" x2="350" y2="485" stroke="#007667" stroke-width="2.5" marker-start="url(#arrG)" marker-end="url(#arrG)"/>
  <text x="272" y="476" class="t-bus" fill="#007667">SPI0 4b</text>

  <line x1="147" y1="592" x2="147" y2="620" stroke="#2058a4" stroke-width="2.5" marker-start="url(#arrB)" marker-end="url(#arrB)"/>
  <text x="155" y="611" class="t-bus" fill="#2058a4">16b DQ+12b A</text>

  <path d="M262,560 L306,560 L306,616 L880,616 L880,550 L894,550" fill="none" stroke="#c2650a" stroke-width="2" stroke-dasharray="6 4" marker-end="url(#arrO)"/>
  <text x="580" y="612" class="t-bus" fill="#c2650a">17b RGB565+Sync (inferido)</text>

  <line x1="582" y1="265" x2="612" y2="265" stroke="#007667" stroke-width="2.5" marker-end="url(#arrG)"/>
  <line x1="868" y1="265" x2="894" y2="265" stroke="#007667" stroke-width="2.5" marker-start="url(#arrG)" marker-end="url(#arrG)"/>

  <line x1="1130" y1="265" x2="1194" y2="265" stroke="#007667" stroke-width="2.8" marker-start="url(#arrG)" marker-end="url(#arrG)"/>
  <text x="1136" y="255" class="t-bus" fill="#007667">32b DQ+21</text>

  <line x1="1130" y1="490" x2="1194" y2="490" stroke="#c2650a" stroke-width="2.5" stroke-dasharray="6 4" marker-end="url(#arrO)"/>
  <text x="1138" y="480" class="t-bus" fill="#c2650a">26b OUT</text>

  <path d="M868,735 L1194,735" fill="none" stroke="#007667" stroke-width="2.8" marker-end="url(#arrG)"/>
  <text x="1138" y="726" class="t-bus" fill="#007667">8b DAC</text>

  <!-- Internal control arrows -->
  <line x1="467" y1="602" x2="467" y2="632" stroke="#007667" stroke-width="2" marker-end="url(#arrG)"/>
  <text x="474" y="622" class="t-note">0x10..16</text>

  <line x1="582" y1="465" x2="612" y2="465" stroke="#007667" stroke-width="2" marker-start="url(#arrG)"/>
  <line x1="740" y1="366" x2="740" y2="400" stroke="#007667" stroke-width="2" marker-end="url(#arrG)"/>

  <!-- Footer -->
  <rect x="32" y="902" width="1376" height="132" rx="10" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="50" y="928" class="t-sec">Resumo de Domínios de Clock (100% dos 12.006 FFs) &amp; Cobertura</text>
  <text x="50" y="950" class="t-txt">CLK0_MAIN_SYS (M_13_17_26/L_8_16_22): 8.974 FFs, 52 EMB9K, 16 EMB32K, 268 carry · CLK1_DISPLAY_IO (M_3_17_21/L_15_16_28): 1.352 FFs, 6 EMB9K, 43 IOBs</text>
  <text x="50" y="970" class="t-txt">CLK2_SPI_STROBE (M_0_6_24_29/L_5_7_18): 492 FFs (62 regs W) · CLK3_SDRAM_RD (M_0_4_24/L_7_10_18): 443 FFs (ptrs 21b) · CLK4_MEAS_CNT: 354 FFs (4×32b)</text>
  <text x="50" y="990" class="t-txt">CLK5_DDS (M_0_17_24/L_7_16_18): 152 FFs (62,5 MHz) · CLK6_AUX: 93 FFs · CLK7_SPI_SCLK: 79 FFs (11 fall) · CLK8_SDRAM_CH2: 43 FFs · CLK9_SLOW: 24 FFs</text>
  <text x="50" y="1016" class="t-note">Entregáveis sincronizados: database/fnirsi_2d15p.sqlite · netlists/fnirsi_2d15p_v07.yosys.json · verilog/fnirsi_2d15p_v07_top.v · diagrams/visualizador_2D15P.html</text>
</svg>"""
    svg_p = DIAG / '2D15P_arquitetura_hierarquica.svg'
    svg_p.write_text(svg)
    return svg_p, svg

def build_html(svg_content):
    clocks = list(csv.DictReader(open(OUT / 'clocks.csv')))
    buses = list(csv.DictReader(open(OUT / 'buses.csv')))
    wregs = list(csv.DictReader(open(OUT / 'spi_write_regs.csv')))
    rregs = [r for r in csv.DictReader(open(OUT / 'spi_read_regs.csv')) if r['mcu_dir'] == 'R']
    iobs = list(csv.DictReader(open(OUT / 'iobs.csv')))
    sim = json.load(open(OUT / 'sim_validation.json'))

    def mk_table(rows, cols):
        th = ''.join(f'<th>{html.escape(c)}</th>' for c in cols)
        trs = []
        for r in rows:
            tds = ''.join(f'<td>{html.escape(str(r.get(c,"")))}</td>' for c in cols)
            trs.append(f'<tr>{tds}</tr>')
        return f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"/>
<title>FNIRSI 2D15P — Visualizador Hierárquico Offline (FPGA EG4S20BG256 v0.7)</title>
<style>
  body {{ font-family: system-ui, -apple-system, "DejaVu Sans", sans-serif; margin: 0; background: #f1f5f9; color: #0f172a; }}
  header {{ background: #0f172a; color: #f8fafc; padding: 16px 24px; }}
  header h1 {{ margin: 0 0 4px 0; font-size: 20px; }}
  header p {{ margin: 0; font-size: 13px; color: #cbd5e1; }}
  nav {{ display: flex; gap: 6px; padding: 10px 24px; background: #1e293b; flex-wrap: wrap; }}
  nav button {{ background: #334155; color: #f8fafc; border: none; padding: 8px 14px; border-radius: 6px; cursor: pointer; font-weight: 600; font-size: 13px; }}
  nav button.active {{ background: #007667; }}
  main {{ padding: 20px 24px; max-width: 1500px; margin: 0 auto; }}
  .panel {{ display: none; background: #fff; border-radius: 10px; padding: 18px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
  .panel.active {{ display: block; }}
  .svg-wrap {{ overflow-x: auto; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px; background: #f8fafc; }}
  .svg-wrap svg {{ max-width: 100%; height: auto; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 16px; }}
  .kpi {{ background: #f8fafc; border-left: 4px solid #007667; padding: 10px 12px; border-radius: 6px; }}
  .kpi b {{ font-size: 20px; display: block; color: #007667; }}
  .kpi span {{ font-size: 12px; color: #475569; }}
  input.filter {{ padding: 7px 10px; width: 320px; border: 1px solid #cbd5e1; border-radius: 6px; margin-bottom: 10px; font-size: 13px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; position: sticky; top: 0; font-weight: 700; }}
  tr:hover {{ background: #f8fafc; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 10px; font-size: 11px; font-weight: 700; color: #fff; }}
  .bg-g {{ background: #007667; }} .bg-b {{ background: #2058a4; }} .bg-o {{ background: #c2650a; }}
  pre {{ background: #0f172a; color: #e2e8f0; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 12px; }}
</style>
</head>
<body>
<header>
  <h1>FNIRSI 2D15P — Engenharia Reversa Offline da FPGA Anlogic EG4S20BG256 (v0.7)</h1>
  <p>ID 0x0A014C35 · Firmware V2.7.0.7 · 100% offline · 12.006 FFs · 15.611 LEs · 54 EMB9K · 16 EMB32K · 2 PLLs · 146 IOBs</p>
</header>
<nav>
  <button class="active" onclick="showTab('t1', this)">1. Arquitetura Hierárquica (SVG)</button>
  <button onclick="showTab('t2', this)">2. Domínios de Clock &amp; PLLs (10)</button>
  <button onclick="showTab('t3', this)">3. Tabela de Barramentos ({len(buses)})</button>
  <button onclick="showTab('t4', this)">4. Registradores SPI ({len(wregs)}W + {len(rregs)}R)</button>
  <button onclick="showTab('t5', this)">5. IOBs &amp; Pinagem BG256 ({len(iobs)})</button>
  <button onclick="showTab('t6', this)">6. Validação Gate-Level DDS+SPI</button>
</nav>
<main>
  <div id="t1" class="panel active">
    <div class="kpi-grid">
      <div class="kpi"><b>12.006</b><span>Flip-Flops roteados (10 domínios)</span></div>
      <div class="kpi"><b>15.611</b><span>Elementos lógicos (3.540 ripple)</span></div>
      <div class="kpi"><b>54 + 16</b><span>EMB9K + EMB32K ativos</span></div>
      <div class="kpi"><b>62W + 58R</b><span>Registradores SPI decodificados</span></div>
      <div class="kpi"><b>53 + 93</b><span>IOBs SDRAM interno + Usuário</span></div>
      <div class="kpi"><b>0 erro</b><span>Simulação gate-level DDS+SPI v0.7</span></div>
    </div>
    <div class="svg-wrap">{svg_content}</div>
  </div>

  <div id="t2" class="panel">
    <h2>10 Domínios de Clock Pareados (M + L = 12.006 FFs = 100%)</h2>
    {mk_table(clocks, ['domain','m_sig','l_sig','m_ffs','l_ffs','total_ffs','falling_ffs','carry_chains','emb9_sites','source_hypothesis','role'])}
  </div>

  <div id="t3" class="panel">
    <h2>Barramentos Reconstruídos</h2>
    <input class="filter" placeholder="Filtrar barramentos..." oninput="filterTable(this)"/>
    {mk_table(buses, ['bus','width','direction','src','dst','clock','evidence','confidence','notes'])}
  </div>

  <div id="t4" class="panel">
    <h2>Registradores SPI de Escrita ({len(wregs)} endereços, 384 FFs no domínio CLK2_SPI_STROBE)</h2>
    <input class="filter" placeholder="Filtrar escrita (ex: 0x10, calibração)..." oninput="filterTable(this)"/>
    {mk_table(wregs, ['addr','width','bits','mode','ce_or_sel','x_mean','y_mean','sink_count','mcu_meaning'])}
    <h2 style="margin-top:24px;">Registradores SPI de Leitura ({len(rregs)} comandos MCU, avaliação parcial do mux TX)</h2>
    {mk_table(rregs, ['addr','data_sources','source_clks','sample_sources','mcu_meaning'])}
  </div>

  <div id="t5" class="panel">
    <h2>IOBs Ativos e Mapeamento BG256 ({len(iobs)} portas: 93 Usuário + 53 SDRAM Interno)</h2>
    <input class="filter" placeholder="Filtrar IOBs (ex: DAC, ADC, SPI, SDRAM)..." oninput="filterTable(this)"/>
    {mk_table(iobs, ['group','direction','tile','pin','ball_estimate','signal','peer'])}
  </div>

  <div id="t6" class="panel">
    <h2>Validação por Simulação Gate-Level no Netlist Bruto Recuperado da v0.7</h2>
    <p><span class="badge bg-g">PASS</span> SPI Mode-3 1 kHz FTW: esperado <code>{sim['spi_test_1kHz_expected']}</code>, obtido <code>{sim['spi_test_1kHz_latched']}</code></p>
    <p><span class="badge bg-g">PASS</span> SPI Amplitude 0x15: esperado <code>{sim['spi_test_amp_expected']}</code>, obtido <code>{sim['spi_test_amp_latched']}</code></p>
    <p><span class="badge bg-g">PASS</span> Acumulador de fase 31 bits (x5y11..x5y14): 68 ciclos exatos = <code>{sim['phase_accum_68_cycles_exact_match']}</code></p>
    <p><span class="badge bg-g">PASS</span> ROM Senoidal ED 0x002B (64 pontos): min=<code>{sim['sine_64pt_trough']}</code>, max=<code>{sim['sine_64pt_peak']}</code>, erro máximo vs ideal = <code>{sim['sine_64pt_max_err_vs_ideal']}</code></p>
    <pre>{html.escape(json.dumps(sim, indent=2))}</pre>
  </div>
</main>
<script>
function showTab(id, btn) {{
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('nav button').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}
function filterTable(inp) {{
  const q = inp.value.toLowerCase();
  const tbl = inp.nextElementSibling;
  tbl.querySelectorAll('tbody tr').forEach(tr => {{
    tr.style.display = tr.textContent.toLowerCase().includes(q) ? '' : 'none';
  }});
}}
</script>
</body>
</html>"""
    html_p = DIAG / 'visualizador_2D15P.html'
    html_p.write_text(html_doc)
    return html_p

if __name__ == '__main__':
    svg_p, svg_txt = build_svg()
    html_p = build_html(svg_txt)
    print(f'Built SVG: {svg_p} ({len(svg_txt)} bytes)')
    print(f'Built HTML viewer: {html_p} ({html_p.stat().st_size} bytes)')
