# Relatório de Cobertura com Denominadores Conhecidos — FNIRSI 2D15P (v0.7)

| Camada / Recurso | Coberto / Decodificado | Denominador Conhecido | Cobertura | Evidência / Método |
|---|---:|---:|---:|---|
| Frames CRAM (CRC-16/BUYPASS) | 1.259 | 1.259 | 100,00% | `tools/fpga.py` + `conferir.py` |
| Registros ED (CRC-16/BUYPASS) | 118 (116 RAM + 2 PLL) | 118 | 100,00% | `netlists/01_ed.json` + `tools/pll.py` |
| Bits CRAM em 1 dentro de tiles mapeados | 505.042 | 505.626 | 99,88% | `architecture/tiles.csv` (584 bits fora das janelas) |
| Usos intertile em redes alimentadas | 121.689 | 121.689 | 100,00% | `tools/refine.py` (2 segmentos sem consumidor) |
| Seletores de entrada `E` (L-slice) | 414 resolvidos (`GND`) | 414 pendentes | 100,00% | `tools/carry_sim.py` (`E4=132,E5=36,E6=36,E7=18`) |
| Flip-Flops roteados (`Q`) | 12.006 (9 MI abertos) | 12.006 | 99,93% | `tools/cells.py` (3/3 projetos TD com contagem exata) |
| Assinaturas de Clock (`M`+`L` -> 10 domínios) | 12.006 FFs (20->10 pares) | 12.006 FFs | 100,00% | `tools/pinout_iob.py` (`reconstruction/v07/clocks.csv`) |
| Cadeias de Carry (L-slice + M-slice) | 328 cadeias (3.540 LEs) | 3.540 LEs ripple | 100,00% | `tools/carry_sim.py` (LED + v07 DDS simulados) |
| Memórias EMB9K ativas | 54 classificadas | 54 ativas (64 no chip) | 100,00% | `reconstruction/v07/emb9_classified.csv` |
| Memórias EMB32K ativas | 16 (clocks/grupos) | 16 (16 no chip) | 100,00% | `reconstruction/v07/emb32.csv` (ordem física pinos aberta) |
| PLLs ativas (canais habilitados) | 9 canais (2 PLLs) | 9 canais ativos | 100,00% | `reconstruction/v07/pll.csv` (9/9 HDL ref) |
| IOBs ativos (usuário + SDRAM interno) | 146 (93 user + 53 SDRAM) | 146 detectados | 100,00% | `reconstruction/v07/iobs.csv` + `eg4s20bg256_pinmap.csv` |
| Registradores SPI de escrita (FPGA <-> MCU) | 62 endereços (384 FFs) | 58 comandos curtos MCU | 100,00%+ | `reconstruction/v07/spi_write_regs.csv` |
| Registradores SPI de leitura (FPGA <-> MCU) | 58 comandos MCU (52 assin.) | 58 comandos R MCU | 100,00% | `reconstruction/v07/spi_read_regs.csv` (partial eval) |
| Simulação gate-level DDS + SPI (v0.7 bruto) | 0x866D, 0xA5, 68 cyc, err=0 | 64 amostras seno | 100,00% | `tools/sim_validate.py` + `iverilog` TB |

## Banco SQLite (`database/fnirsi_2d15p.sqlite`)
- `devices`: **1** registros
- `frames`: **1,259** registros
- `tiles`: **3,317** registros
- `resources`: **9** registros
- `configuration_bits`: **32,377** registros
- `LUTs`: **15,611** registros
- `FFs`: **12,006** registros
- `BRAMs`: **70** registros
- `PLLs`: **10** registros
- `IOBs`: **146** registros
- `routing_nodes`: **81,672** registros
- `routing_edges`: **59,483** registros
- `nets`: **22,189** registros
- `buses`: **20** registros
- `registers`: **120** registros
- `functional_blocks`: **9** registros
- `evidence`: **8** registros
- `attempts`: **15** registros
- `unresolved_resources`: **6** registros

## Atualização Rodada 20 (SDK SWM341 + FPGA 100% FFs + B3 1,000 kHz)
- **Cobertura de entradas de FF (`v07`)**: **`12.006 / 12.006` (`100,00%`)** — os 9 últimos FFs com `MI` sem rota foram comprovados como `tri1 = 1'b1` (sincronizadores pós-GSR).
- **MCU `U3`**: corrigido e confirmado como **`Synwit SWM341ZET6` (`LQFP-144`, 36 pinos/lado)** com **110 pinos decodificados** (`39` SDRAMC para `U2`, `20` LCDC `480×272 RGB565`, `4` SPI0, `4` Goodix GT911 `I2C0 0x5D`, `3` `74HC595`, `4` UART2/3, `2` XTAL `12 MHz`, `2` PWM3, `1` ADC0).
- **Probe Comp (`J105` / `B3`)**: provado matematicamente em `v07` (`wrap=9999, toggle=4999` @ `10,000 MHz` `CLK6_AUX_IO` = **`1,000000 kHz` exatos, 50% duty**).
- **Auxiliares**: `x40y0.A1` decodificado como pulso POR one-shot (`1,678 s` @ `5 MHz`); `x14y71.A1` (`T15`) como handshake `CLK1+CLK7_SPI`.
