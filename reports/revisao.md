# Revisão da placa principal e da FPGA v0.7

A revisão cobre a interface MCU–FPGA, o domínio CLK2, B3 e a consistência dos derivados. As identificações fotográficas, os outros subsistemas e a placa do multímetro ficaram fora da validação. Os novos resultados dependem das rotas e das primitivas já decodificadas.

## Escrita SPI

O decodificador antigo procurava oito saídas de LUT que replicam a palavra recebida. Parte dos consumidores usa diretamente os FFs de deslocamento. A nova análise começa em SHIFT_Q e CMD_BITS. Para cada FF elegível de CLK2, calcula em paralelo as 256 seleções × 256 dados × 2 estados anteriores. Entradas externas desconhecidas podem valer zero ou um. Aceita somente captura exata de um bit em um endereço e retenção para todos os demais endereços. O instante do strobe é uma entrada do modelo.

| Resultado | Antes | Revisão |
|---|---:|---:|
| Endereços com captura entre 73 escritas do MCU | 62 | 68 |
| FFs de captura | 384 | 459 |
| Palavra de sintonia 0x10–13 | 29 bits no CSV | 31 bits |
| Campos 0x94–96 e 0x98–9A | 21 e 18 bits | 21 e 21 bits |

Os seis endereços adicionais são 0x81, 0x82, 0x83, 0x9D, 0x9F e 0xA0. Os pares 80/81, 82/83, 9C/9D, 9E/9F e A0/A1 capturam 8+3 bits cada. O MCU envia 16 bits. A interpretação numérica ainda requer rastrear os consumidores. Permanecem sem captura direta 0x0C, 0x0D, 0x17, 0x97 e 0x9B. Os dois últimos são os bytes superiores de grupos com 21 bits observados.

[Por FF](../reconstruction/v07/spi_write_truth.csv) · [Por endereço](../reconstruction/v07/spi_write_regs.csv) · [Cruzamento MCU](../reconstruction/v07/spi_crosscheck.csv). Em LUT_MUX, ce_or_sel lista as saídas D das LUTs. A associação individual está na coluna d do mapa por FF.

## Segunda etapa de posição temporal

Dos 492 FFs de CLK2, 459 capturam dados, 32 formam uma segunda etapa e x3y14.Q2 tem MI aberta. Os 32 amostram o valor anterior de 0x1A–1D a cada borda. O comparador x20y57.F6 combina 0x09[4] e magnitude ≥ 199. Ao ativar, 26 resets síncronos zeram bits, cinco LUTs forçam os bits 0, 1, 2, 6 e 7 e o bit 31 conserva o sinal anterior. A condição inclui a igualdade. O limite coincide com a fórmula do MCU em [registradores.csv](registradores.csv). A associação de 0x09[4] a uma opção da interface continua em aberto.

[Mapa dos 32 bits](../reconstruction/v07/spi_position.csv) · [RTL](../verilog/spi_bank.v). A simulação das LUTs e resets cobriu 4.280 combinações de magnitude, controle, sinal e sinal anterior. O teste do banco compara a emissão RTL com o mapa por FF. O módulo spi_position é separado do modelo de topo, que implementa apenas parte das escritas e mantém MISO em zero.

## Leitura SPI

O avaliador preserva a tabela verdade das LUTs reduzidas em vez de guardar somente os operandos. A antiga travessia podia descartar o primeiro elemento de uma tupla de operandos. A contagem de fontes não mudou nas 242 linhas comparáveis. [Expressões TX](../reconstruction/v07/spi_tx_expressions.json) contém as 256 seleções, em ordem dos oito estágios declarados. Em uma expressão lut, o primeiro operando é o bit menos significativo do índice da tabela. A análise usa o padrão alto para entradas sem rota e corta a recursão após 14 níveis.

Das 58 leituras do MCU, 53 apresentam expressão não nula. 0x2C, 0x2D, 0x39, 0x3A e 0x90 resultam em oito zeros no modelo. 0x5B tem direção aberta. O número de fontes não mede largura do barramento. No SQLite, width_fpga e bits_fpga ficam nulos para a avaliação parcial de leitura. A ordem serial e o protocolo de captura de linha ainda precisam de validação temporal.

## B3 e cobertura

A cadeia L019 realimenta 14 FFs. A saída x5y61.Q0 sobe quando o contador anterior é 4999 e desce quando é zero, um ciclo após 9999. O [modelo](../reconstruction/v07/b3.json) produz 5.001 ciclos altos e 4.999 baixos. O teste compara o RTL às 32.768 transições do simulador de LUTs, usando os pares de clock inferidos e as convenções de E e tri1 de sim_validate.py. A frequência seria 1 kHz com CLK6 de 10 MHz. O divisor sozinho não determina Y1 nem a ligação de B3 com J105. A conexão foi retirada da netlist de placa. O topo recebe clk6_model separado e expõe b3_model.

O modelo TD declara tri1 nas entradas MI das slices. Isso define uma simulação de porta flutuante. A ausência de rota recuperada também pode refletir uma lacuna do decodificador. Mantivemos [nove entradas abertas](../reconstruction/v07/ff_open.csv). A cobertura de origem D é 11.997/12.006.

## Continuidade

Priorizar a simulação do caminho TX até MISO, em especial 0x5A/5B, e o rastreamento dos cinco pares de 11 bits. O [log](../logs/25-review.log) registra os testes. A revisão não estabelece equivalência funcional da FPGA completa.
