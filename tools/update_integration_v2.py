#!/usr/bin/env python3
"""Round 19: Synchronize SQLite DB, Verilog, SVG/HTML viewer, coverage report, and systematic
8-column pendency re-evaluation report (Before vs. After 4K PCB photography)."""
import csv, json, sqlite3, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / 'database' / 'fnirsi_2d15p.sqlite'
OUT = ROOT / 'reconstruction' / 'v07'

PENDENCIES = [
    ('P01', 'Frequência do oscilador de referência Y1 (PLLs ED0101/ED0103)',
     'Aberta (cenários 25 vs 50 MHz; 25 MHz apenas inferido pelo DDS)',
     'Marcação laser "25.000 MHz" nítida + resistor série 22 Ω (220) indo direto para U1',
     'frame_00899.png (região entre U1 e U2)',
     'RESOLVIDA COMPLETAMENTE: Y1 = 25,000 MHz; frequências absolutas das 2 PLLs confirmadas (62,5 / 100 / 125 / 250 / 25 / 10 / 5 MHz).',
     'alta', 'Fixa todos os domínios de clock da FPGA e confirma taxa DDS = 62,5 MSPS e ADC/SDRAM = 125 MHz.'),
    ('P02', 'Propriedade e roteamento físico da SDRAM externa U2 (W9864G6KH-6)',
     'Inferida como MCU pelo bitstream negativo + 606 refs 0x80xxxxxx; sem prova visual de trilhas',
     'Pino 1 confirmado (topo-direito F) e feixe de trilhas de U2 indo diretamente para U3 (LQFP-100), não para U1',
     'frame_00899.png, frame_01659.png, frame_01817.png',
     'RESOLVIDA COMPLETAMENTE: U2 pertence ao MCU U3 (SWM341); FPGA U1 usa exclusivamente a SDRAM interna EG_PHY_SDRAM_2M_32.',
     'alta', 'Elimina definitivamente hipótese antiga de 2D15P_FPGA.svg (U1↔U2) e fecha a arquitetura de memória do aparelho.'),
    ('P03', 'Orientação física (esfera A1) e mapeamento de bancos do BGA U1 (EG4S20BG256)',
     'A1 provisória no vértice direito; bancos mapeados apenas por .adc externos',
     'Ponto laser + serigrafia A1 no vértice direito (F); DAC R-2R colado a A14..F16 (vértice inferior); U5 em Bank 0, U4 em Bank 3, FPC 40P em Bank 2/3',
     'frame_00569.png, frame_00860.png, frame_00899.png, frame_02439.png',
     'RESOLVIDA COMPLETAMENTE: Orientação -135° confirmada; todos os 4 bancos batem ao milímetro com o bitstream decodificado.',
     'alta', 'Valida fisicamente a atribuição U5=CH1 (Bank 0), U4=CH2 (Bank 3), DAC=A14..F16, SPI=C7/B6/D5 e TFT=Bank 2/3.'),
    ('P04', 'Arquitetura física do DAC DDS e saída BNC do gerador',
     '8 saídas digitais em Bank 0 identificadas no bitstream; circuito analógico pós-FPGA desconhecido',
     '8 trilhas de U1 entram direto na escada R-2R de 16 resistores SMD (Z128..Z159 + 472) -> buffer SGMICRO SGM8091 (8091 CJL01, 350 MHz) -> BNC J107',
     'frame_00899.png, frame_02388.png, frame_02435.png, frame_02439.png',
     'RESOLVIDA COMPLETAMENTE: DAC paralelo R-2R de 8 bits + op-amp SGM8091 -> BNC J107.',
     'alta', 'Fecha 100% da cadeia DDS desde o registrador SPI do MCU até o conector BNC físico.'),
    ('P05', 'Identificação do barramento CLK1_DISPLAY_IO (17 IN / 26 OUT) e conector do display',
     'Inferido como overlay de display; conector FPC principal de 40 pinos ausente do inventário original',
     'Conector FPC branco de 40 pinos (J_TFT_40P, passo 0,5 mm) logo acima de U1 com feixe paralelo saindo direto de U1 Bank 2/3; FPC menor de 6 pinos (J104) com boost SL6TA',
     'frame_00569.png (topo-centro, serigrafia 2D15P_MAIN_V1.0)',
     'RESOLVIDA PARCIALMENTE: Confirmada ligação direta U1 -> J_TFT_40P (TFT LCD) e passthrough PCLK (x0y59->x40y41); ordem bit a bit RGB continua aberta.',
     'alta', 'Confirma papel de CLK1_DISPLAY_IO e do buffer EMB9K 512x16 (SPI 0x5A/0x5B).'),
    ('P06', 'Identificação de U6 (SOIC-8), U101/U102 (TSSOP-16) e cristal Y2 do MCU',
     'Todos marcados como "?" no inventário original',
     'U6 = Winbond W25Q128JVSIQ (128 Mbit Flash); U101/U102 = 2x Nexperia 74HC595; Y2 = 12.000 MHz; headers SWD (3V3/DIO/GND/CLK) e UART (TX/RX/GND)',
     'frame_00899.png, frame_01659.png, frame_01670.png, frame_01707.png',
     'RESOLVIDA COMPLETAMENTE: Todos os periféricos digitais auxiliares do MCU identificados com marcação + datasheet.',
     'alta', 'Explica o controle dos relés/muxes do front-end via 2x 74HC595 (16 saídas) e documenta portas de depuração SWD/UART.'),
    ('P07', 'Interior da blindagem metálica SH1 (front-end analógico CH1/CH2)',
     'Totalmente oculto pela blindagem SH1 no inventário anterior',
     'Blindagem removida: 2 canais simétricos com Hongfa HFD4/3-S, Cosmo KAQY214S, rede 5x 3EM, ADI ADA4817-1 (1 GHz), Nexperia 74HC4051, RUNIC RS621/622, TI LMH6703 (1,2 GHz), TI TLV3501 (NXA, 4,5 ns)',
     'frame_00569.png, frame_02169..02320.png',
     'RESOLVIDA COMPLETAMENTE (nível de blocos e CIs): Toda a cadeia analógica CH1/CH2 reconstruída com marcações e datasheets.',
     'alta', 'Liga J108/J109 aos ADCs U5/U4 e explica o trigger/frequencímetro rápido via TLV3501.'),
    ('P08', 'Identificação exata da marcação dos ADCs U4/U5 e do MCU U3',
     'Inscrições apagadas; U4/U5 apenas estimados como ADC QFP-48',
     'Macros 4K confirmam que U3, U4 e U5 tiveram a marcação removida a laser de fábrica; U4/U5 têm pino 1 visível, entrada diferencial de LMH6703 e 16 trilhas com serpentina até U1',
     'frame_00860.png, frame_00899.png, frame_01659.png, frame_01842.png, frame_01848.png',
     'RESOLVIDA PARCIALMENTE: Função e pinagem (SWM341/34S para U3; ADC dual-8b eq. AD9288/MS9288 para U4/U5) confirmadas; part-number literal indisponível por lixamento a laser.',
     'alta', 'Elimina dúvida funcional; part-number exato de U4/U5 só por medição de consumo/pinagem ou decapping.'),
    ('P09', 'Rails de alimentação analógica e pontos de teste',
     'Test points sem função no inventário original',
     'Serigrafias +5V, -5V, +3V, REF, 5V, 3V3 visíveis + reguladores buck LDHNA (com 2R2) e boost SL6TA (com 4R7)',
     'frame_00569.png, frame_00899.png',
     'RESOLVIDA PARCIALMENTE: Rails principais mapeados e posicionados no KiCad; sub-redes internas de potência em camadas internas não visíveis.',
     'media', 'Permite reconstrução parcial do bloco de alimentação no esquemático KiCad.'),
    ('P10', 'Saída de calibração 1 kHz (contato lateral J105)',
     'Contato lateral sem ligação conhecida',
     'J105 posicionado na borda próxima ao Bank 3 de U1; pino B3 (x40y2.A0) dirigido pelo contador de 26 bits de CLK6_AUX_IO',
     'frame_00569.png, frame_00811.png + iobs.csv',
     'AUMENTO DE CONFIANÇA (hipótese forte): B3 (x40y2.A0) é o candidato direto à saída de compensação 1 kHz em J105.',
     'media', 'Requer continuidade elétrica entre J105 e B3/resistor série para confirmação 100%.'),
    ('P11', '9 entradas MI de FF sem fonte, 584 bits CRAM fora de tiles e ordem física de pinos EMB32K',
     'Lacunas internas do decodificador EG4S20 (sem licença TD válida)',
     'Não aplicável a fotografias de PCB (recursos estritamente internos ao silício EG4S20)',
     'N/A (limitação de EDA/silício)',
     'PERMANECE ABERTA (bloqueio de ferramenta/licença TD, sem impacto na arquitetura macro).',
     'alta', 'Exigiria fuzzing diferencial com licença TD ativa ou banco aberto completo de EG4S20.'),
]

def update_sqlite():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS pcb_components;
    DROP TABLE IF EXISTS pcb_vias;
    DROP TABLE IF EXISTS pendencies_review;
    CREATE TABLE pcb_components (
        ref TEXT PRIMARY KEY, identification TEXT, face TEXT, x_mm REAL, y_mm REAL,
        rot_deg REAL, footprint TEXT, pads INTEGER, evidence TEXT, notes TEXT
    );
    CREATE TABLE pcb_vias (
        via_id INTEGER PRIMARY KEY AUTOINCREMENT, x_mm REAL, y_mm REAL, fb_delta_mm REAL, status TEXT
    );
    CREATE TABLE pendencies_review (
        pend_id TEXT PRIMARY KEY, description TEXT, prior_state TEXT, photo_evidence TEXT,
        photo_ref TEXT, updated_result TEXT, confidence TEXT, impact TEXT
    );
    """)
    with open(ROOT / 'pcb_analysis' / 'Inventario_2D15P_v2.csv', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f, delimiter=';'):
            if r['Placa'] != 'Principal': continue
            cur.execute("INSERT OR REPLACE INTO pcb_components VALUES (?,?,?,?,?,?,?,?,?,?)", (
                r['Ref'], r['Identificacao'], r['Face'], float(r['X mm']), float(r['Y mm']),
                float(r['Rotacao graus']), r['Footprint'], int(r['Pads']), r['Evidencia'], r['Observacao']
            ))
    with open(ROOT / 'pcb_analysis' / 'overlays' / 'vias_matched.csv') as f:
        for r in csv.DictReader(f):
            cur.execute("INSERT INTO pcb_vias(x_mm,y_mm,fb_delta_mm,status) VALUES (?,?,?,?)",
                        (float(r['x_mm']), float(r['y_mm']), float(r['fb_delta_mm']), 'confirmed_F_B'))
    cur.executemany("INSERT INTO pendencies_review VALUES (?,?,?,?,?,?,?,?)", PENDENCIES)

    # Update unresolved_resources (mark PLL_REF_FREQ resolved, refine remaining!)
    cur.execute("DELETE FROM unresolved_resources WHERE category = 'PLL_REF_FREQ'")
    cur.execute("UPDATE evidence SET summary = summary || ' [CONFIRMADO 4K: Y1=25.000 MHz, U2->U3, U4=CH2, U5=CH1, SGM8091, J_TFT_40P]' WHERE topic = 'BG256 Pin Map'")
    cur.execute("""INSERT OR REPLACE INTO attempts VALUES
        ('16-PCB1','F','2026-12-25','done','Rectified 35 4K PCB frames (front RMS 0.74mm, mirrored back RMS 1.06mm) + glare-reduced mosaic.','Minor lens edge residual.'),
        ('17-PCB2','F','2026-12-25','done','Matched 1062 F<->B vias, built thin-line SVG overlays, identified 23+ new ICs (Y1 25MHz, Y2 12MHz, W25Q128, 74HC595, SGM8091, full SH1 front-end, 40P TFT FPC).','U3/U4/U5 markings laser-erased.'),
        ('18-KICAD','F','2026-12-25','done','Generated KiCad 8 project (pro, pcb, sch, netlist) with BGA256 orientation, confirmed traces & 250 matched vias.','Inner PCB layers hidden.'),
        ('19-SYNC','INT','2026-12-25','done','Synced SQLite DB, Verilog, hierarchical SVG/HTML viewer, coverage & before/after pendency report.','See final open items.')
    """)
    con.commit()
    counts = {t: cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ('pcb_components','pcb_vias','pendencies_review','unresolved_resources','attempts')}
    con.close()
    return counts

def write_pendencies_report():
    lines = [
        '# Reavaliação Sistemática das Pendências & Comparativo (Após Fotografias 4K da PCB)\n',
        '## 1. Tabela de Reavaliação das Pendências\n',
        '| ID | Pendência | Estado anterior | Nova evidência fotográfica | Arquivo / Região | Resultado atualizado | Confiança | Impacto nas demais etapas |',
        '|---|---|---|---|---|---|---|---|',
    ]
    for p in PENDENCIES:
        lines.append('| ' + ' | '.join(x.replace('|', '/') for x in p) + ' |')

    lines += [
        '\n## 2. Comparativo Objetivo: Estado Anterior (Rodada 15) vs. Estado Atual (Rodada 19)\n',
        '| Dimensão | Antes (Rodada 15) | Agora (Rodada 19 — Pós-Fotos 4K) | Ganho Concreto |',
        '|---|---|---|---|',
        '| Oscilador `Y1` / Clocks PLL | Cenário 25 vs 50 MHz | **Confirmado `25.000 MHz`** (+ 22 Ω série) | Frequências absolutas das 2 PLLs e 62,5 MSPS DDS 100% comprovados |',
        '| Posse da SDRAM `U2` (`W9864G6KH-6`) | Inferida como MCU por evidência negativa + FW | **Comprovada visualmente**: trilhas de `U2` vão direto a `U3` | Fecha arquitetura de memória (FPGA usa `EG_PHY_SDRAM_2M_32` interno) |',
        '| Orientação `U1` BGA-256 | A1 provisória | **A1 confirmada** (-135°); 4 bancos conferem com DAC/ADCs/TFT | Amarração física 1:1 entre `iobs.csv` e esferas da PCB |',
        '| Front-end analógico (`SH1`) | Oculto sob blindagem | **100% identificado**: `HFD4/3-S`, `KAQY214S`, `ADA4817-1`, `74HC4051`, `RS621/622`, `LMH6703`, `TLV3501` | Cadeia analógica CH1/CH2 completa no esquemático e KiCad |',
        '| Periféricos digitais (`U6`, `U101/102`, `Y2`, `U113`) | Desconhecidos (`?`) | **`W25Q128JVSIQ`**, **2× `74HC595`**, **`12.000 MHz`**, **`SGM8091`**, `SWD`/`UART`, **`J_TFT_40P`** | +23 novos componentes mapeados (`540 → 563` itens no inventário) |',
        '| Alinhamento PCB & KiCad | Sem fotos planificadas nem KiCad | Front RMS `0,74 mm`, Back espelhado RMS `1,06 mm`, **`1.062` vias F↔B**, projeto **KiCad 8** completo | Base geométrica comum (20 px/mm) + overlays vetoriais não-oclusivos |',
        '\n## 3. Lista Objetiva de Pendências Restantes (Apenas Bloqueios Físicos ou de EDA)\n',
        '1. **Ordem bit-a-bit de R/G/B/HSYNC/VSYNC/DE no barramento `CLK1_DISPLAY_IO` (`17 IN / 26 OUT`)**\n'
        '   - *O que falta*: Atribuição exata de cada pino físico de `J_TFT_40P` (40 pinos) e dos 17 pinos de entrada em Bank 1 (`x0y5..26`, `x5/7/9y0`) a `R[x]/G[x]/B[x]/DE/HS/VS`.\n'
        '   - *Por que permanece aberta*: Parte das trilhas sob `U1` e `U3` transita por camadas internas (`In1.Cu`/`In2.Cu`) ocultas em fotos de superfície; o datasheet do painel LCD específico não acompanha o firmware.\n'
        '   - *Abordagens tentadas*: Rastreamento completo do bitstream (4 estágios de delay + 6 EMB9K + `0x5A/0x5B` 512×16), alinhamento 4K de `J_TFT_40P` e identificação do passthrough `PCLK` (`x0y59 -> x40y41`).\n'
        '   - *O que resolveria*: **Teste de continuidade** entre os 40 pinos de `J_TFT_40P` e os pinos/vias de `U1` (ou captura lógica em `J_TFT_40P` exibindo cores puras R/G/B na tela).\n',
        '2. **Part-number literal dos ADCs `U4`/`U5` (QFP-48) e confirmação do sufixo exato de `U3` (SWM341 vs SWM34S)**\n'
        '   - *O que falta*: Código comercial exato gravado originalmente antes do lixamento a laser.\n'
        '   - *Por que permanece aberta*: As fotografias macro 4K (`frame_01659`, `frame_01842`, `frame_01848`) comprovam que a superfície foi removida a laser de fábrica.\n'
        '   - *Abordagens tentadas*: Emulação Cortex-M33 do firmware (mapa periférico SWM341/34S + 606 refs `0x80xxxxxx`), análise dos 2×8b paralelos com serpentina + `LMH6703` → 4 FIFOs DISRAM.\n'
        '   - *O que resolveria*: **Leitura de `DBGMCU_IDCODE` via header `J_SWD`** (`3V3/DIO/GND/CLK`, já localizado ao lado de `U3`) para `U3`; medição de pinos de alimentação/clock/referência (pinos 1–48) em `U4`/`U5` contra pinout AD9288/MS9288.\n',
        '3. **Valores ôhmicos/capacitivos exatos dos passivos 0402 não marcados (escada R-2R `Z128..Z159` e capacitores de compensação)**\n'
        '   - *O que falta*: Valores exatos de `R` e `2R` na escada `Z128..Z159` e dos capacitores cerâmicos sem serigrafia.\n'
        '   - *Por que permanece aberta*: Capacitores SMD 0402 não possuem marcação e os 16 resistores da matriz `Z128..Z159` têm corpo 0402/0201 sem texto legível mesmo em macro (`frame_02439.png`).\n'
        '   - *O que resolveria*: **Medição com multímetro/ponte LCR** fora ou em circuito na região `Z128..Z159` (entre `U1` e `J1` JTAG) e nos reguladores `LDHNA`/`SL6TA`.\n',
        '4. **Roteamento interno em camadas ocultas (`In1.Cu`/`In2.Cu`) de `U101/U102` (`74HC595`), `TLV3501` (`NXA`) e `J105` (1 kHz)**\n'
        '   - *O que falta*: Confirmação elétrica de quais saídas de `U101`/`U102` comandam cada `HFD4/3-S`, `KAQY214S` e `74HC4051`, se `TLV3501` alimenta `U1` ou `U3`, e se `J105` liga ao pino `B3` (`x40y2.A0`) de `U1`.\n'
        '   - *Por que permanece aberta*: As trilhas mergulham em vias cegas/internas logo após os pinos; o PCB tem no mínimo 4 camadas.\n'
        '   - *O que resolveria*: **Teste de continuidade** entre `J105` ↔ `B3`/`R` série, `TLV3501` pino de saída ↔ `U1`/`U3`, e `U101`/`U102` `Q0..Q7` ↔ pinos de controle de `U205/U206` (`74HC4051`) e bobinas `K201/K202`.\n',
        '5. **Lacunas estritamente internas do bitstream EG4S20 (9 entradas `MI` de FF, 584 bits CRAM fora de tiles, ordem física dos pinos dos 16 `EMB32K`)**\n'
        '   - *O que falta*: Códigos de mux raros ausentes do corpus de 34 projetos públicos e permutação de pinos `EMB32K`.\n'
        '   - *Por que permanece aberta*: As licenças públicas disponíveis do Tang Dynasty 4.6.4 estão vencidas, impedindo síntese diferencial (sem contornar licenças).\n'
        '   - *O que resolveria*: Licença legítima do Tang Dynasty IDE para gerar 2–3 bitstreams diferenciais pequenos de `EMB32K` e muxes `MI`.\n',
    ]
    p = ROOT / 'reports' / 'pendencias_reavaliadas.md'
    p.write_text('\n'.join(lines) + '\n')
    return p

def update_svg_and_html():
    # Patch SVG to reflect CONFIRMED Y1=25.000 MHz, U4=CH2, U5=CH1, SGM8091, J_TFT_40P, full front-end ICs!
    svg_p = ROOT / 'diagrams' / '2D15P_arquitetura_hierarquica.svg'
    txt = svg_p.read_text()
    replacements = [
        ('stroke="#64748b" stroke-width="2" stroke-dasharray="6 4"/>\n  <text x="46" y="794" class="t-box" fill="#64748b">Y1 · Oscilador Ref. (?)</text>\n  <text x="46" y="814" class="t-txt">Cenário 25 MHz (DDS 62,5 MHz)</text>\n  <text x="46" y="832" class="t-txt">Alimenta PLL ED0101 + ED0103</text>\n  <text x="46" y="848" class="t-note">Freq. exata não medida offline</text>',
         'stroke="#007667" stroke-width="2.2"/>\n  <text x="46" y="794" class="t-box" fill="#007667">Y1 · 25.000 MHz [4K OK]</text>\n  <text x="46" y="814" class="t-txt">Oscilador ativo + 22Ω -> U1</text>\n  <text x="46" y="832" class="t-txt">Alimenta PLL ED0101 + ED0103</text>\n  <text x="46" y="848" class="t-note">Y2 = 12.000 MHz (MCU U3)</text>'),
        ('U4 · ADC Dual-8b CH1', 'U5 · ADC Dual-8b CH1 (Bank0)'),
        ('U5 · ADC Dual-8b CH2', 'U4 · ADC Dual-8b CH2 (Bank3)'),
        ('Display TFT LCD (J104?)', 'Display TFT 40P (J_TFT_40P)'),
        ('Pinagem FPC J104 a confirmar', 'FPC 40P 0.5mm confirmado 4K'),
        ('Saída BNC gerador (J109?)', 'Buffer SGM8091 -> BNC J107'),
        ('Conectada ao MCU U3 (SWM341)', 'Trilhas 4K -> MCU U3 (SWM341)'),
        ('ARM Cortex-M33 (LQFP-100)', 'SWM341/34S + W25Q128 + 2xHC595'),
    ]
    for a, b in replacements:
        txt = txt.replace(a, b)
    svg_p.write_text(txt)

    # Also update HTML viewer with Tab 7 (4K PCB Alignment, New ICs, KiCad & Pendencies)!
    html_p = ROOT / 'diagrams' / 'visualizador_2D15P.html'
    ht = html_p.read_text()
    # Replace embedded SVG inside HTML
    import re
    ht = re.sub(r'<div class="svg-wrap">.*?</div>', f'<div class="svg-wrap">{txt}</div>', ht, count=1, flags=re.S)
    if 'id="t7"' not in ht:
        pend_trs = ''.join(
            f'<tr><td><b>{html.escape(p[0])}</b></td><td>{html.escape(p[1])}</td><td>{html.escape(p[2])}</td><td>{html.escape(p[4])}</td><td>{html.escape(p[5])}</td><td>{html.escape(p[6])}</td></tr>'
            for p in PENDENCIES
        )
        tab7_btn = '<button onclick="showTab(\'t7\', this)">7. PCB 4K, KiCad &amp; Pendências (11)</button>\n</nav>'
        tab7_div = f"""  <div id="t7" class="panel">
    <h2>Evidências Fotográficas 4K (35 frames), Alinhamento, KiCad 8 &amp; Reavaliação de Pendências</h2>
    <div class="kpi-grid">
      <div class="kpi"><b>0,74 mm</b><span>RMS retificação Front (15 pontos)</span></div>
      <div class="kpi"><b>1,06 mm</b><span>RMS Back espelhado (11 pontos)</span></div>
      <div class="kpi"><b>1.062</b><span>Vias F↔B confirmadas (≤1,25 mm)</span></div>
      <div class="kpi"><b>25,000 MHz</b><span>Y1 confirmado (Y2 = 12,000 MHz)</span></div>
      <div class="kpi"><b>563 itens</b><span>Inventário v2 (+23 novos CIs)</span></div>
      <div class="kpi"><b>KiCad 8</b><span>.kicad_pro / .pcb / .sch / .net</span></div>
    </div>
    <p>Arquivos geométricos: <code>pcb_analysis/rectified/pcb_front_rectified.png</code>, <code>pcb_front_mosaic.png</code>, <code>pcb_back_rectified_mirrored.png</code>, <code>pcb_analysis/overlays/front_traces_vias.svg</code> e projeto <code>kicad/FNIRSI_2D15P/</code>.</p>
    <table><thead><tr><th>ID</th><th>Pendência</th><th>Estado Anterior</th><th>Foto / Região</th><th>Resultado Atualizado</th><th>Conf.</th></tr></thead><tbody>{pend_trs}</tbody></table>
  </div>
</main>"""
        ht = ht.replace('</nav>', tab7_btn, 1).replace('</main>', tab7_div, 1)
    html_p.write_text(ht)
    return svg_p, html_p

if __name__ == '__main__':
    counts = update_sqlite()
    print('Updated SQLite DB:', counts)
    rp = write_pendencies_report()
    print('Wrote pendency re-evaluation report:', rp)
    sp, hp = update_svg_and_html()
    print('Updated SVG & HTML viewer:', sp, hp)
