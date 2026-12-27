# Navegação, SDRAM e imagem · rodadas 37–43

**A profundidade do menu não alterou os índices nos ensaios.** O MCU envia a opção em 0x01, mas os FFs identificados para esse comando guardam apenas os cinco bits inferiores. A capacidade real usada na SDRAM continua em aberto. Acompanhamos a APP no emulador com respostas sintéticas, UI e fila interceptadas, sem executar o RTOS.

## Seleção e movimento

Na APP 2.7 os offsets de arquivo 0x38B20, 0x38A90 e 0x38A00 selecionam 10K, 100K e 1M em S=0x20000198. Os três enfileiram 0x01 no cenário inicial. A tabela [de referências](../patches/navigation/depth_refs.csv) inclui candidatos de inicialização, menu e configuração. A busca linear pode perder acessos indiretos.

Os [270 ensaios](../patches/navigation/depth_nav.csv) cobrem 2.0, 2.6 e 2.7, bases 6, 16, 21, 22 e 26, dois estados de S+0x2F, deslocamentos ±1000 e escala +1. Nenhum leu S+0. Em 2.7 com base 16 e deslocamento +1000, S+0x20 passou a 200.000.000 com flag 0 e 40.000.000 com flag 1. A fila perdeu 0x24 e 0x26 no segundo caso. Unidades e significado da flag pendentes.

## Barramentos e índices

| Caminho | Direção | Largura e ordem | Evidência |
|---|---|---|---|
| DQ interno | FPGA ↔ SDRAM empilhada | 32 bits | 160 correspondências TD em 32 pads. [Mapa por via](../patches/memory/pipeline/dq_map.csv) |
| 0x8C–8F | FPGA → MCU | 32 bits BE, 28 fontes, bit 27 repetido até 31 | [Janela simulada 15–22](../patches/memory/pipeline/index_bus.csv) |
| 0x90–93 | FPGA → MCU | 32 bits BE, 21 fontes, 11 zeros altos | Mesma hipótese de fase |
| 0x94–97 e 0x98–9B | MCU → FPGA | 32 bits LE por grupo, 21 bits retidos por grupo | [FFs de escrita](../reconstruction/v07/spi_write_truth.csv) |
| 0x5A | FPGA → MCU | 400 palavras BE de 16 bits por linha observada | [Primeira linha](../patches/navigation/line.csv) |

Os quatro octetos lógicos 0A, 1A, 0B, 1B correspondem a DQ[23:16], DQ[7:0], DQ[31:24], DQ[15:8]. A numeração é transferida dos relatórios TD pelo pad. A associação a CH1 e CH2 físicos permanece aberta. O [rastreio herdado](../patches/memory/pipeline/lanes.csv) registra sete FFs de CLK0 por via e 16 seletores finais. Os [372 cenários](../patches/memory/pipeline/modes.csv) representam controle estabilizado depois da inicialização de L098, sem medir o trânsito real entre clocks.

O [modelo Verilog](../verilog/mcu_indices.v) descreve a aritmética do MCU. A e B são as duas leituras de 32 bits tratadas como inteiros sem sinal. Se S+0x428 difere de 2 e S+0x42B ≥ 22, B passa a 25.000. Para 0x94, se A ≥ B, soma-se 50.000 a B−A pelo menos uma vez, até alcançar zero ou ultrapassá-lo, no máximo 41 vezes. Para 0x98, a soma truncada a 32 bits perde 50.000 enquanto excede 50.000, até 40 vezes. Cada resultado de 32 bits diferente de zero é decrementado antes do envio.

Os [vetores originais](../patches/navigation/indices.csv) incluem A=B=0 → (49.999, 0) e A=50.000, B=0 → (0, 49.999) fora de Roll. Isso impede substituir a rotina por módulo simples sem alterar os casos de borda. O modelo reproduziu 756 pares emulados, 117 vetores distintos. A ocorrência desses extremos durante uso normal é desconhecida.

O rascunho ring.s usa A assinado e módulo circular. Em [216 comparações](../patches/navigation/ring_check.csv), 191 pares diferem do firmware 2.7. Os módulos 50.000, 100.000 e 1.000.000 são entradas artificiais do teste. Não usar esses números como capacidade medida. O teste só modifica uma cópia da APP em memória.

## Um ciclo de diferença no display

O laço Thumb descarta dois bytes e grava na coluna x a palavra recebida de índice (x+4) mod 400. A rotação foi observada nas três APPs. Na simulação de 79 FFs de CLK7, com seleção ativa e RAM sintética, a LUT x34y32.F7 alimenta x36y0.A0. Para 0x5A, os 6.400 bits aparecem a partir do ciclo 15, contando de zero. A captura do MCU começa no 16. Os [três testes](../patches/memory/pipeline/tx_line.csv) divergem em 400/400 palavras na fase bruta. Atrasar a sequência em um bit recupera todas. A origem da leitura também depende da latência modelada na porta B de x8y27.EMB1.

A janela 15–22 usada para os índices é condicional. Verificar se o IOB registra a saída, qual borda é usada e como CS inicializa os FFs. Para 0x5B–5F o MCU prevê 803 bytes, porém não houve carga TX no estado simulado. Não se pode atribuir conteúdo a esses bytes.

## Reprodução a partir da raiz

Usar os CSVs de referência e de vias existentes. A comparação do rascunho requer clang e llvm-objcopy. O teste RTL usa iverilog e vvp.

```sh
source .venv/bin/activate
python patches/memory/pipeline/dq_map.py
python patches/navigation/line.py
python patches/memory/pipeline/tx_line.py
python patches/navigation/depth_trace.py
python patches/navigation/indices.py
python patches/memory/pipeline/index_bus.py
python patches/navigation/check_ring.py
python patches/navigation/test_rtl.py
```
