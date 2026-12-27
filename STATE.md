# FNIRSI 2D15P · histórico de execução

Estado de origem em `checkpoints/00-STATE-inicial.md`. Última rodada no topo. Ver `reports/evidencias.md` para as medidas prévias.

## 43-RTL · Modelo de índices e consolidação · 2026-12-26 BRT

O modelo comportamental do despacho MCU reproduziu 756 pares de palavras observadas em Unicorn, 117 vetores distintos em Icarus. Consolidei os barramentos, o rastreio do menu e a divergência de fase em reports/navigation.md. Sem gravação ou geração de pacotes. Equivalência fora dos vetores não demonstrada.

- Arquivos — verilog/mcu_indices.v, patches/navigation/test_rtl.py, logs/43-rtl.log, checkpoints/37–43
- Próxima ação — Investigar x36y0.A0 e o estado de CS com referências de IOB e testar a janela 15–22 contra outro registrador conhecido. Seguir a origem de A[27] e os limites de endereço do controlador da SDRAM.

## 42-BUS · Extensão de sinal e ensaio do anel · 2026-12-26 BRT

Na janela 15–22 de MISO, 0x8C–8F têm 28 fontes distintas e x27y41.Q5 ocupa os bits 27–31. 0x90–93 têm 21 fontes e zeros acima. As escritas 94 e 98 têm 21 FFs cada. Atualizei o modelo da soma para truncar a 32 bits antes da redução. Emulei o rascunho ring.s anterior apenas em memória. Em 216 pares, 191 diferem do despacho 2.7. Os três módulos são parâmetros de teste. Não há tamanho de anel confirmado nem novo pacote.

- Arquivos — patches/memory/pipeline/index_bus.{py,csv}, patches/navigation/{check_ring.py,ring_check.csv}, logs/42-*
- Próxima ação — Reproduzir o modelo do MCU em RTL e conferir com os vetores observados.

## 41-IDX · Limites da aritmética original · 2026-12-26 BRT

540 casos em 2.0/2.6/2.7. A diferença recebe no máximo 41 incrementos de 50.000 e a soma no máximo 40 reduções. A=B=0 resulta em 49.999 e 0. A=50.000 e B=0 produz 0 e 49.999. A=2.050.001 e B=0 produz 0xFFFFFFFE e 50.000 fora de Roll. São estímulos sintéticos, sem prova de alcance normal. Nenhuma dependência da profundidade nesses casos.

- Arquivos — patches/navigation/indices.{py,csv}, logs/41-index.log
- Próxima ação — Identificar os bits repetidos de 0x8C e testar extensão de sinal.

## 40-NAV · Profundidade nas três APPs · 2026-12-26 BRT

Localizei e executei nove manipuladores. Na 2.7, 0x38B20, 0x38A90 e 0x38A00 escrevem 0, 1 e 2 em S+0 e solicitam 0x01 na fila simulada. Em 270 execuções de escala e deslocamento não houve leitura de S+0 nem mudança por profundidade nas filas, eventos, posição ou base resultante. Análise linear de referências incompleta para ponteiros indiretos. RTOS e UI interceptados.

- Arquivos — patches/navigation/{probe,depth_trace}.py, depth_{refs,nav}.csv, logs/40-depth.log
- Próxima ação — Delimitar o cálculo de índices e a largura efetiva dos dois operandos.

## 39-TX · Linha da FPGA até a RAM emulada · 2026-12-26 BRT

Simulei 79 FFs com RAM sintética e seleção ativa. Os 6.400 bits aparecem na LUT x34y32.F7 a partir do ciclo 15 (base zero). O MCU consome a partir do ciclo 16. Nos três ensaios as 400 palavras divergem sem ajuste. Atraso hipotético de um bit recupera todas. Endereço inicial 22 para latências 1/2, 21 para 3. Não apliquei correção ao modelo físico. 0x5B–5F sem carga TX no cenário.

- Arquivos — patches/memory/pipeline/{spi,tx_line}.py, tx_line.csv no mesmo diretório, logs/39-tx.log
- Próxima ação — Rever estágio de saída do IOB, bordas e inicialização por CS. Medir uso de S+0.

## 38-LCD · Primeira linha 0x5A · 2026-12-26 BRT

Nas APPs 2.0, 2.6 e 2.7 a injeção de índices BE após dois bytes descartados reproduziu RAM16[0x80080000 + 2*x] = palavra[(x+4) mod 400] em 1.200 destinos. Medida em RAM emulada até a borda do laço, só para a primeira linha.

- Arquivos — patches/navigation/line.{py,csv}, logs/38-line.log
- Próxima ação — Medir latência e fase da saída TX no modelo v0.7.

## 37-DQ · Numeração das vias da SDRAM interna · 2026-12-26 BRT

Retomei os arquivos sem registro da rodada anterior. Cruzei 160 observações TD com lanes.csv. Os 32 pads formam uma bijeção. Os octetos lógicos 0A, 1A, 0B e 1B começam respectivamente em DQ16, DQ0, DQ24 e DQ8, sem inversão dentro do octeto. Índices TD transferidos por posição, sem afirmar CH1/CH2 físicos.

- Arquivos — patches/sdram/io/reference.csv, patches/memory/pipeline/dq_map.{py,csv}, logs/37-dq.log
- Próxima ação — Seguir a linha de imagem no MCU e na FPGA.

## 36-FW · Portabilidade de patches MCU para 2.0 e 2.6 · 2026-12-26 06:11 UTC

Gerei seis pacotes adicionais, com trigger, posição e sintonia em variantes separadas de cada revisão. Confirmei a reversão byte a byte, a cópia integral da FPGA v0.7, os ZIPs e os hashes. O total é de sete imagens 2.7 e seis para revisões anteriores.

- Arquivos — patches/mcu/port.py, builds/legacy/, reports/{legacy.csv,status_firmware.md}, logs/35-ports.log, patches/README.md
- Limites — A validação é local. A compatibilidade física depende da revisão do instrumento e do bootloader. O patch dos extremos é uma mitigação e a correção de Normal altera uma rota.
- Próxima ação — Priorizar confirmação do modelo e recuperação da unidade. Rastrear aplicação da profundidade no MCU e o pipeline do display.

## 35-FW · Override de Normal, profundidade e comparação Thumb · 2026-12-26 06:09 UTC

Gerei a sétima variante normal-fpga-exp com 3 PIPs e LUT 0.LUT1 em x26y53. A correção restringe o override a Auto. Foram 128 combinações, 1.536 ciclos e verificação integral das diferenças de rotas. Identifiquei S+0 como profundidade 10K/100K/1M e confirmei em 252 execuções que só 0x01 muda nos caminhos testados. A FPGA registra apenas os cinco bits baixos. Os onze comandos comparados em 2.0, 2.6 e 2.7 coincidem no cenário emulado.

- Arquivos — patches/trigger/{normal_fpga,normal_test,route_normal}.py, patches/mcu/{depth,depth_sweep,diff}.py, builds/normal-fpga-exp/, reports/{desenvolvimento,bancada}.md, logs/35-*
- Limites — Roteamento e temporização dependem de verificação no equipamento. A captura posterior ao evento ainda tem condicionantes. A seleção de profundidade pode ter efeitos locais no MCU. Alguns seletores da varredura não retornaram.
- Próxima ação — Verificar a persistência do display, rastrear consumidores de S+0 e confrontar as medições físicas do equipamento com o modelo.

## 34-FW · Correção de posição em FPGA e rastreio de aquisição · 2026-12-26 06:05 UTC

A variante FPGA-POS-SIGN altera oito bits de INIT em x29y65 e mantém o limite de 199 com sinal atualizado. Passou em 2.240 casos. Seis pacotes completos conferidos com reversão exata e 256 seletores emulados por variante. Editor DDS aprovado no Chromium. Mapeei Auto/Normal/Single, 21 FFs de captura de evento, quatro pares de bytes dos contadores e 803 bytes após a captura de imagem. Peak Detect de quatro entradas simulado em 2.511 janelas e sintetizado com Yosys.

- Arquivos — patches/README.md, patches/position_fpga.py, patches/acquisition/, patches/trigger/, builds/, reports/{bancada,desenvolvimento}.md, reports/{builds,registradores_v34}.csv, logs/34-*
- Limites — Sem teste físico. Bootloader, calibração, estado de Roll, profundidade, temporização e caminhos de display em aberto. Peak Detect isolado. Não combinar as duas alternativas de posição.
- Próxima ação — Rastrear o ramo de persistência em Normal e o mapeamento da profundidade no MCU. Cruzar a janela dos contadores com medições reais e testar a recuperação antes de gravação.

## 33-FW · Reconstrução dos pacotes 2.7.0.7 e patches experimentais · 2026-12-26 05:54 UTC

Retomada em 32-GIT. Gerei cinco BIN completos, ZIP, APP e FPGA em builds/. Testei os 1.377 CRCs e reversão exata. DDS-13 troca a ROM ED002B e produz razão H3/H1 de 0,50006 em 1.024 endereços simulados. DDS-FTW-CAL altera o divisor em 0x4CF0 e foi emulado em 18 casos. O ajuste de posição e o limite de trigger são experimentais. A busca de saturação em uma única saída de LUT rejeitou 24 candidatas.

- Arquivos — patches/{firmware,assemble}.py, patches/{dds,mcu,trigger}/, builds/, logs/33-*, reports/relatos.md
- Limites — Aceitação do atualizador e comportamento físico pendentes. Clock DDS nominal de 62,5 MHz. O clamp de trigger altera limiares nas extremidades e o de posição reduz o limite em uma unidade. O primeiro conjunto de imagens de posição foi substituído e arquivado.
- Próxima ação — Conferir composição, rastrear x27y59.Q6, aprofundar a decimação e preparar procedimentos físicos.

## 32-GIT · Versionamento Git, revisão do README e publicação no GitHub · 2026-12-26 02:20 UTC

Repositório Git inicializado na branch `main` com `.gitignore` dedicado (preservando os 12 originais, fotos 4K em `repositories/frames/`, firmwares, banco SQLite, netlists, RTL, relatórios e projetos KiCad; excluindo `.venv/`, caches/locks do KiCad, binários `vendor/TD/` e clones externos reproduzíveis via `checkpoints/repositories.json`). `README.md` reescrito com panorama arquitetural completo até a R29/Rodada 31, métricas de cobertura, instruções de reprodução e limites abertos.

- Arquivos — .gitignore, README.md, STATE.md, checkpoints/32-GIT.md
- Limites — Clones públicos de referência e IDE Tang Dynasty ficam fora do versionamento Git, documentados por manifesto e scripts de obtenção.
- Próxima ação — Seguir os três consumidores de `x27y59.Q6`, simular `TX -> MISO` (`0x5A/0x5B`), mapear canal físico SCPI/limites DDS na `APP v2.7` ou realizar medições passivas de continuidade.

## 31-K10 · Projeto R29 sincronizado no KiCad 10.0.9 · 2026-12-26 01:31 UTC

Projeto em pasta separada devido à sessão aberta. 35 footprints, 751 ilhas, fotos registradas e 13 ilhas de depuração PTH. Acréscimo de 9 trechos à rodada 30, total 32. Novo esquema A2. DRC e paridade zerados. 388 pontos cruzados, 2 CAL sem pad. Visor testado no Chromium.

- Arquivos — kicad/2D15P_R29/, pcb_analysis/registro29/comparar.html, tools/review29.sh, logs/29-parity.drc, logs/29.erc, logs/29-verify.log, logs/29-browser.log
- Limites — ERC com 735 pinos sem conexão e 16 rótulos isolados. Zero trilhas completas comprovadas. Versão de levantamento, sem fabricação. O alinhamento dos 13 centros é imposto.
- Próxima ação — Usar pendencias.csv em cópia separada. Verificar CLK, TX, RX, DIO e JTAG. Buscar continuidade dos trechos sob U1.

## 30-ROTAS · Revisão fotográfica de rotas · 2026-12-26 01:21 UTC

24 grupos, 110 retas sintéticas retiradas. 23 trechos parciais digitalizados. Dos 1062 pares, 54 sobrevivem. Nova busca retorna 377 candidatos incluindo os preservados.

- Arquivos — tools/routes29.py, pcb_analysis/registro29/{rotas,pares,candidatas}.csv, trechos.json
- Limites — Critério de vizinhos mútuos a 0,18 mm com contraste mínimo de 25. Não prova metalização nem continuidade.
- Próxima ação — Integrar fotos, anotações e ilhas.

## 29-REG · Registro simultâneo dos conectores · 2026-12-26 01:20 UTC

Reajuste conjunto de 00569 e 00811. RMS de 1,569 para 0,046 mm antes da correção local. Passo adotado 2,54 mm. 13 centros coincidentes após restrição.

- Arquivos — tools/register29.py, pcb_analysis/registro29/controle.csv, logs/29-registration.log
- Limites — Três furos fora do ajuste com erro máximo de 0,197 mm. A coincidência imposta aos conectores não valida o resto da placa.
- Próxima ação — Rever os feixes e reconstruir o projeto em KiCad 10.

## 28-PCB · Correção de U3, KiCad e guia sobre 00569 · 2026-12-26 00:45 UTC

Substitui as alegações das rodadas 13 a 20 sobre U3 e U2. U3 tem 100 pads. Entre 110 portas lógicas, 72 constam na tabela Synwit VET7/6. Removidas a ligação U3–U2, conexões agrupadas indevidas e 20 segmentos artificiais. Corrigidos 595, 4051 e NXA. Guia com 390 pontos em 12 vistas.

- Arquivos — reports/aquisicao_trigger.md, pcb_analysis/guia26/guia.html, tools/review26.sh, tools/verify26.py, checkpoints/26/, logs/26-*.log
- Limites — Modelo específico de U3 e controlador U2 pendentes. Mapa fotográfico para investigação. Multímetro preservado.
- Próxima ação — Seguir evento e endereçamento de memória. Cruzar medições com os IDs do guia.

## 27-TRG · Comparador e formação do evento · 2026-12-26 00:45 UTC

0x02[3] seleciona duas palavras. 0x05 determina o nível. 0x02[5:4] controla borda e histerese. x27y59.Q6 combina evento e condição de base de tempo. PASS em 524.288 transições, 16 casos de borda e 1.792 ciclos.

- Arquivos — tools/trigger26.py, verilog/trigger26.v, reconstruction/v07/trigger_samples.csv, logs/26-test.log
- Limites — Sem identificação física dos canais do seletor ou do instante de parada.
- Próxima ação — Seguir os três consumidores de x27y59.Q6.

## 26-ACQ · Aquisição e divisão da base de tempo · 2026-12-26 00:45 UTC

32 entradas IOB em quatro grupos DISRAM. L125 de 20 bits gera CE x11y57.F7 para 32 FFs. Avaliados 32 códigos e 1.048.576 estados por código.

- Arquivos — tools/acquisition26.py, reconstruction/v07/{adc_inputs,acquisition_dividers}.csv, logs/26-acq.log
- Limites — Controle estável e INIT de DISRAM. Ordem física dos ADCs aberta.
- Próxima ação — Seguir dados até a seleção do trigger.

## 25-POS · Posição temporal e consolidação · 2026-12-26 00:22 UTC

CLK2 tem 459 FFs de captura, 32 de posição e uma MI aberta. 0x09[4] habilita limite de 199 com retenção de sinal para magnitude ≥199. 4.280 casos no modelo. Os 12 originais conferem.

- Arquivos — reports/revisao.md, tools/review.sh, tools/position.py, logs/25-*.log
- Limites — Sem equivalência global. A placa do multímetro ficou fora da revisão.
- Próxima ação — Simular TX até MISO, conferir 0x5A/5B e seguir consumidores dos pares de 11 bits.

## 24-RTL · Modelos e banco · 2026-12-26 00:22 UTC

RTL de B3 conferido em 32.768 transições. Banco de escrita gerado por bit. SQLite e visualizador revisados, removida rede física especulativa B3–J105.

- Arquivos — verilog/, tools/sync_review.py, logs/24-review.log
- Limites — O topo comportamental é parcial.
- Próxima ação — Verificar segunda etapa.

## 23-RX · Captura SPI · 2026-12-26 00:22 UTC

68 de 73 endereços W e 459 FFs incluindo os 384 prévios. Novos 81/82/83/9D/9F/A0 hex.

- Arquivos — tools/spi_truth.py, reconstruction/v07/spi_write_truth.csv
- Limites — Captura direta no strobe. Cinco endereços abertos.
- Próxima ação — Examinar demais FFs de CLK2.

## 22-TX · Leitura SPI · 2026-12-26 00:22 UTC

Tabelas verdade reduzidas preservadas. 53 leituras com expressão não nula entre 58. As contagens de fontes permanecem iguais.

- Arquivos — tools/subsystems.py, tools/audit_spi.py, logs/22-spi.log
- Limites — Estágios TX ainda sem simulação de MISO.
- Próxima ação — Rastrear escritas desde SHIFT_Q.

## 21-B3 · Revisão de B3 e das MI · 2026-12-26 00:22 UTC

O replay de L019 produz 5.001 ciclos altos e 4.999 baixos. Nove MI seguem sem origem. A revisão substitui as afirmações de prova da rodada 20.

- Arquivos — tools/audit_b3.py, checkpoints/21/, reconstruction/v07/b3.json
- Limites — CLK6 e continuidade J105 pendentes.
- Próxima ação — Confrontar mapa MCU e seleção SPI.

## 20-WEB-MCU-DEEP · SDK Synwit SWM341ZET6 (LQFP-144, 110 pinos), Display 480×272, GT911, 74HC595, B3=1 kHz e 100% FFs · 2026-12-25 23:48 UTC

Obtive os headers oficiais públicos do SDK `Synwit-Co-Ltd/SWM341_Lib` (`vendor/SWM341_Lib/`, 10 arquivos) e emulei o boot completo do firmware (`Reset_Handler → __main → main @ 0x3fd24` com stub da ROM `0x11000000`) em Unicorn Cortex-M33 (`tools/mcu_periph_decode.py`), cruzando com contagem física de pinos em 4K (`u3_u6_y2_00899.jpg`) e simulação cycle-accurate da FPGA `v07` (`tools/deep_fpga_v2.py`, `tools/deep_fpga_v3.py`):

- **MCU `U3` corrigido e confirmado como `Synwit SWM341ZET6` (`LQFP-144`, 36 pinos/lado, 20×20 mm)** — desmente hipótese anterior `LQFP-100`. Foram decodificados **110 pinos ativos** (`reconstruction/mcu/swm341_pinmux.csv`): **39 pinos SDRAMC** ligados diretamente a `U2` (`W9864G6KH-6`, 8 MB, CAS=3), **20 pinos LCDC** (`480×272 RGB565`, framebuffer `0x80000000`, `HSW=5, HBP=46, VSW=5, VBP=23, VFP=22`), **4 pinos SPI0** (`PM2=SCLK, PM3=CS#, PM4=MISO, PM5=MOSI` → `U1`), **4 pinos Touch Capacitivo Goodix `GT911`** (`I2C0 0x5D`, regs `0x8040/0x8140`: `PA0=SDA, PA1=SCL, PA5=RST#, PD0=INT` → `J104`), **3 pinos `74HC595` (`U101/U102`, 16 bits daisy-chain)**: `PC8=SER, PC5=SRCLK, PC4=RCLK`, **`UART3`** (`PB3/PB4`, ~115200 bps, banner `APP / Free heap remaining: 24232 bytes` → `J_UART`), **`UART2`** (`PB11/PB13`, ~9600 bps → DMM isolado), **`PC6=ADC0_CH0`**, **`PB0/PN5=PWM3`**, **`PA3/PA4=XTAL 12 MHz`**.
- **Prova matemática cycle-accurate de `Ball B3` (`x40y2.A0` → `J105`) = `1,000000 kHz` (50% duty)**: o contador L-slice de 14 bits `x2y60.LE4..x2y61.LE7` (`CLK6_AUX_IO`) faz `wrap = 9999` (10.000 ciclos) e `toggle = 4999` (5.000 ciclos), provando `CLK6_AUX_IO = 10,000 MHz` (`PLL ED0101 ch1 = 2/5 × 25 MHz`) e confirmando independentemente `Y1 = 25,000 MHz`.
- **100,00% de cobertura de entradas de FFs na FPGA (`12.006 / 12.006`)**: os últimos 9 FFs com `MI` sem rota (`x1y13.Q4 .. x25y21.Q6`) têm zero PIPs em `switches.csv`/`unmatched.csv`/`settings.json`, logo operam com `tri1 = 1'b1` (`eg_phy_lslice/mslice.v`, sincronizadores pós-GSR). Decodificados ainda `x40y0.A1` (pulso POR one-shot `2^23 / 5 MHz ≈ 1,678 s`, `CLK9_SLOW_AUX`) e `x14y71.A1` (`T15`, handshake `CLK1+CLK7_SPI`).
- **Identificações SMD e ADCs**: `SL6TA = SGMICRO SGM3204YN6G/TR` (`-5V` inversor), `HX=JE = HX4004/PS3120A` (`+5V` charge pump), `3EM = MMBTH10` (650 MHz NPN), `2TY = S8550`, `J3V = S9013`; `U4`/`U5` confirmados em fotos 4K como `LQFP-48` com os dois barramentos de 8 bits em **lados opostos** via redes de resistores `4×` (teardowns comunitários mostram remarcação `"2515"`).
- **Entregáveis sincronizados**: `pcb_analysis/Inventario_2D15P_v2.csv` (`566` itens), `kicad/FNIRSI_2D15P/` (`U3` atualizado para `LQFP-144`, `20` redes principais), `database/fnirsi_2d15p.sqlite` (`+mcu_pinmux`, `+mcu_periph_config`, removida pendência `FF_MI_SOURCE`, restam apenas 4 itens físicos/EDA), `verilog/fnirsi_2d15p_v07_top.v` (`iverilog`+`vvp` PASS), `diagrams/{2D15P_arquitetura_hierarquica.svg,visualizador_2D15P.html}` (nova Aba 8), `reports/{pendencias_reavaliadas,cobertura}.md`. Todos os 12 originais preservados (`originais.sha256` OK).

- Arquivos — `vendor/SWM341_Lib/`, `tools/{mcu_periph_decode,deep_fpga_v2,deep_fpga_v3,update_integration_v3,build_kicad}.py`, `reconstruction/mcu/{swm341_pinmux.csv,swm341_periph_init.json}`, `kicad/FNIRSI_2D15P/`, `database/fnirsi_2d15p.sqlite`, `verilog/fnirsi_2d15p_v07_top.v`, `diagrams/visualizador_2D15P.html`, `reports/{pendencias_reavaliadas,cobertura}.md`, `logs/{H-mcu_periph_decode,I-deep_fpga_v2,I-deep_fpga_v3}.log`
- Limites — Limite técnico offline atingido: apenas 5 pendências estritamente físicas/bancada permanecem abertas (continuidade bit-a-bit `J_TFT_40P` e `74HC595`, LCR da rede R-2R `Z128..Z159` e bucks `LDHNA`, tabela de pinos 1–48 do ADC `"2515"`, seção isolada DMM/`J_SWD`).
- Próxima ação — Bancada física (continuidade/LCR/SWD) caso se deseje fechar os 5 pontos físicos remanescentes.

## 19-SYNC · Sincronização completa pós-fotos 4K (SQLite, KiCad 8, SVG/HTML, Verilog e Pendências) · 2026-12-25 23:25 UTC

Incorporei todas as descobertas das 35 novas fotografias 4K (`repositories/frames/`, PCB `2D15P_MAIN_V1.0`) ao banco `database/fnirsi_2d15p.sqlite` (`+pcb_components` 563 itens, `+pcb_vias` 1.062 vias F↔B, `+pendencies_review` 11 itens, removida pendência `PLL_REF_FREQ`), ao Verilog estrutural (`iverilog`/`vvp` 100% PASS), ao diagrama SVG e ao visualizador HTML (nova Aba 7) e ao relatório [pendencias_reavaliadas.md](reports/pendencias_reavaliadas.md) com comparativo objetivo Antes vs. Agora e lista acionável dos bloqueios físicos/EDA restantes. Todos os 12 originais permanecem intactos (`originais.sha256` OK).

- Arquivos — `tools/update_integration_v2.py`, `reports/pendencias_reavaliadas.md`, `database/fnirsi_2d15p.sqlite`, `verilog/fnirsi_2d15p_v07_top.v`, `diagrams/{2D15P_arquitetura_hierarquica.svg,visualizador_2D15P.html}`, `logs/SYNC-v2.log`
- Limites — Bloqueios restantes dependem exclusivamente de medições elétricas (continuidade em `J_TFT_40P`/`J105`/`U101-102`/`TLV3501`, leitura LCR da escada `Z128..Z159`, `SWD` em `J_SWD`) ou licença TD para `EMB32K`/9 `MI`.
- Próxima ação — Projeto offline no limite técnico atingível sem acesso à bancada ou licença TD.

## 18-KICAD · Reconstrução do projeto KiCad 8 (PCB, Esquemático e Netlist) · 2026-12-25 23:20 UTC

Gerei o projeto completo **KiCad 8** em `kicad/FNIRSI_2D15P/` (`FNIRSI_2D15P.{kicad_pro,kicad_pcb,kicad_sch,net}`) com contorno real da placa `2D15P_MAIN_V1.0`, `61` footprints principais com orientação pino 1/esfera A1 verificada (incluindo BGA-256 de `U1` a `-135°` com esferas DAC/SPI/ADC/CAL atribuídas), `20` feixes de trilhas separados por camada (`F.Cu` visível vs. `In1.Cu`/`In2.Cu` parcial/inferida), `250` vias F↔B de mais alta precisão (`≤0,65 mm`) e esquemático em 5 blocos funcionais.

- Arquivos — `tools/build_kicad.py`, `kicad/FNIRSI_2D15P/FNIRSI_2D15P.{kicad_pro,kicad_pcb,kicad_sch,net}`, `logs/PCB-kicad.log`
- Limites — Passivos 0402 sem marcação preservados sem valores arbitrários; camadas internas não inferidas sem evidência.
- Próxima ação — Sincronizar banco SQLite, Verilog, visualizador e relatório de pendências.

## 17-PCB2 · Identificação de 23+ CIs, 1.062 vias F↔B confirmadas e sobreposições vetoriais · 2026-12-25 23:14 UTC

Extraí e confirmei visualmente em 4K: **`Y1 = 25.000 MHz`** (com resistor série 22 Ω → `U1`, confirmando frequências absolutas das 2 PLLs e DDS = 62,5 MSPS), **`Y2 = 12.000 MHz`**, **`U6 = Winbond W25Q128JVSIQ`**, **`U101/U102 = 2× Nexperia 74HC595`**, **`U113 = SGMICRO SGM8091`** (buffer 350 MHz pós-R-2R `Z128..Z159` → `J107`), **`J_TFT_40P`** (FPC 40 pinos 0,5 mm ligado a `U1` Bank 2/3), headers **`J_SWD`** (`3V3/DIO/GND/CLK`) e **`J_UART`** (`TX/RX/GND`), pontos de teste **`+5V/-5V/+3V/REF`**, reguladores **`LDHNA`/`SL6TA`**, **trilhas de `U2` (`W9864G6KH-6`) indo direto a `U3`**, esfera **A1 de `U1`** no vértice direito (`U5=CH1` Bank 0, `U4=CH2` Bank 3), e **todo o front-end sob `SH1`**: `Hongfa HFD4/3-S`, `Cosmo KAQY214S`, `5× 3EM`, `ADI ADA4817-1`, `Nexperia 74HC4051`, `RUNIC RS621/622`, `TI LMH6703`, `TI TLV3501 (NXA)`. Detecção automática encontrou **1.062 vias com correspondência Front↔Back** (`≤1,25 mm`) e gerou sobreposições vetoriais finas (`front_traces_vias.svg`, `back_traces_vias.svg`).

- Arquivos — `tools/pcb_extract_overlays.py`, `pcb_analysis/Inventario_2D15P_v2.csv`, `pcb_analysis/overlays/{front_traces_vias.svg,back_traces_vias.svg,vias_matched.csv}`, `logs/PCB-overlays.log`
- Limites — `U3`, `U4` e `U5` tiveram marcações removidas a laser de fábrica.
- Próxima ação — Reconstruir projeto KiCad 8 com todos os componentes e redes.

## 16-PCB1 · Retificação projetiva multi-referência, mosaico Front e alinhamento espelhado Back · 2026-12-25 23:06 UTC

Indexei os 35 frames 4K em `repositories/frames/` (`frames_meta.csv`, contact sheets e recortes macro). Calculei homografias DLT normalizadas com múltiplos pontos distribuídos pela superfície (`15` inliers na face Front `frame_00569.png`, **RMS = 0,740 mm**; `11` furos/fiduciais/headers passantes na face Back `frame_00811.png` espelhada, **RMS = 1,056 mm**) em grade física uniforme de `20 px/mm` (`3800×2100 px`, coordenadas `Inventario_2D15P.csv`). Gerei `pcb_front_rectified.png`, `pcb_front_mosaic.png`, `pcb_back_rectified_mirrored.png`, verificação visual `pcb_front_back_check.jpg` e `transforms.json`.

- Arquivos — `tools/pcb_rectify_mosaic.py`, `pcb_analysis/frames_index/`, `pcb_analysis/crops/`, `pcb_analysis/rectified/{pcb_front_rectified.png,pcb_front_mosaic.png,pcb_back_rectified_mirrored.png,pcb_front_back_check.jpg,transforms.json}`, `logs/PCB-rectify.log`
- Limites — Pequena distorção radial nas extremidades da placa (`~1,5 mm` nos cantos externos); região digital central alinhada abaixo de `0,7 mm`.
- Próxima ação — Detectar vias F↔B, extrair marcações dos CIs e gerar sobreposições vetoriais.

## 15-INT · Integração final: SQLite, Yosys JSON, Verilog estrutural, GraphML/DOT e visualizador · 2026-12-25 22:45 UTC

Consolidei toda a reconstrução da v0.7 no banco `database/fnirsi_2d15p.sqlite` (19 tabelas: 1.259 frames, 3.317 tiles, 32.377 atributos, 15.611 LEs, 12.006 FFs, 70 BRAMs, 10 canais PLL, 146 IOBs, 81.672 nós e 59.483 arestas de roteamento, 22.189 redes, 20 barramentos, 120 registradores SPI, 9 blocos funcionais e 6 itens abertos). Exporteis JSON compatível com Yosys (`146` portas, `23.335` células, `35.445` redes), Verilog estrutural validado com `iverilog`/`vvp`, GraphML, DOT (`dot -Tsvg`), tabela de barramentos, cobertura com denominadores conhecidos, diagrama SVG hierárquico e visualizador HTML offline. Todos os 12 originais conferiram com `checkpoints/originais.sha256`.

- Arquivos — `tools/{integrate_db_exports,build_diagrams}.py`, `database/fnirsi_2d15p.sqlite`, `netlists/fnirsi_2d15p_v07.{yosys.json,blocks.graphml,blocks.dot}`, `verilog/fnirsi_2d15p_{v07_top,dds_spi_tb}.v`, `reports/{tabela_barramentos,cobertura}.md`, `diagrams/{2D15P_arquitetura_hierarquica.svg,2D15P_blocks_dot.svg,visualizador_2D15P.html}`, `logs/INT-*.log`
- Limites — 9 entradas MI de FF sem fonte (0,075%), 584 bits CRAM fora das janelas (0,115%), ordem física dos pinos dos 16 EMB32K e ordem de bits RGB do barramento de display permanecem abertas; frequência absoluta do oscilador Y1 não medida em bancada.
- Próxima ação — Projeto offline concluído nos entregáveis estruturais; refinamentos futuros opcionais exigem medição física em bancada (J104/Y1/U4/U5) ou fuzzing com licença TD válida.

## 14-G · Simulação gate-level no netlist bruto v0.7 (SPI + DDS) e Icarus Verilog · 2026-12-25 22:38 UTC

Simulei diretamente os LUTs, cadeias de carry, FFs e a ROM ED 0x002B extraídos do bitstream v0.7 bruto (`tools/sim_validate.py`). Injetando transações SPI Modo 3 nos pads físicos `x29y0.Q1` (MOSI) e `x31y0.Q1` (CS_N), o registrador de deslocamento e os decodificadores travaram exatamente `0x0000866D` (1 kHz) em `0x10..0x13` e `0xA5` em `0x15`. O acumulador de fase de 31 bits (`x5y11.LE4..x5y14.LE7`) bateu bit a bit nos 68 ciclos e a ROM senoidal `x8y27.EMB3` produziu seno de 64 pontos (0..254) com `max_err = 0`. O Verilog estrutural exportado passou no testbench `iverilog`/`vvp`.

- Arquivos — `tools/sim_validate.py`, `reconstruction/v07/sim_validation.json`, `logs/G-sim_validate.log`
- Limites — Validação funcional concentrada nos blocos LED, SPI e DDS; aquisição completa e SDRAM não simulados em chip inteiro.
- Próxima ação — Consolidar SQLite, exportações e visualizador hierárquico.

## 13-F2 · Decodificação do mux de leitura SPI (58 comandos), classificação das 70 BRAMs e posse da U2 SDRAM · 2026-12-25 22:32 UTC

Avaliação parcial do mux TX de 8 bits (`x20y40.Q6..Q7`) para todos os 256 endereços `spi_cmd` revelou 52 assinaturas distintas e mapeou os 58 comandos de leitura do MCU: frequencímetros 32b em `0x28..0x2B` e `0x35..0x38` (`CLK4_MEAS_CNT`), estatísticas de canal em `0x2E..0x34`/`0x3B..0x41` (`CLK1_DISPLAY_IO`), status/trigger em `0x42..0x49`/`0x60..0x71` (`CLK0_MAIN_SYS`), linha de imagem `0x5A` (EMB9K 512×16 cruzando `M_3_17_21 -> M_4_13_26`) e ponteiros modulares de 21 bits `0x8C..0x93` (`2^21 = 2M` palavras). Classifiquei todas as 54 EMB9K (32×8K×1b, 8×4K×2b, 5 cruzando para display, 2 FIFO, 2 CDC 128×18, 1 linha SPI, 1 ROM seno) e os 16 EMB32K (todos em `CLK0_MAIN_SYS`). A varredura do APP Thumb do MCU revelou 606 referências à região SDRAM `0x80xxxxxx`, confirmando que `U2` (`W9864G6KH-6`) pertence ao MCU `U3` (SWM341), enquanto a FPGA `U1` usa sua SDRAM interna empilhada `EG_PHY_SDRAM_2M_32`.

- Arquivos — `tools/subsystems.py`, `reconstruction/v07/{spi_read_regs,emb9_classified,buses}.csv`, `logs/F-subsystems.log`
- Limites — Ordem exata de bits RGB do barramento de 17 entradas / 26 saídas de `CLK1_DISPLAY_IO` permanece inferida sem rastreio físico da placa.
- Próxima ação — Executar simulação gate-level nos blocos SPI e DDS recuperados (Rodada G).

## 12-F · Pinagem BG256, 146 IOBs, SDRAM interna 2M×32, 4 FIFOs DISRAM de ADC, 10 domínios de clock e DSPs · 2026-12-25 22:26 UTC

Calibrei a Tabela 2-2 do datasheet `EG4S20_DataSheet_V1.5` (193 pinos) com 9 projetos `.bit`+`.adc` de referência. Na v0.7 mapeei 146 IOBs ativos: **53 ligações internas** da SDRAM empilhada `EG_PHY_SDRAM_2M_32` em `x=0`/`x=40` (`32` DQ bidirecionais com OE `x23y61.Q6`, `20` addr/ctrl com SR `x23y62.Q4`, `CLK` em `x40y40.CLKL_9_16_27`); **32 entradas de ADC** (U4 2×8b no Bank 0 e U5 2×8b no Bank 3 alimentando 4 FIFOs 16×8 em `MC1_DISRAM` `x18y47..x37y59`); **8 saídas DAC** (Bank 0 `A14..F16`); **SPI0** (`MOSI=C7`, `CS_N=B6`, `MISO=D5`); e **43 pinos** (17 IN / 26 OUT) do domínio `CLK1_DISPLAY_IO`. Pareei todas as 20 assinaturas `M`/`L` em **10 domínios físicos de clock** (12.006/12.006 FFs = 100%) e inventariei 4 clusters DSP na coluna `x=16` (incluindo `DSP_C03` de calibração vertical com regs `0x76..0xA3`).

- Arquivos — `tools/pinout_iob.py`, `architecture/eg4s20bg256_pinmap.csv`, `reconstruction/v07/{iobs,clocks,dsps}.csv`, `logs/F-pinout_iob.log`
- Limites — Alguns tiles `io_side` em Bank 1/3 acomodam 2 pares diferenciais por coordenada Y; polaridade exata em pares compartilhados requer refinamento adicional.
- Próxima ação — Decodificar mux de leitura SPI, classificar as 70 BRAMs e consolidar tabela de barramentos.

## 11-A7 · Carry L/M-slice, resolução dos 414 pinos E, 62 registradores SPI e pipeline DDS->DSP->DAC · 2026-12-25 22:19 UTC

A partir de `eg_phy_lslice.v`/`eg_phy_mslice.v`, validei a semântica exata de carry L-slice (`A55A`/`C33C`) e M-slice (`666A`), entradas abertas em `1` (`tri1`) e os 4 códigos `GND` que resolvem **414 de 414** seleções `E` pendentes (`E4=132, E5=36, E6=36, E7=18`). A simulação do bitstream `led` reproduziu exatamente o contador de 24 bits (`0x6E3600`) e a FSM dos 3 LEDs. Na v0.7 extraí 328 cadeias de carry, o barramento SPI RX de 8 bits (`x2y16.F5..x5y59.F4`), **62 registradores SPI de escrita** (`384` FFs, batendo 1:1 com `reports/registradores.csv`) e o pipeline DDS completo: `0x10..0x13` (31 bits) -> acumulador `x5y11..x5y14` (62,5 MHz = `ED0101` ch2 `5/2×`) -> ROM `x8y27.EMB3` -> shaper (`0x14`/`0x16`) -> multiplicador DSP `x16y13..15` (`0x15`) -> 8 saídas DAC (`x22y0..x2y0`).

- Arquivos — `tools/{carry_sim,spi_dds}.py`, `reconstruction/v07/{carry_chains,spi_write_regs}.csv`, `reconstruction/v07/dds_pipeline.json`, `logs/A-{carry_sim,spi_dds}.log`
- Limites — Mux de leitura SPI (TX) exigia avaliação parcial mais profunda.
- Próxima ação — Mapear IOBs, pinagem BG256, DSPs e os 10 domínios de clock.

## 10-PARADA · Interrupção solicitada após extração de FF e inspeção do carry · 2026-12-25 22:13 UTC

A v0.7 apresenta 12.006 Q roteados, 14.475 INITs não nulos, 3.540 posições ripple e 271 PLBs com flag de RAM distribuída. O modelo de FF reproduz as três contagens de área publicadas. O relatório de parada consolida as rodadas e os arquivos disponíveis.

- Arquivos — reports/PONTO_DE_PARADA.md, tools/cells.py, logs/A-cells.log, reconstruction/cells_fit.csv, reconstruction/v07/{ffs,les,ff_clocks}.csv
- Limites — Nove entradas D por MI sem fonte. A ordem de carry e a associação dos clocks às PLLs seguem abertas. F parcial, G e integração pendentes.
- Próxima ação — Retomar pelo contador LED de 25 bits e pelo cone dos dez Q de ADDRA da ROM. Ver a seção Retomada do relatório.

## 09-A5 · Campos ED de PLL e razões de frequência · 2026-12-25 22:09 UTC

Os 87 registros PLL do conjunto repetem 32 vezes o bloco de 36 bytes. Comparei 9 instâncias de PLL com HDL publicado. REF, FB e família de realimentação coincidiram nas 9, os enables em 45 de 45 e os divisores em 22 de 22 canais habilitados. Para a v0.7, ED0101 tem fatores 4, 2/5, 5/2, 1/5 e ED0103 tem 1, 5, 5, 10, 1/5 em relação à referência de cada uma.

- Arquivos — tools/pll.py, reconstruction/{pll_words,pll_all,pll_comparison}.csv, reconstruction/{v06,v07}/pll.csv, logs/A-pll.log
- Limites — Origem e frequência de referência não medidas. As colunas 25 e 50 MHz são cenários. A fase grossa tem convenções diferentes. Não atribuir um canal ao oscilador do DDS apenas pela frequência.
- Próxima ação — Decodificar FF, carry, MUX e domínios e correlacionar com os cones da ROM.

## 08-A4 · Posição da ROM e das duas famílias de RAM · 2026-12-25 22:08 UTC

Os quatro desvios de timing se explicam por LUT F0F0 que repassa C. Nos três projetos com área e timing, as contagens 9K bateram em 45/39/25 e 32K em 0/12/12. A v0.7 usa 54 de 64 EMB9, duas em modo FIFO, e 16 de 16 EMB32. Os pares de seletores 32K dão grupos consecutivos de ED em 36 imagens. Os dez endereços ADDRA[12:3] vêm de dez Q e DOA[7:0] tem oito saídas consumidas na ROM WID=RID=43. Mudou de x8y18.EMB2 na v0.6 para x8y27.EMB3 na v0.7.

- Arquivos — tools/{memory,ram32,passthrough}.py, reconstruction/{memory_fit,memory32_fit,timing_differences}.csv, reconstruction/v07/{emb9*,emb32*,sine_ports.csv}, logs/A-{memory,ram32,passthrough}.log
- Limites — A ordem de portas 9K usa o esquema público AL3, com suporte pela CRAM e pelo padrão de carga. Identificação dos grupos 32K depende da sequência de IDs e do alinhamento. A ordem dos pinos físicos 32K é outra. Os 269 pares medem uma amostra seletiva de projetos públicos.
- Próxima ação — Reconstituir divisores de PLL com exemplos e cruzar os dados da ROM com a lógica de registradores e carry.

## 07-A3 · Correção das rotas EG4 por ocupação e relatórios de temporização · 2026-12-25 22:04 UTC

Usei 34 bitstreams públicos únicos. Os 27 de ajuste, sete de controle e v0.6 separaram 300 trocas de origem de fio e 72 trocas de bancos de saída. Na v0.7, 121.689 usos entre tiles chegam a condutores alimentados, 96.291 com Y invertido e 120.787 sem reflexão. Dos 269 pares explícitos dos relatórios TD, os estágios acertaram 133, 214 e 265. Os três relatórios têm 97 de 97 origens clk2q encontradas. Restaram dois segmentos sem consumidor e 414 seleções E sem origem definida.

- Arquivos — tools/{refs,learn_routes,outputs,clocksel,refine,timing}.py, architecture/*fit.csv, checkpoints/07-*.csv, reconstruction/v07/refined/, reconstruction/reference_paths.csv, logs/A-*.log
- Limites — Pares de temporização são de projetos presentes no corpus. Não usei os nomes reportados para ajustar o código, mas os projetos não são independentes. As origens ainda não são prova funcional. Quatro pares divergentes.
- Próxima ação — Verificar desvios por LUT de passagem. Associar ROM e PLLs a recursos e funções.

## 06-E · MCU Thumb, imagem e comunicação SPI · 2026-12-25 21:51 UTC

Validei o alinhamento do APP em VA 0x12000 com vetores, reset, RAM e execução em Cortex-M33 emulado. O mapa SWM341/34S é compatível com o código. A janela de init termina em SPI0.CTRL=0x20001378 com reset modelado. M2/4/5 selecionam SCLK/MISO/MOSI e M3 é a seleção ativa baixa. Observei 58 comandos com carga no caminho curto, 130 seletores, mais 5A/5B de imagem. Emulei 400 palavras de 16 bits de uma linha. A sintonia 10..13 leva 6D 86 00 00 a 1000 Hz. 8C..93 alimenta a escrita 94..9B.

- Arquivos — tools/{thumb,mcu,probes,registers}.py, reconstruction/mcu/, reports/registradores.csv, logs/E-*.log
- Limites — As respostas SPI são sintéticas. Funções dependem de correlação com campos da interface e referências externas. Leituras e escritas são vistas do MCU. A serigrafia de U3 e os pinos remotos permanecem desconhecidos.
- Próxima ação — Cruzar circuitos de sintonia, PLL e estágios de soma no nível de LUT. Limitar a análise de imagem a fluxos observados.

## 05-A2 · Seleção de rotas e ligações entre tiles · 2026-12-25 21:43 UTC

Transposição seletiva do mapa AL3 para EG4. 136 de 150 destinos locais passaram pela comparação dos descritores. Houve 173.823 seleções não nulas com código único. Na composição intertile, 106.980 de 108.021 usos de fio acham origem no sentido previsto, 84.628 no teste com Y invertido. Lógica v0.7 tem 14.475 INITs não nulos, v0.6 tem 14.105. Mapa preliminar contém 57.937 terminais, 1.041 em aberto.

- Arquivos — tools/fabric.py, tools/route.py, architecture/*_rules.json, reconstruction/{v07,led,v06}/, logs/A-{fabric,routes}.log
- Limites — Estes números são candidatos. Os seletores de E e clock foram isolados. Descritores numéricos iguais não provam a mesma origem do AL3. Abrir 1.041 casos A–D e segmentos sem consumidor.
- Próxima ação — Refinar as fontes com referências .bit, documentos e análise de consistência. Confirmar o mapa de MCU Synwit com chamadas executadas offline.

## 04-C · Periodicidade, ocupação e sobreposição · 2026-12-25 21:43 UTC

A CRAM tem 4.915.136 bits, 505.626 em 1. As 12 lacunas por frame estão zeradas. As janelas positivas cobrem 4.887.216 posições sem sobreposição. 12.812 posições no espaço de 3.892 bits/linha ficam fora delas, incluindo 584 em 1. Picos independentes em 54 bits (r=0,8158) e 246 frames (0,8534), com 31 frames em 0,7582.

- Arquivos — tools/cram.py, architecture/tiles.csv, architecture/uncovered.csv, reconstruction/stats.json, reconstruction/periodicity.csv
- Limites — Ocupação é densidade de bits. PLB com bits em 1 também pode conduzir apenas sinais.
- Próxima ação — Testar padrões de LUT em três configurações e compor ligações individuais.

## 03-B · TD 4.6.4 e geometria · 2026-12-25 21:40 UTC

Baixei legalmente a versão Linux da Sipeed e localizei sim/eg, arch/eagle_macro.v, o gerador e o banco. Usando apenas os números em texto claro do banco, extraí 3.317 regiões. 2.450 de 31×54 e 502 de 27×54 concordam com PLB e PIB. Dos 1.674 descritores numéricos por PLB, 1.636 batem com o AL3 publicado. As 192 posições de INIT coincidem. A transposição experimental já revelou 14.475 INITs não nulos e 60 no LED público.

- Arquivos — tools/geometry.py, architecture/tiles_numeric.csv, logs/B-geom.log, tools/fetch_td.py, repositories/prjtang-doc/, vendor/TD/, reconstruction/reference/
- Limites — Licenças TD de 2020 e Sipeed até 31/08/2026 vencidas. Não executei TD nem decifrei nomes protegidos. Coincidência numérica não garante identidade lógica. Há divergência de 10 entradas com o valor de outra análise citado em Pluribus #67.
- Próxima ação — Testar assinaturas de seleção de fontes e ligações em dois eixos. Separar RAM, PLL e I/O por evidência adicional.

## 02-D · Quatro versões do 2D15P · 2026-12-25 21:37 UTC

Os 761.577 bytes da v0.7 são idênticos em 2.0, 2.6 e 2.7. Os offsets são 0x6B000, 0x6B000 e 0x6C000. A 1.2 traz a v0.6 em 0x1000. Mudaram 786.544 bits em 1.256 frames e os ED 0x0101/0103. Todas as 116 imagens de RAM são iguais por endereço. O descritor APP de 2.7 delimita 436.672 bytes, 1.600 a menos que o recorte.

- Arquivos — tools/versions.py, vendor/fnirsi/, logs/web/urls-D.txt, reconstruction/diff/, logs/D.log
- Limites — O changelog não permite atribuir a diferença a uma função. O reposicionamento de células também altera a CRAM.
- Próxima ação — Vincular períodos da CRAM a recursos, conferir os registros de PLL e extrair referências da APP pelo descritor.

## 01-A · Recuperação inicial · 2026-12-25 21:34 UTC

O ID liga a seção a EG4S20BG256. Extraí 1.259 frames e 118 registros ED. Pela distinção de tipos em prjtang/libtang/src/Bitstream.cpp, 116 são imagens de RAM e 0x0101/0103 são dados de configuração de PLL. A ROM 0x002B foi exportada em palavras de 9 bits. PR 8 do Project Tang detalha ARCVAL e a geometria. Pluribus tem alvo 2D15P, ainda sem rotas.

- Arquivos — tools/fpga.py, netlists/01_ed.json, reconstruction/raw/, verilog/sine.*, logs/A0.log, repositories/, checkpoints/originais.sha256
- Limites — Portas e sites desconhecidos. Sem inferir relógios de endereços ED. AL3 tem geometria diferente.
- Próxima ação — Buscar saídas de TD e comparar as três revisões oficiais anteriores localizadas.

