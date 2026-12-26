# Relatório de Cobertura com Denominadores Conhecidos — FNIRSI 2D15P (v0.7)

| Camada / Recurso | Coberto / Decodificado | Denominador Conhecido | Cobertura | Evidência / Método |
|---|---:|---:|---:|---|
| Frames CRAM (CRC-16/BUYPASS) | 1.259 | 1.259 | 100,00% | `tools/fpga.py` + `conferir.py` |
| Registros ED (CRC-16/BUYPASS) | 118 (116 RAM + 2 PLL) | 118 | 100,00% | `netlists/01_ed.json` + `tools/pll.py` |
| Bits CRAM em 1 dentro de tiles mapeados | 505.042 | 505.626 | 99,88% | `architecture/tiles.csv` (584 bits fora das janelas) |
| Usos intertile em redes alimentadas | 121.689 | 121.689 | 100,00% | `tools/refine.py` (2 segmentos sem consumidor) |
| Seletores de entrada `E` (L-slice) | 414 resolvidos (`GND`) | 414 pendentes | 100,00% | `tools/carry_sim.py` (`E4=132,E5=36,E6=36,E7=18`) |
| Entradas D com origem | 11.997 | 12.006 | 99,93% | 9 abertas em `ff_open.csv` |
| Assinaturas de Clock (`M`+`L` -> 10 domínios) | 12.006 FFs (20->10 pares) | 12.006 FFs | 100,00% | `tools/pinout_iob.py` (`reconstruction/v07/clocks.csv`) |
| Cadeias de Carry (L-slice + M-slice) | 328 cadeias (3.540 LEs) | 3.540 LEs ripple | 100,00% | `tools/carry_sim.py` (LED + v07 DDS simulados) |
| Memórias EMB9K ativas | 54 classificadas | 54 ativas (64 no chip) | 100,00% | `reconstruction/v07/emb9_classified.csv` |
| Memórias EMB32K ativas | 16 (clocks/grupos) | 16 (16 no chip) | 100,00% | `reconstruction/v07/emb32.csv` (ordem física pinos aberta) |
| PLLs ativas (canais habilitados) | 9 canais (2 PLLs) | 9 canais ativos | 100,00% | `reconstruction/v07/pll.csv` (9/9 HDL ref) |
| IOBs ativos (usuário + SDRAM interno) | 146 (93 user + 53 SDRAM) | 146 detectados | 100,00% | `reconstruction/v07/iobs.csv` + `eg4s20bg256_pinmap.csv` |
| Escritas SPI com captura | 68 endereços (459 FFs) | 73 endereços W do MCU | 93,15% | `spi_write_truth.csv` |
| Leituras SPI com expressão TX não nula | 53 | 58 endereços R | 91,38% | 5 retornos nulos no modelo |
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
- `registers`: **126** registros
- `functional_blocks`: **9** registros
- `evidence`: **12** registros
- `attempts`: **20** registros
- `unresolved_resources`: **9** registros

- `spi_write_truth`: **459** registros
- `spi_crosscheck`: **132** registros

[Revisão e limites dos modelos](revisao.md)

## Rodada 26

[Condições e limites](aquisicao_trigger.md). CLK0 tem 32 códigos de divisão avaliados. CLK3 passou nos 524.288 casos da função de transição do comparador. As 32 entradas de aquisição chegam a quatro grupos DISRAM. A permutação física dos ADCs continua aberta.

- `trigger_samples`: **8** registros
- `acquisition_dividers`: **32** registros
- `adc_inputs`: **32** registros
- `u3_lqfp100`: **100** registros
