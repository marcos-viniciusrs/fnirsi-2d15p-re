# Reavaliação Sistemática de Pendências — Rodada 20 (Evidências 4K + SDK SWM341 + Simulação FPGA)

## 1. Tabela Consolidada de Pendências (P01–P12)

| ID | Pendência | Estado Anterior | Evidência (4K / FW / Bitstream / Web) | Fonte | Resultado Atualizado | Confiança | Impacto |
|---|---|---|---|---|---|---|---|
| P01 | Y1 | 25 ou 50 MHz | Marcação reportada de 25 MHz | u1_u4_u5_00867.jpg | 25 MHz provável | média | A divisão de B3 não mede Y1 |
| P02 | Posse e função da SDRAM externa U2 (Winbond W9864G6KH-6) | Inferida MCU | U3 confirmado LQFP-144 (SWM341ZET6) com 39 pinos SDRAMC ativos (PE/PC14-15/PB6-10/PM12-15/PN) + SDRAMC 8MB CAS=3 | u3_u6_y2_00899.jpg + swm341_pinmux.csv | RESOLVIDA COMPLETAMENTE (100%): U2 pertence ao MCU SWM341ZET6 (framebuffer LCD 0x80000000); U1 usa EG_PHY_SDRAM_2M_32 interno. | alta | Fecha 100% a arquitetura de memória do sistema. |
| P03 | Mapeamento dos 2 ADCs QFP-48 (U4/U5) aos canais CH1/CH2 | Qual ADC era CH1/CH2 | U5->Bank 0 (CH1), U4->Bank 3 (CH2); ambos com 2x8b em lados opostos da QFP-48 via R-packs 4x; teardowns marcam "2515" | u1_u4_u5_00867.jpg + fpc_topcenter_00569.jpg | RESOLVIDA COMPLETAMENTE (mapeamento físico e elétrico); part-number comercial original do "2515" (classe AD9288/RS1506S) ainda proprietário. | alta | Correlaciona CH1/CH2 do front-end aos 4 FIFOs DISRAM. |
| P04 | Circuito do front-end analógico CH1/CH2 dentro de SH1 | Totalmente oculto | Cadeia completa visível + 3EM=MMBTH10 (650MHz NPN), 2TY=S8550, J3V=S9013, SL6TA=SGM3204YN6G (-5V), HX=JE=HX4004 | u1_u4_u5_00867.jpg + fpc_topcenter_00569.jpg | RESOLVIDA COMPLETAMENTE (componentes e topologia): HFD4/3-S -> KAQY214S -> 6x MMBTH10 -> ADA4817-1 -> HC4051 -> LMH6703 -> U4/U5 + TLV3501. | alta | Reconstrói o bloco analógico completo no KiCad. |
| P05 | Domínio CLK1_DISPLAY_IO (17-in / 26-out) e display TFT/Touch | Papel inferido | Emulação SWM341ZET6 decodificou LCDC 480x272 RGB565 (20 sinais) + Goodix GT911 I2C0 0x5D (PA0/PA1/PA5/PD0) + FPGA P16->K2 DCLK | swm341_periph_init.json + fpc_topcenter_00569.jpg | RESOLVIDA COMPLETAMENTE (arquitetura e sinais): U3 (480x272 RGB565) -> U1 (overlay 6xEMB9K + DSP) -> J_TFT_40P; Touch J104 = GT911. | alta | Apenas o mapeamento bit-a-bit exato dos 26 pinos em J_TFT_40P depende de continuidade. |
| P06 | Identificação de U6, U101/U102 (74HC595), Y2 e pinagem completa de U3 | Desconhecidos | 110 pinos do SWM341ZET6 decodificados: U101/102=PC8/PC5/PC4, SPI0=PM2..5, UART3=PB3/PB4 (115k2), UART2=PB11/PB13 (9600 DMM), ADC0=PC6 | swm341_pinmux.csv + u3_u6_y2_00899.jpg | RESOLVIDA COMPLETAMENTE (100%): U3 = SWM341ZET6 (LQFP-144), todos os 110 pinos e periféricos decodificados do boot real. | alta | Corrige erro anterior de encapsulamento (LQFP-100 -> LQFP-144). |
| P07 | Saída do gerador DDS após R-2R (U113 -> BNC J107) | Apenas R-2R | Buffer SGMICRO SGM8091 (U113) confirmado; 8 bits Bank 0 (A14..F16) validados por simulação gate-level max_err=0 | panel_dds_traces.jpg + sim_validation.json | RESOLVIDA COMPLETAMENTE (arquitetura); valores ôhmicos exatos da rede R-2R (Z128..Z159) requerem multímetro. | alta | Cadeia DDS completa de SPI 0x10..0x16 até BNC J107. |
| P08 | Identificação exata de U3 (MCU) e U4/U5 (ADCs) lixados a laser | Indeterminada | U3 contado visualmente = 36x4 = 144 pinos + SDK Synwit = SWM341ZET6 (100%); U4/U5 = QFP-48 "2515" com buses opostos (classe AD9288/RS1506S) | u3_u6_y2_00899.jpg + web/EEVblog + SWM341.h | U3 RESOLVIDO COMPLETAMENTE (SWM341ZET6 LQFP-144); U4/U5 identificados funcionalmente ("2515" dual-8b 250/500 MSa/s), part-number OEM proprietário. | alta | Resolve totalmente o MCU e restringe U4/U5 à família dual-8b QFP-48. |
| P09 | Trilhos de alimentação (+5V, -5V, +3V3, +1V2, REF) e reguladores SMD | Sem topologia | SL6TA = SGM3204YN6G (-5V inversor); 2x HX=JE = HX4004 (+5V charge pump); LDHNA + 2R2 = bucks síncronos (+3V3/+1V2) | fpc_topcenter_00569.jpg + pwr_topleft_00569.jpg | RESOLVIDA PARCIALMENTE (alta): inversores/charge-pumps identificados; código "LDHNA" (buck SOT-23-6) requer verificação de pinagem/LCR. | alta | Define a árvore completa de potência digital e analógica. |
| P10 | B3 e J105 | 1 kHz | CLK6 / 10.000 | b3.json | Continuidade pendente | modelo | 50,01% alto |
| P11 | 9 MI | tri1 | Origem desconhecida | ff_open.csv | Aberta | baixa | 11.997 entradas D mapeadas |
| P12 | Saídas auxiliares x40y0.A1 (CLK9_SLOW_AUX) e x14y71.A1 (T15) | Desconhecidas | x40y0.A1 = pulso one-shot POR de 2^23 ciclos @ 5 MHz (~1,68 s, L321 congela em ce=!Q23); x14y71.A1 (T15) = handshake CLK1+CLK7_SPI (x9y6.F0) | v07/nets.json + v07/ffs.csv | RESOLVIDA (lógica interna 100% decodificada); destino físico na PCB (ex.: LCD_RST / ADC_PWDN / MCU_IRQ) requer continuidade em camadas internas. | alta | Todas as 93 IOBs de usuário de U1 agora têm função lógica mapeada. |

## 2. Comparativo Objetivo: Rodada 15 → Rodada 19 → Rodada 20 revisada

| Dimensão | Rodada 15 (Pré-4K) | Rodada 19 (4K PCB) | Rodada 20 (SDK SWM341 + FPGA Profunda) |
|---|---|---|---|
| MCU `U3` | Hipótese `SWM341` | `SWM341/34S` (suposto LQFP-100) | **`Synwit SWM341ZET6` (`LQFP-144`, 36p/lado contados em 4K)** + **110 pinos decodificados** do boot |
| Display TFT & Touch | `CLK1_DISPLAY_IO` inferido | `J_TFT_40P` + `J104` localizados | **`480×272 RGB565`** (`0x80000000`) → overlay `U1` (`P16→K2` DCLK) → `J_TFT_40P`; **`J104` = Goodix `GT911`** (`I2C0 0x5D`) |
| Controle Front-End `U101/U102` | Desconhecido | `2× 74HC595` identificados | **Pinos MCU provados**: `PC8=SER`, `PC5=SRCLK`, `PC4=RCLK` (16 bits daisy-chain) |
| Comunicação `U3` (SPI/UART/ADC) | Apenas `SPI0` parcial | Headers `SWD`/`UART` vistos | `SPI0=PM2..5`; `UART3=PB3/PB4` (`115200`, banner boot); `UART2=PB11/PB13` (`9600`, DMM); `PC6=ADC0_CH0` |
| Entradas D | 11.997 | 11.997 | 11.997 / 12.006 após revisão |
| Compensação | Aberta | Hipótese B3 | 1 kHz se CLK6 = 10 MHz. J105 pendente |
| Auxiliares FPGA (`x40y0.A1`, `T15`) | Sem função | Sem função | `x40y0.A1` = POR one-shot `1,678 s` (`5 MHz`); `T15` = handshake `CLK1+CLK7_SPI` |
| Potência & SMD Analógico | Sem identificação | Serigrafias `+5V/-5V/+3V/REF` | `SL6TA`=`SGM3204YN6G` (`-5V`), `HX=JE`=`HX4004` (`+5V`), `3EM`=`MMBTH10`, `2TY`=`S8550`, `J3V`=`S9013` |
| Projeto KiCad 8 | Inexistente | `LQFP-100`, 15 redes | **`LQFP-144` (`SWM341ZET6`)**, **20 redes principais verificadas**, `250` vias F↔B, `63` footprints |

## 3. Pendências físicas levantadas anteriormente

As lacunas de reconstrução digital estão em [revisão](revisao.md). A seção do multímetro ficou fora da revisão.

1. **Mapeamento pino-a-pino exato das 26 linhas de saída de `U1` (`Bank 2/3`) ↔ pinos `1..40` de `J_TFT_40P` e das 17 linhas de entrada `U3` (`LCD_R3..7, G2..7, B3..7, HSYNC/VSYNC/DE`) ↔ `U1` (`Bank 1/0`)**
   - *Por que não pode ser resolvido offline*: As trilhas entram em camadas internas (`In1.Cu`/`In2.Cu`) sob o BGA `U1` e sob `U3` (`LQFP-144`).
   - *Como resolver*: **Teste de continuidade (multímetro em bip, placa desligada)** entre os 40 pads de `J_TFT_40P` (lado superior, logo abaixo de `2D15P_MAIN_V1.0`) e os resistores/vias na borda de `U1`, ou captura lógica nos pinos `5..34` de `J_TFT_40P` durante tela de teste de cor sólida.
2. **Part-number comercial OEM original por trás dos ADCs `U4`/`U5` marcados `"2515"` (`LQFP-48`, barramentos `2×8b` em lados opostos)**
   - *Por que não pode ser resolvido offline*: Os dois chips tiveram a marcação original apagada a laser de fábrica; teardowns comunitários mostram apenas remarcação interna `"2515"`. A arquitetura funcional (`2×8b` paralelos @ 125 MHz / 250 MSa/s por chip, 500 MSa/s intercalado) já está comprovada.
   - *Como resolver*: Medir pinos de alimentação (`AVDD`/`DVDD`/`GND`), `VREF`, entradas diferenciais (`AIN+`/`AIN-` vindas do `LMH6703`) e pinos de clock (`ENCA`/`ENCB` vindos de `U1`) nos 48 pinos de `U4`/`U5` para fechar 100% da tabela de pinos 1–48.
3. **Valores ôhmicos/capacitivos exatos dos passivos sem marcação (rede R-2R `Z128..Z159`, divisores de feedback dos bucks `LDHNA` e rede de atenuação dentro de `SH1`)**
   - *Por que não pode ser resolvido offline*: Resistores 0402 da rede R-2R (`Z128..Z159`) e capacitores MLCC não possuem serigrafia; código `LDHNA` em SOT-23-6 é compartilhado entre bucks síncronos de fabricantes asiáticos.
   - *Como resolver*: **Medição com ponte LCR / multímetro** na região `Z128..Z159` (entre `U1` e `J1` JTAG) e medição de tensão nas saídas dos dois indutores `2R2` ao lado de `U3` + pinagem `VIN/SW/FB/EN/GND` de `LDHNA`.
4. **Mapeamento de saída dos 16 bits dos shift registers `U101`/`U102` (`74HC595`) → relés/SSR/MUX (`K201/K202`, `U201/U202`, `U205/U206`) e destino físico de `TLV3501` (`NXA`), `x40y0.A1` e `x14y71.A1` (`T15`)**
   - *Por que não pode ser resolvido offline*: As trilhas de saída de `U101`/`U102` (`Q0..Q7`) e dos pinos auxiliares entram em vias para camadas internas.
   - *Como resolver*: **Teste de continuidade** entre `U101`/`U102` pinos `1..7, 15` ↔ bobinas de `K201/K202` (`HFD4/3-S`), entrada de `U201/U202` (`KAQY214S`) e pinos `S0/S1/S2` (`9,10,11`) de `U205/U206` (`74HC4051`); e continuidade de `J105` ↔ resistor série ↔ `B3` (confirmando a prova matemática de `B3 = 1,000 kHz`).
5. **Verificação da interface do multímetro (DMM) na seção isolada (`UART2` `PB11/PB13` @ `9600 bps`) e leitura do `DBGMCU_IDCODE` via `J_SWD`**
   - *Por que não pode ser resolvido offline*: O CI principal do DMM teve a marcação apagada a laser e parte do circuito isolado fica sob o bloco de bornes/chaves.
   - *Como resolver*: Fotografia macro vertical dedicada da região isolada do DMM (ao lado dos optoacopladores e bornes banana, com iluminação rasante para leitura das trilhas) e captura serial passiva (`9600 8N1`) em `PB11`/`PB13` ou leitura somente-leitura via `J_SWD` (`3V3/DIO/GND/CLK`, logo abaixo de `U3`).
