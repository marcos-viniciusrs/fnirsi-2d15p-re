# MCU-POS-198-EXP

Patch experimental para o envio de posição temporal. Validado em emulação das APP 2.0, 2.6 e 2.7. A retenção de sinal foi observada na lógica reconstruída. O efeito no display e o uso de 199 como valor especial seguem em aberto.

## Evidências

O despacho de 0x09 usa S+0x2F e S+0x3DE. Quando o primeiro é diferente de zero e o segundo é zero, o bit 4 é ativado. O despacho de 0x1A divide a posição por um fator dependente de S+1. Em 2.7, o trecho 0x50D6–0x510B compara o resultado assinado com +199 se S+0x2F está ativo, satura os valores positivos acima desse limite e converte o resultado para sinal e magnitude. A magnitude negativa pode exceder 199.

Em [position.py](../../tools/position.py), o sinal x20y57.F6 combina 0x09[4] com magnitude ≥ 199. Nessa condição, os 31 bits de magnitude passam a 199 e a etapa de sinal mantém o valor anterior. Uma sequência de +198 para −199 pode deixar +199 na etapa seguinte. O patch [position.s](position.s) antecipa o limite em uma unidade para os dois sinais quando as condições de 0x09[4] são satisfeitas. Isso evita a condição de retenção com o custo de uma unidade em cada extremo. Quando S+0x3DE está ativo, mantém a regra antiga com limite positivo de 199. O caso em que os estados do MCU mudam entre envios de 0x09 e 0x1A exige análise adicional.

O [manifesto](manifest.json) inclui hashes completos, variantes por versão e bytes antes e depois. A substituição de 54 bytes em Thumb fica no BIN em 0x50C6 nas versões 2.0 e 2.6 e em 0x50D6 na 2.7. A FPGA mantém as LUTs originais.

## Testes e uso

Na raiz, executar `.venv/bin/python patches/mcu/test.py` com Clang e llvm-objcopy. A rotina valida os trechos, compila o código, emula o despacho de SPI e verifica a reversão byte a byte de cada APP. Os 660 casos de posição incluem 90 saídas alteradas e 570 preservadas. Os 2.220 casos de índices coincidiram com o modelo, com e sem patch. As respostas SPI são sintéticas. [Posições](position.csv) · [Índices](indices.csv)

Para uma cópia de APP, executar `python patches/mcu/apply.py reconstruction/diff/2.6.0.7.app pos.app`. Para reverter, executar `python patches/mcu/apply.py --reverse pos.app restaurada.app`. A ferramenta exige o hash exato e um novo arquivo de saída. O arquivo APP é intermediário. A integridade do pacote e a recuperação do dispositivo precisam de validação separada antes de qualquer teste físico.

Em bancada, após validar o pacote e a restauração, usar uma onda quadrada de 1 kHz com trigger de subida no CH1. Comparar primeiro a versão original e depois a experimental. Manter base de tempo e escala fixas. Registrar o movimento horizontal nas sequências +198→−199, −198→+199, ±200 e retorno ao zero, quando a interface permitir. Capturar 0x09 e 0x1A–0x1D em SPI com analisador lógico passivo e registrar a posição do marcador, a forma de onda e a estabilidade. Conferir se a tela ainda permite o deslocamento esperado. Verificar também o modo com 0x09[4] desativado.

## Índices de memória

Os comandos 0x8C–0x93 leem dois inteiros A e B em big endian. Em 2.7, o código em 0x5654 consulta S+0x428 e S+0x42B. Em 0x1C936 e 0x1C974 há cópias de S+2 e S+1 para esses campos. Se S+0x428 difere de 2 e S+0x42B ≥ 22, B é substituído por 25.000. O modelo [indices.py](indices.py) calcula as escritas little endian de 0x94 e 0x98 para os índices entre 0 e 2.000.000.

Para 0x94, a distância é B−A quando B>A, 50.000 quando B=A e (B−A) módulo 50.000 quando B<A. Para 0x98, a soma A+B acima de 2.000.000 perde 2.000.000. Entre 1 e 2.000.000 o resultado é o resto com múltiplos exatos representados por 50.000. Zero permanece zero. Ambos os valores positivos são decrementados uma vez antes de enviar. Exemplo de uso em terminal `python patches/mcu/indices.py 123456 456789 2 22`.

As constantes de indexação estão demonstradas no despacho. A associação com 10K, 100K ou 1M, o número de amostras por índice e os limites do controlador SDRAM exigem evidências adicionais. A frequência de atualização de 0x8C e as alterações de S+2 durante a seleção de profundidade são pontos de investigação.
