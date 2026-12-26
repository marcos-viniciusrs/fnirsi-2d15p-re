# Reconstrução funcional · rodada 34

## Trigger e Roll

A tabela de nomes em VA 0x59FB0 e o desenho do status em VA 0x2C5B6 vinculam S+2 aos modos Auto, Normal e Single, nessa ordem. O despacho em 0x4B4E leva o índice a 0x02[7:6]. O despacho 0x3EF6 envia S+1 nos cinco bits baixos de 0x01, com S+0 deslocado cinco posições. A FPGA captura só os cinco baixos.

Em 192 cenários de emulação e avaliação da malha, a condição de override ocorre em Auto e Normal para índices 22–31. Single impede o override. A mudança de S+0 entre zero e um preservou o resultado. A associação a Roll na interface e o desaparecimento de curvas requerem seguir os estados posteriores. [Cenários](../patches/trigger/modes.csv)

Em CLK3, x27y59.Q6 recebe o OR da borda e do override. A saída x26y53.F0 habilita uma captura de 21 FFs, cada um com LUT F0CC, realimentação em B e dado em C. A habilitação exige evento, x26y55.Q3 ativo e cinco sinais de estado em zero (x25y57.Q3, x25y56.Q0, x25y56.Q1, x26y57.Q1 e x27y56.Q6). O reset síncrono x25y57.F6 é comum. Dois bits capturados aparecem em 0x93, nos índices 2 e 4 da lista de estágios TX anterior à serialização. Os demais dois consumidores do evento alteram lógica de estado. O teste percorreu 256 combinações locais. [Captura](../patches/trigger/capture.csv) · [Teste](../logs/34-consumers.log)

O comparador tem descontinuidades em 0x05. A busca de uma única saída LUT com tabela livre em 24 pontos rejeitou todos os candidatos. Para a mitigação MCU e o modelo saturado, ver [trigger](../patches/trigger/README.md). A saturação efetiva em FPGA exige alterar múltiplas funções. A limitação no MCU também afeta os modos 10/11.

## Variante FPGA-NORMAL-EXP

Uma nova rota conecta x30y49.Q6 (0x02[6]) a x26y53.A1 via x29y55.W6BEG7 e x26y55.S2BEG7. Os três códigos de seleção têm correspondência estável nos projetos de referência. A LUT 0.LUT1 muda de 000F para 0005, exigindo também A=0 para a sobreposição. O modelo passou em 128 combinações e 1.536 ciclos. A comparação de toda a CRAM decodificada encontrou apenas os três novos seletores e a LUT prevista, sem alterar as origens anteriores. São oito bits de configuração e 21 bytes no BIN incluindo CRCs. O ensaio de temporização física e o efeito das condições adicionais de captura estão pendentes. [Patch](../builds/normal-fpga-exp/patch.json) · [Ciclos](../builds/normal-fpga-exp/events.csv)

## Posição e memória

A tela de seleção compara o byte S+0 com 0, 1 e 2 para destacar 10K, 100K e 1M, respectivamente. Os pontos de leitura em VA 0x21438, 0x21388 e 0x212DC ligam cada código ao texto. Nos 252 casos dos sete comandos principais, só 0x01 variou. A base 22 produziu 16, 36 e 56 em hexadecimal. A FPGA captura os bits 0–4 e os três valores produzem o mesmo índice 22. A varredura de 255 seletores em Normal também detectou apenas essa diferença. Alguns seletores não retornaram e 0x5A foi excluído. Isso indica um caminho sem efeito sobre a profundidade no banco SPI estudado. Outras rotinas podem aplicar limites no MCU. [Cenários](../patches/mcu/depth.csv) · [Varredura](../logs/35-depth-sweep.log)

A LUT x29y65.F4 selecionava o sinal anterior em magnitude ≥199 com 0x09[4] ativo. A mudança de CCF0 para F0F0 nos dois bancos preserva o bit novo em todos os estados. São oito bits de configuração e 12 bytes diferentes no BIN, contando os CRCs. A simulação extraiu o INIT do BIN final e verificou a magnitude e o sinal em 2.240 casos. O efeito sobre os 61 destinos de x29y65.Q4 e a hipótese de retenção intencional permanecem em aberto. [Manifesto](../builds/position-fpga-exp/patch.json)

A alternativa MCU limita a ±198. A investigação de índices em 2.0, 2.6 e 2.7 revelou uma substituição por 25.000 em condições de modo e base de tempo, com aritmética usando 50.000 e 2.000.000. As opções do menu ainda precisam ser associadas a essas constantes. [Emulação e modelos](../patches/mcu/README.md)

## Medições e TX

A ordem de seleção dos oito estágios de transmissão por x34y32.F7 é 0, 6, 5, 7, 1, 3, 2, 4, partindo do contador de seleção zerado e avançando por oito bordas. O resultado corresponde a MSB primeiro. Os pares 0x28–29, 0x2A–2B, 0x35–36 e 0x37–38 transportam os bits 31:16 de L225, L211, L160 e L177 respectivamente. Os dois contadores de cada par usam habilitações complementares. Todos têm reset síncrono relacionado a x27y39.Q6. O tamanho de 32 bits da cadeia de carry não determina a resolução da leitura. Faltam a identificação da janela e a conversão para unidades físicas. [Mapa de 64 bits](../patches/acquisition/measure.csv)

A série 0x5B–0x5F usa um ponteiro em S+3EC. O primeiro bloco ocupa 0–399, o segundo 400–799 e os três últimos comandos escrevem os bytes 800–802. Cada transação descarta duas respostas. O ramo ocorre após a captura de imagem. A função dos 803 bytes e o comportamento do TX sob transações prolongadas exigem teste adicional. [Traço](../patches/acquisition/image.json)

## Decimação

O modelo de Peak Detect usa quatro entradas paralelas de oito bits. Em 2.511 janelas simuladas, incluindo todos os deslocamentos de um impulso em janelas de tamanho 1 a 256 em potências de dois, o extremo foi conservado. A síntese Anlogic do bloco isolado gerou 130 AL_MAP_SEQ, 80 AL_MAP_ADDER e 135 AL_MAP_LUT de 1 a 4 entradas. A estimativa não inclui integração, temporização ou roteamento. Sem multiplicadores e sem BRAM no bloco. [RTL](../patches/acquisition/peak.v) · [Netlist](../patches/acquisition/peak4.json)

O resultado de 64 bits por janela exige dois acessos de 32 bits para cada conjunto de quatro entradas, se forem conservados todos os extremos. A capacidade teórica de 2²¹ palavras equivale a 2²⁰ janelas nesse formato, antes de reservas. A escolha da janela, o tratamento de calibração e a leitura do envelope no display ainda estão abertos. O modelo não foi integrado ao bitstream. 


## Diferenças entre APP

O levantamento Capstone de candidatos com PUSH incluindo LR e POP incluindo PC encontrou 226, 226 e 229 sequências. Entre 2.0 e 2.6 houve 76 coincidências exatas, 17 normalizadas e 41 similares. Entre 2.6 e 2.7 houve 72, 16 e 42. A normalização ignora endereços de chamadas e referências PC-relative. As sequências sem par incluem mudanças de layout e limites incertos. A entrada do despacho permaneceu em VA 0x14E68 nas três imagens. Os onze comandos emulados produziram os mesmos bytes no cenário testado. [Comparação](../patches/mcu/diff.csv) · [SPI](../patches/mcu/dispatch.csv)
