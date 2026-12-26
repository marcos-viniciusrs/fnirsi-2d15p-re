# FNIRSI 2D15P — Engenharia Reversa Offline (FPGA, MCU e PCB)

Reconstrução estrutural, comportamental e física *offline* do instrumento **FNIRSI 2D15P** (osciloscópio digital de 2 canais 100 MHz / 500 MSa/s, gerador de sinais DDS 10 MHz e multímetro digital isolado), conduzida a partir do pacote oficial de firmware **`V2.7.0.7`** (`APP_2D15P_V2.7_260826.bin` + bitstream **`FPGA_2D15P_v0.7`** para **Anlogic `EG4S20BG256`**), versões anteriores (`V1.2.0.6`, `V2.0.0.7`, `V2.6.0.7`) e 35 fotografias 4K da placa principal **`2D15P_MAIN_V1.0`**.

> **Aviso de segurança e escopo:** Todo o trabalho deste repositório é estritamente **offline e analítico**. Os 12 insumos originais são preservados intactos (`checkpoints/originais.sha256`). Nenhum firmware ou bitstream modificado deve ser gravado no instrumento, e o projeto KiCad representa um levantamento parcial para investigação — **não utilize para fabricação ou soldagem sem validação elétrica prévia**.

---

## Navegação Rápida

- **Histórico de rodadas e checkpoints:** [`STATE.md`](STATE.md) · [`checkpoints/`](checkpoints/)
- **Relatórios técnicos consolidados:**
  - [`reports/revisao.md`](reports/revisao.md) — Auditoria SPI RX/TX, segunda etapa de posição temporal, divisor `B3` e limites dos modelos
  - [`reports/aquisicao_trigger.md`](reports/aquisicao_trigger.md) — Entradas ADC/DISRAM, divisor de base de tempo `L125`, comparador/histerese de trigger e correções físicas da PCB
  - [`reports/cobertura.md`](reports/cobertura.md) — Métricas de cobertura com denominadores conhecidos e tabelas do banco SQLite
  - [`reports/tabela_barramentos.md`](reports/tabela_barramentos.md) — Barramentos internos e externos reconstruídos (largura, direção e domínio de clock)
  - [`reports/registradores.csv`](reports/registradores.csv) — Mapa de registradores SPI MCU ↔ FPGA extraído por desmontagem ARM Thumb + emulação Unicorn
  - [`reports/pendencias_reavaliadas.md`](reports/pendencias_reavaliadas.md) e [`reports/evidencias.md`](reports/evidencias.md)
- **Visualizadores interativos (offline) e diagramas:**
  - [`diagrams/visualizador_2D15P.html`](diagrams/visualizador_2D15P.html) — Visualizador arquitetural navegável da FPGA e subsistemas
  - [`pcb_analysis/registro29/comparar.html`](pcb_analysis/registro29/comparar.html) — Comparador frente/verso registrado com sobreposição do projeto KiCad 10 (`R29`)
  - [`pcb_analysis/guia26/guia.html`](pcb_analysis/guia26/guia.html) — Guia fotográfico com zoom e pontos candidatos para medição de continuidade
  - [`diagrams/2D15P_arquitetura_hierarquica.svg`](diagrams/2D15P_arquitetura_hierarquica.svg) · [`diagrams/2D15P_blocks_dot.svg`](diagrams/2D15P_blocks_dot.svg)
- **Levantamento de PCB (KiCad 10.0.9 — Revisão R29):**
  - [`kicad/2D15P_R29/2D15P_R29.kicad_pro`](kicad/2D15P_R29/2D15P_R29.kicad_pro) · [`kicad/2D15P_R29/LEIA-ME.md`](kicad/2D15P_R29/LEIA-ME.md) (revisão histórica anterior preservada em [`kicad/FNIRSI_2D15P/`](kicad/FNIRSI_2D15P/))
- **Banco de dados, Netlists e RTL:**
  - [`database/fnirsi_2d15p.sqlite`](database/fnirsi_2d15p.sqlite) · [`netlists/fnirsi_2d15p_v07.yosys.json`](netlists/fnirsi_2d15p_v07.yosys.json) · [`verilog/`](verilog/)

---

## Estado Atual da Reconstrução

### 1. Cobertura Estrutural da FPGA (`Anlogic EG4S20BG256` — `v0.7`, ID `0x0A014C35`)

| Recurso / Camada | Coberto | Total Conhecido | Cobertura | Evidência Principal |
|---|---:|---:|---:|---|
| Frames CRAM (`CRC-16/BUYPASS`) | 1.259 | 1.259 | **100,00%** | `tools/fpga.py`, `tools/conferir.py` |
| Registros `ED` (`116` RAM + `2` PLL) | 118 | 118 | **100,00%** | `netlists/01_ed.json`, `tools/pll.py` |
| Bits CRAM em `1` dentro de tiles | 505.042 | 505.626 | **99,88%** | `architecture/tiles.csv` (`584` bits fora das janelas) |
| Usos intertile em redes alimentadas | 121.689 | 121.689 | **100,00%** | `tools/refine.py` |
| Seletores de entrada `E` (`L-slice`) | 414 | 414 | **100,00%** | `tools/carry_sim.py` (`GND`) |
| Flip-Flops mapeados em 10 domínios de clock | 12.006 | 12.006 | **100,00%** | `reconstruction/v07/clocks.csv` |
| Entradas `D` de FF com origem recuperada | 11.997 | 12.006 | **99,93%** | `reconstruction/v07/ff_open.csv` (`9` `MI` abertas) |
| Cadeias de carry (`L-slice` + `M-slice`) | 328 (3.540 LEs) | 3.540 LEs | **100,00%** | `reconstruction/v07/carry_chains.csv` |
| Blocos `EMB9K` e `EMB32K` ativos | 54 + 16 | 54 + 16 ativos | **100,00%** | `emb9_classified.csv`, `emb32.csv` (ordem física de pinos 32K aberta) |
| Canais de PLL ativos (`ED0101` + `ED0103`) | 9 | 9 | **100,00%** | `reconstruction/v07/pll.csv` |
| IOBs ativos (`93` usuário + `53` SDRAM interna) | 146 | 146 | **100,00%** | `reconstruction/v07/iobs.csv`, `eg4s20bg256_pinmap.csv` |
| Escritas SPI provadas por tabela-verdade | 68 endereços (459 FFs) | 73 escritas MCU | **93,15%** | `reconstruction/v07/spi_write_truth.csv` |
| Leituras SPI com expressão TX não nula | 53 endereços | 58 leituras MCU | **91,38%** | `reconstruction/v07/spi_tx_expressions.json` |

### 2. Subsistemas da FPGA Validados em Simulação (`iverilog` / LUT-level)

- **Escravo SPI0 & Banco de Registradores (`CLK7_SPI_SCLK` / `CLK2_SPI_STROBE`):** Protocolo SPI Modo 3 MSB-first. Avaliação exaustiva desde `SHIFT_Q` e `CMD_BITS` provou a captura exata de **68 endereços de escrita** (`459` FFs, incluindo palavra DDS de 31 bits em `0x10..0x13`, ponteiros modulares de 21 bits em `0x94..0x96` e `0x98..0x9A` e cinco pares de 11 bits em `80/81..A0/A1`) e a **segunda etapa de posição temporal** (`32` FFs que amostram `0x1A..0x1D` com saturação em magnitude `≥ 199` habilitada por `0x09[4]`, validada em `4.280` casos em `verilog/spi_bank.v`).
- **Gerador de Sinais DDS → DSP → DAC (`CLK5_DDS`, 62,5 MHz cen. Y1=25 MHz):** Acumulador de fase de 31 bits (`x5y11..x5y14`, regs `0x10..0x13`) → ROM senoidal `1024 × 9` (`ED 0x002B` em `x8y27.EMB3`, 8 bits úteis) → modelador de onda (`0x14` duty cycle, `0x16` forma/ativação) → multiplicador `MULT18` (`x16y13..15` × amplitude `0x15`) → 8 IOBs no Bank 0 (`A14..F16`) → matriz R-2R (`Z128..Z159`) e buffer `SGM8091` (`U113`). Simulado ciclo a ciclo com erro zero (`tools/sim_validate.py`).
- **Aquisição e Divisor de Base de Tempo (`CLK0_MAIN_SYS`):** `32` entradas paralelas vindas dos dois ADCs duplos de 8 bits (`U4`/`U5`) alimentam 4 grupos de FIFOs `MC1_DISRAM` (`16×8`). O contador de 20 bits `L125` controlado por `0x01[4:0]` gera o pulso de habilitação `x11y57.F7` com divisões exatas na sequência `1, 2, 4, 10, 20 ... 1.000.000` (avaliado em `32 × 1.048.576` estados via `tools/acquisition26.py`).
- **Comparador, Histerese e Evento de Trigger (`CLK3`):** `0x02[3]` seleciona entre dois barramentos de 8 bits, `0x05` define o limiar `T` e `0x02[5:4]` configura subida (`T` / `T-7`), descida (`T+8` / `T+1`) ou ambas as bordas, combinando-se em `x27y59.Q6` com a condição `0x01[4:0] ≥ 22 & ~0x02[7]`. Validado contra as LUTs originais em `524.288` transições e `1.792` ciclos (`verilog/trigger26.v`).
- **SDRAM Interna Empilhada (`EG_PHY_SDRAM_2M_32`):** Barramento interno de `32` bits de dados (`DQ`) + `20` linhas de endereço/controle + clock dedicado (`53` ligações internas nos extremos `x=0`/`x=40`), totalizando **64 Mbit (`2M × 32 bits`)** dedicados à captura profunda da FPGA, indexados por ponteiros modulares de 21 bits (`0x8C..0x9A`).
- **Divisor Auxiliar `B3` (`L019`):** Contador de 14 bits com `5.001` ciclos altos e `4.999` baixos (`÷ 10.000`, `1 kHz` para `CLK6 = 10 MHz`), conferido em `32.768` transições (`tools/audit_b3.py`).

### 3. Firmware MCU (`U3`) e Levantamento Físico da Placa (`2D15P_MAIN_V1.0`)

- **Pacote `.bin` e Fluxo de Atualização:** Container plano não criptografado com dois descritores de 44 bytes em `0x0000` (`APP` em `0x1000`, carregada em `VA 0x12000`) e `0x002C` (`FPGA` em `0x6C000`). A `APP` roda sobre ARM Cortex-M33 (FreeRTOS + FatFs + DMA2D) e contém a rotina de gravação de `"P:/Upgrade/FPGA.bin"` para a base `0x70000000` (`U6 = Winbond W25Q128JVSIQ` via `SFC`, condicionada ao handshake SPI `0x67/0x68`), além de um parser interno de comandos de calibração/medição (`*IDN?`, `CAL:...`, `MEAS:CH`).
- **Identificação de `U3` e Front-End:** As fotografias 4K mostram `U3` em encapsulamento **`LQFP-100`** (25 pinos/lado), compatível com a família **`Synwit SWM341VET7 / SWM34SVET6`** (`72` das `110` portas configuradas no mux possuem terminal externo na tabela de 100 pinos; os `38` sinais `SDR_*` não são expostos no `LQFP-100`). O front-end analógico sob `SH1` utiliza relés `HFD4/3-S`, SSR `KAQY214S`, estágio JFET/BJT (`MMBTH10` + `ADA4817-1`), multiplexadores `74HC4051` (controlados por `2× 74HC595`), amplificadores `LMH6703`, comparadores `TLV3501` e dois ADCs `LQFP-48` (`U4`/`U5`).
- **Projeto KiCad 10 (`R29`):** Registro simultâneo frente (`00569`) e verso (`00811`) com `RMS = 0,046 mm` nos 13 centros PTH dos conectores (`J1` JTAG, `J2` SWD, `J3` UART), `35` footprints sincronizados com esquema A2, `751` ilhas com redes individuais, `32` trechos parciais observados em foto, `377` candidatos a via e `DRC`/paridade zerados.

---

## Estrutura do Repositório

```text
├── AGENTS.md / PROMPT.md     # Diretrizes permanentes, regras de segurança e plano de engenharia reversa
├── STATE.md                  # Diário cumulativo de execução (Rodadas 01-A até 31-K10+)
├── input/                    # Pacotes ZIP originais preservados (Firmware V2.7.0.7 e análise prévia)
├── firmware/                 # Binário V2.7.0.7 descompactado, recorte MCU, README e CHANGELOG oficiais
├── bitstreams/               # Seção FPGA_2D15P_v0.7.bin extraída e tabela da ROM senoidal (seno.csv)
├── vendor/                   # Firmwares anteriores (V1.2, V2.0, V2.6), manual PDF, datasheet e headers SWM341_Lib
├── repositories/frames/      # 35 fotografias 4K originais (frente, verso e macros) da placa 2D15P_MAIN_V1.0
├── architecture/             # Geometria de tiles EG4S20, regras de roteamento e pinmap BG256 calibrado
├── reconstruction/           # Dados extraídos por rodada: v07/, v06/, led/, mcu/, diff/, raw/ e CSVs de ajuste
├── database/                 # Banco SQLite consolidado (fnirsi_2d15p.sqlite — 32 tabelas)
├── netlists/                 # Exportações estruturais (01_ed.json, Yosys JSON, GraphML e DOT)
├── verilog/                  # Modelos RTL verificados e testbenches (topo parcial, spi_bank, trigger26, b3, dds)
├── diagrams/                 # Visualizador HTML interativo e diagramas arquiteturais em SVG
├── pcb_analysis/             # Inventários CSV, imagens retificadas, guia fotográfico (guia26/) e comparador (registro29/)
├── kicad/                    # Projeto atual KiCad 10 (2D15P_R29/) e versão histórica KiCad 8 (FNIRSI_2D15P/)
├── reports/                  # Relatórios técnicos detalhados, tabelas de cobertura, barramentos e registradores
├── tools/                    # Scripts reprodutíveis em Python, Bash e Node.js
├── checkpoints/              # Hashes SHA-256 originais, manifesto de repositórios externos e snapshots por rodada
└── logs/                     # Logs completos de extração, simulação, DRC/ERC e verificação
```

---

## Como Reproduzir e Verificar Offline

Nenhum dos scripts abaixo acessa ou grava hardware externo.

### 1. Verificar integridade dos arquivos originais
```bash
sha256sum -c checkpoints/originais.sha256
python3 tools/conferir.py input/2D15P_Firmware_V2.7.0.7.zip
```
*(Nota: execute `conferir.py` em diretório temporário caso não deseje recriar `seno.csv` e `FPGA_2D15P_v0.7.bin` no diretório atual.)*

### 2. Reproduzir auditoria SPI, posição temporal, `B3`, testes RTL e sincronização SQLite/HTML
Requer `python3`, `bash` e `iverilog` (`Icarus Verilog`):
```bash
bash tools/review.sh
```
> **Atenção:** Os scripts legados `tools/integrate_db_exports.py` e `tools/update_integration_v2.py`/`v3.py` (Rodadas 15–20) geram versões históricas anteriores à auditoria. Utilize sempre `bash tools/review.sh` e `bash tools/review26.sh` para manter a revisão atualizada.

### 3. Reproduzir análise de aquisição, trigger e diagramas (Rodadas 26–28)
Requer `python3`, `iverilog`, `graphviz` (`dot`) e `poppler` (e `node` + `librsvg` caso deseje regerar `guia26`):
```bash
bash tools/review26.sh
```

### 4. Reconstruir e validar o projeto KiCad 10 (`R29`) e o comparador visual
Requer **KiCad 10** (`kicad-cli` e módulo Python `pcbnew`), `numpy`, `scipy`, `Pillow` e `chromium` (para o teste automatizado do visor):
```bash
bash tools/review29.sh --photos
python3 tools/testview29.py
```
> **Importante:** `tools/review29.sh` recria os arquivos gerados em `kicad/2D15P_R29/` e `pcb_analysis/registro29/`. Caso realize edições ou anotações manuais de bancada (como preenchimento de `pendencias.csv`), salve-as em uma cópia separada.

### 5. Repositórios públicos de referência e Tang Dynasty (opcionais, ignorados pelo Git)
Os clones externos utilizados durante a calibração das rotas `EG4S20` (`prjtang`, `pluribus`, `Anlogic_AL3-10_Analyzing`, `yosys`, `nextpnr`, `hal` e projetos de referência) estão documentados com URL e hash exato em [`checkpoints/repositories.json`](checkpoints/repositories.json) e [`logs/A-ref.log`](logs/A-ref.log) (auxiliados por `tools/corpus.sh` e `tools/fetch_td.py`). Eles são excluídos pelo `.gitignore` para manter o repositório enxuto.

---

## Limites Atuais e Próximos Passos

1. **Reconstrução Digital (FPGA & MCU):**
   - Seguir os três consumidores do evento de trigger `x27y59.Q6` até a lógica de parada e pré/pós-trigger na SDRAM interna.
   - Simular temporalmente a serialização `TX → MISO` (em especial a leitura de linha `0x5A/0x5B`) e rastrear os consumidores dos pares de 11 bits (`80/81..A0/A1`) e os 5 endereços SPI sem captura direta (`0x0C, 0x0D, 0x17, 0x97, 0x9B`).
   - Determinar a permutação física de pinos das `16` memórias `EMB32K` e a origem das `9` entradas `MI` listadas em `ff_open.csv`.
   - Mapear na `APP` o canal físico do parser SCPI (`*IDN?` / `MEAS:CH`) e as travas de software do gerador DDS e de profundidade de memória.
2. **Validação Física de Bancada (Placa Desligada / Leitura Passiva):**
   - Medir continuidade a partir de `J2` (`SWD`: `CLK`, `DIO`), `J3` (`UART`: `TX`, `RX`) até `U3`, e de `J1` (`JTAG`) até pontos intermediários acessíveis.
   - Identificar via leitura `SWD` (*read-only*) o modelo exato de `U3` (`SWM341VET7` vs `SWM34SVET6`) e verificar por continuidade em `U2` (`P38=CLK`, `P19=CS#`) quem controla a SDRAM externa `W9864G6KH-6`.
   - Fechar a correspondência física `U4/U5 ↔ CH1/CH2`, as saídas dos `74HC595` (`U101/U102` → relés e `74HC4051`) e a pinagem do conector FPC de 40 pinos do display (`J4`).
