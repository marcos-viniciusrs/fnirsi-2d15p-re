# Aquisição, trigger e placa principal • revisão 26

[Guia fotográfico com zoom](../pcb_analysis/guia26/guia.html) · [Pontos para registro](../pcb_analysis/guia26/pontos.csv) · [Teste do modelo](../logs/26-test.log) · [Verificação da placa](../logs/26-verify.log)

## Caminho recuperado

A entrada dos ADCs chega a 32 IOBs da FPGA distribuídos em quatro grupos de oito. Cada grupo chega a dois blocos DISRAM que compartilham as mesmas entradas de endereço de leitura, de escrita e de controle. O [mapa de entradas](../reconstruction/v07/adc_inputs.csv) conserva a posição A5–D5 de cada entrada. Só 24 das 32 têm estimativa de esfera individual. A posição no bloco de memória não determina a ordem elétrica dos bits. Ainda falta reconstruir a transformação entre essas memórias e as amostras usadas pelo comparador.

Em CLK0, o contador de 20 bits L125 realimenta 20 FFs. O sinal x11y57.F7 detecta zero e habilita 32 FFs, dos quais 16 fornecem dados a dois caminhos de oito bits no trigger. x14y57.F2 limpa o contador de forma síncrona. O ramo x13y56.F7 seleciona a contagem terminal. O outro ramo, x15y57.Q4, recebe o XOR de duas etapas de 0x01[0]. Os períodos abaixo pressupõem controle estabilizado e leitura dos valores INIT das DISRAM de configuração.

| 0x01[4:0] em decimal | Ciclos de CLK0 por habilitação |
|---|---|
| 0–12 | 1 |
| 13–15 | 2, 4, 10 |
| 16–18 | 20, 40, 100 |
| 19–21 | 200, 400, 1.000 |
| 22–24 | 2.000, 4.000, 10.000 |
| 25–27 | 20.000, 40.000, 100.000 |
| 28–30 | 200.000, 400.000, 1.000.000 |
| 31 | 1 no modelo. Uso pelo firmware em aberto |

A avaliação de todas as 1.048.576 contagens para cada um dos 32 códigos produziu exatamente um estado terminal por código. Repetir o cálculo com entradas sem rota todas em zero e todas em um preservou os resultados. Esses dois cenários não cobrem combinações independentes de todas as incógnitas. O período descreve o sinal de habilitação, sem determinar a taxa de amostragem analógica. [Tabela completa](../reconstruction/v07/acquisition_dividers.csv)

## Comparador em CLK3

O bit 0x02[3] passa por x7y46.Q6 e x7y46.Q7 e seleciona dois grupos de oito sinais. A [ordem dos bits](../reconstruction/v07/trigger_samples.csv) foi reconstruída pela influência de cada entrada e verificada pela monotonicidade do comparador. Falta confirmar qual lado da seleção corresponde a cada conector físico. O nível T vem de 0x05. Com o modo e o nível já registrados, o próximo estado x5y57.Q0 vale um quando a amostra sem sinal é maior ou igual ao limite da coluna aplicável.

| 0x02[5:4] | Estado anterior 0 | Estado anterior 1 | Evento de x10y57.Q3 |
|---|---:|---:|---|
| 00 com T ≥ 8 | T | T − 7 | Subida |
| 00 com T < 8 | T + 249 | T + 249 | Subida |
| 01 com T ≤ 247 | T + 8 | T + 1 | Descida |
| 01 com T ≥ 248 | T + 1 | T + 1 | Descida |
| 10 ou 11 | T com bit 0 forçado a 1 | Mesmo limite | Ambas |

Por exemplo, com T = 100 e modo 00, o estado sobe em 100 e só volta a zero abaixo de 93. Um limite de 256 nunca é atingido. Os extremos foram preservados como observados no modelo. Não foi demonstrado que o firmware permita todos os valores. Os modos 10 e 11 coincidem neste trecho, podendo divergir em outros blocos.

x10y57.Q2 atrasa o estado uma borda. A LUT 6462 compara estado e atraso e alimenta x10y57.Q3. Em paralelo, x26y53.Q1 registra uma condição que vale um quando 0x01[4:0] ≥ 22 e 0x02[7] = 0. x27y59.Q6 registra o OR desses dois FFs. Essa saída pode permanecer ativa sem nova borda. O significado de modos da interface, a parada da gravação e a divisão pré/pós-trigger dependem de seguir os consumidores do evento. Não atribuí essa função aos CIs NXA.

O [Verilog](../verilog/trigger26.v) começa na saída registrada do seletor. A validação contra LUTs inclui 524.288 transições, 16 casos de borda, 64 combinações de controle e 1.792 ciclos com cinco FFs. A sequência usa controles de comparação estáveis por bloco e estado inicial zero escolhido para teste. A verificação é local, sem medição no instrumento.

## Correções físicas

Os frames 00569 e 00899 mostram 25 terminais por lado em U3. A [Synwit, versão 1.35, seções 3 e 5](https://www.synwit.cn/uploads/soft/20250521/1-250521164935L8.pdf) descreve SWM341VET7 e SWM34SVET6 em LQFP100 com pinagem comum. A segunda variante admite SDRAM empilhada. A marcação apagada de U3 impede afirmar o modelo. Na orientação do frame 00569 o indicador branco fica no canto inferior direito. P26 e P27 surgem junto ao cristal de 12 MHz.

Dos 110 registros lógicos do mux, 72 têm nome de porta na [tabela de 100 terminais](../reconstruction/mcu/u3_lqfp100.csv). Os [38 restantes](../reconstruction/mcu/u3_unbonded.csv) são funções SDR. PM15 aparece no pino 63, mas a existência do terminal não comprova que SDR_A12 esteja disponível externamente. A associação da memória mapeada em 0x80000000 com U2 foi retirada. O controlador de U2 continua em aberto.

No KiCad, U3 tem 100 pads, U101/102 e U205/206 têm 16 cada, U211/212 têm seis cada. U2 e U5 tiveram orientação corrigida. O gerador deixou de juntar bits independentes de ADC, DAC, TFT, JTAG e SDRAM como se cada barramento fosse um condutor. Os 20 segmentos ilustrativos saíram do cobre. A versão anterior está em checkpoints/26. As 250 vias continuam sendo estimativas geométricas. O esquemático é de blocos e a netlist elétrica ficou restrita aos grupos de pads remanescentes com pelo menos dois nós, sem validar as alimentações. A placa não está pronta para fabricação.

## Medições de continuidade

Use a placa principal desligada e desconectada. Escolha os detalhes no guia e registre o par efetivamente medido e a resistência. As linhas tracejadas ligam pontos de teste candidatos. Não solde fios com base nelas.

| Onde começar | Onde procurar | Evidência |
|---|---|---|
| U3 P100, P1 e P2 | P14, P11 e P12 respectivamente dos dois 595 | Hipótese de dados, clock e latch. O primeiro CI da cadeia está aberto. [74HC595](https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf) |
| P1–7 e P15 de cada 595 | P11, P10 e P9 de cada 4051 | Seletores S0, S1 e S2. Permutação em aberto. [74HC4051](https://assets.nexperia.com/documents/data-sheet/74HC_HCT4051.pdf) |
| U4 NO e SE, U5 NE e SO | Redes locais R1, R2, R3 e R4 respectivamente | Grupos candidatos. Teste os dois lados do resistor. Números iguais não significam ligação. |
| NXA P5 | Via ou passivo adjacente antes de procurar destino distante | Se TLV3501 DBV, P5 é OUT e P1/P3 são entradas. [TI, seção 5](https://www.ti.com/lit/ds/symlink/tlv3501.pdf) |
| U2 P38 e P19 | Primeira via ou resistor de CLK e CS | [Winbond W9864G6KH, p. 4](https://s3.amazonaws.com/snapeda/datasheet/W9864G6KH-6_Winbond.pdf#page=4) |
| TFT T1–40 e gancho lateral | Primeira via acessível de cada contato | T é índice da foto. A ligação do gancho a B3 não foi identificada. |

As siglas NO, NE, SE e SO indicam lados da foto. As etiquetas R1–R4 são locais ao guia. Não há destino desenhado diretamente numa esfera escondida pelo BGA. O CSV inclui terminais de referência e de alimentação, além das lacunas de continuidade.

## Reprodução

Execute `bash tools/review26.sh` com Python 3, Icarus, Poppler e Graphviz. Para refazer a camada vetorial e as ampliações, execute `node tools/guia26.mjs` com librsvg instalado. Para conferir os arquivos e os pads físicos, execute `python3 tools/verify26.py` com o módulo pcbnew do KiCad. O script board26.py faz a migração única da placa anterior e já foi aplicado. Os arquivos de entrada e a placa do multímetro foram preservados.
