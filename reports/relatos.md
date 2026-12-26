# FNIRSI 2D15P · relatos, versões e evidências

## Fabricante e versões

A FNIRSI documenta Roll, trigger Auto/Normal/Single e profundidades 10K, 100K e 1M. O manual descreve a seleção como capacidade de aquisição. A comparação deve medir a extensão recuperável, em amostras por canal, com a mesma base de tempo e taxa efetiva. [Manual, sistema horizontal](https://www.spy-shop.ro/media/custom/upload/Manual_utilizare_Osciloscop_digital_3_in_1_FNIRSI_2D15P_2_canale_multimetru_True_RMS_generator_DDS_10MHz_USB-C.pdf#page=45) · [Ficha técnica](https://www.fnirsi.com.cn/product/110.html)

O índice chinês de firmware menciona reset pelo watchdog após capturar a tela no osciloscópio e abrir a imagem no multímetro ou gerador, falhas de certas telas durante escrita SFC e melhorias de exibição. São correções anunciadas pelo fabricante. A versão exata de cada alteração permanece indeterminada. O caminho MCU de imagem 0x5A é um ponto de partida para a primeira, com a transição de interface ainda por rastrear. [Histórico oficial](https://www.fnirsi.com.cn/firmware/p/4.html)

O catálogo internacional e o [inventário de downloads](../logs/web/urls-D.txt) permitem comparar 1.2.0.6, 2.0.0.7, 2.6.0.7 e 2.7.0.7. As três últimas têm FPGA idêntica. O projeto de terceiros de Giray indica a imagem 2.7.0.7_260826 com CRC32 B43E8C2D para seus patches DMM. Há exemplos de REL e transmissão de leituras para PC. [FNIRSI](https://www.fnirsi.com/pages/manuals-firmwares?category=oscilloscope-multimeter) · [Giray](https://github.com/giray/fnirsi-2d15p-mod)

## Sintomas e rastreio

| Sintoma | Estado e teste discriminante |
|---|---|
| Salto de limiar 0x05 | Reproduzido no modelo local. No modo 00, T=7 dá 256 e T=8 dá 8 com estado anterior zero. No modo 01, T=255 dá 256. Conferir limites impostos pelo MCU antes de classificar o impacto físico. |
| Roll e perda da curva em Normal | Relatos trazidos na missão. x27y59.Q6 combina evento com a condição 0x01[4:0] ≥ 22 e 0x02[7] = 0. Comparar 21/22 com ambas as opções, registrando o evento, a escrita e a renovação da tela. |
| Profundidade sem efeito, posição 199 | Relatos trazidos na missão. Comparar 0x8C–0x9B, 0x1A–0x1D e 0x09[4] nas três opções, separando os limites de navegação dos de aquisição. |
| Pulsos isolados e perda de transientes | Relatos trazidos na missão. Variar a fase do pulso em relação ao zero de L125. Comparar presença na captura e contadores de medição antes de atribuir a falha à decimação. |
| Traço XY espúrio | O índice de busca de uma loja exibe um relato de linha entre quadrantes. Texto completo e revisão indisponíveis. Testar com duas senoides em quadratura e comparar a transição entre blocos de desenho. [Índice comercial](https://www.desertcart.ae/products/785302879-fnirsi-2d15p-100mhz-3-in-1-oscilloscope-multimeter-dds-signal) |

O [modelo de aquisição e trigger](aquisicao_trigger.md) e o [mapa MCU](registradores.csv) documentam as associações locais. A [análise com desmontagem](https://mysku.club/br/blog/aliexpress/770022.html) fornece uma referência visual de uma unidade. O acesso automatizado ao EEVblog foi bloqueado. As buscas no Reddit e GitHub ficaram inconclusivas para os sintomas de Roll e profundidade. A confirmação física e a comparação de revisões de placa continuam abertas.
