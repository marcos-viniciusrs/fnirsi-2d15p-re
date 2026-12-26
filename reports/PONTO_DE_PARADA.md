# FNIRSI 2D15P · Ponto de parada em 25/12/2026

A execução foi interrompida depois de extrair os registradores e examinar as tabelas de verdade das cadeias de carry. A última execução concluída foi [cells.py](../tools/cells.py), com [log](../logs/A-cells.log) e [comparação](../reconstruction/cells_fit.csv). O histórico das rodadas está em [STATE.md](../STATE.md). Todo o trabalho foi offline.

## Resultados na FPGA v0.7

| Recurso | Resultado | Evidência |
|---|---|---|
| Imagem | EG4S20BG256, ID 0x0A014C35. Seção de 761.577 bytes em 0x6C000 do BIN 2.7. São 1.259 frames de 3.904 bits e 118 registros ED. | [Frames](../reconstruction/raw/frames.csv) · [ED](../netlists/01_ed.json) |
| Revisões | FPGA idêntica em 2.0, 2.6 e 2.7. A 1.2 contém a v0.6. Há 786.544 bits alterados em 1.256 frames. As 116 imagens de RAM coincidem por endereço. | [Comparação](../reconstruction/diff/) |
| Geometria | 2.450 PLBs e 502 PIBs. Das 4.915.136 posições, 505.626 estão em 1. Sobram 12.812 posições fora das janelas no espaço de 3.892 bits por frame, com 584 em 1. | [Tiles](../architecture/tiles.csv) · [Lacunas](../architecture/uncovered.csv) |
| Rotas candidatas | 175.369 seleções, 22.189 origens com terminais e 59.483 terminais. Os 121.689 usos intertile encontram um condutor alimentado. Restam 414 seleções E e dois segmentos sem consumidor. | [Netlist](../reconstruction/v07/refined/nets.json) · [Seletores](../reconstruction/v07/refined/switches.csv) · [E](../reconstruction/v07/refined/unresolved_E.csv) |
| Lógica | 14.475 palavras INIT não nulas. 15.611 elementos candidatos, 3.540 posições em modo ripple e 271 PLBs com flag de RAM distribuída. | [LUTs](../reconstruction/v07/luts.csv) · [Elementos](../reconstruction/v07/les.csv) |
| Registradores | 12.006 Q roteados, 5.913 em M e 6.093 em L. Seleção D por MI em 7.685, F em 4.279 e FX em 42. Faltam nove fontes MI. Há 18 bordas de descida. | [FFs](../reconstruction/v07/ffs.csv) · [Assinaturas de clock](../reconstruction/v07/ff_clocks.csv) |
| Memória | 54 de 64 EMB9K ativos, dois com flag FIFO. 16 de 16 EMB32K candidatos, IDs 14–29, grupos ED 56–119. A correspondência entre pinos e sinais dos 32K ainda está aberta. | [9K](../reconstruction/v07/emb9.csv) · [32K](../reconstruction/v07/emb32.csv) |
| PLL | ED0101 com razões 4, 2/5, 5/2 e 1/5. ED0103 com 1, 5, 5, 10 e 1/5. Cada razão usa a referência da própria PLL. Frequências e destinos físicos em aberto. | [PLL](../reconstruction/v07/pll.csv) |

## ROM e comunicação com o MCU

A imagem ED 0x002B em 0xA2F1B da seção FPGA contém 1.024 palavras de 9 bits, com oito úteis. Os valores coincidem com round(127 + 127 sen(2πi/1024)). Na v0.7, WID e RID 43 apontam para x8y27.EMB3. O mapa de portas adaptado de AL3 liga ADDRA[12:3] a dez Q e DOA[7:0] a oito redes com cargas. Na v0.6 o recurso está em x8y18.EMB2. O acumulador de fase e a saída até o DAC continuam em investigação. [Portas v0.7](../reconstruction/v07/sine_ports.csv) · [Portas v0.6](../reconstruction/v06/sine_ports.csv) · [Verilog da ROM](../verilog/sine.v)

O descritor da aplicação delimita 436.672 bytes desde 0x1000. A análise Thumb e a emulação Cortex-M33 usam VA 0x12000. O modelo de periféricos SWM341/34S indica SPI0 em modo 3, MSB primeiro, oito clocks por byte. O caminho curto mostrou 58 comandos com carga e 130 seletores. A escrita 0x10–0x13 envia 6D 86 00 00 para 1.000 Hz. A leitura 0x8C–0x93 alimenta as escritas 0x94–0x9B. A emulação de 0x5A produziu uma linha de 400 palavras de 16 bits com respostas sintéticas. A identificação de U3 e a ligação aos pads da FPGA seguem abertas. [Mapa de registradores](registradores.csv) · [Traços](../reconstruction/mcu/)

## Validação e limites

O ajuste de rotas usou 34 imagens públicas únicas e a v0.6 como controle adicional. Os três estágios acertaram diretamente 133, 214 e 265 de 269 pares publicados em relatórios de temporização. Os quatro desvios finais passam por LUTs F0F0 que copiam C. Os projetos com relatórios fazem parte do corpus. As contagens de FF coincidem nos três projetos com dados de área, em 7.011, 10.210 e 9.993. As contagens de RAM também coincidem. Nove instâncias de PLL publicadas conferem com os 45 enables e os 22 divisores ativos. A amostra testa partes do modelo. A equivalência funcional do aparelho permanece indeterminada. [Pares](../reconstruction/reference_paths.csv) · [Passagens](../reconstruction/timing_differences.csv) · [RAM](../reconstruction/memory_fit.csv) · [PLL](../reconstruction/pll_comparison.csv)

O TD 4.6.4 foi usado para leitura estática de números e primitivas. As licenças disponíveis estavam vencidas. A síntese com TD ficou bloqueada. O inventário da placa fornece componentes e posições estimadas. A pesquisa local encontrou lacunas de conectividade e de identificação dos componentes.

## Retomada

1. Começar em [cells.py](../tools/cells.py) e [les.csv](../reconstruction/v07/les.csv). A última inspeção encontrou 1.089 pares A55A/C33C em ripple L e 1.486 INIT 666A em ripple M. Testar a ordem de carry e os valores de entradas abertas no contador de 25 bits do projeto LED. Verificar o limite de 24.000.000 e a correspondência entre Q e somas. Repetir a análise no cone ADDRA da ROM nas duas revisões.
2. Cruzar domínios, DSP, IOB e pinos BG256 com projetos de referência e inventário. Rastrear SPI, aquisição, interleaving, decimação, trigger, SDRAM, arbitragem, DAC e ganho. A rodada F está parcial. A rodada G de experimentos diferenciais com Yosys e simulação está pendente.
3. Integrar SQLite, JSON de lógica, Verilog estrutural, GraphML, DOT, tabelas de barramentos e cobertura, diagramas e visualizador offline. Faltam esses entregáveis e a verificação final dos originais por [manifesto](../checkpoints/originais.sha256).

Os resultados já estão persistidos. Para regenerar a etapa de FF a partir dos arquivos locais, usar `python tools/cells.py > logs/A-cells.log 2>&1` na raiz. O histórico anterior inclui os caminhos das demais etapas.
