# 2D15P MAIN V1.0 · R29 · KiCad 10

Abra `2D15P_R29.kicad_pro` com as bibliotecas locais na mesma pasta. Projeto de levantamento da placa principal. Não fabricar, soldar jumpers ou gravar o instrumento com base neste modelo. O esquema A2 é um mapa de terminais com referências sincronizadas. Os componentes ainda sem encapsulamento confiável permanecem nas fotos ou em desenho mecânico. A placa do multímetro foi preservada.

## Como comparar

No editor de PCB, use Aparência → Camadas. Ative Foto.Frente ou Foto.Verso e ajuste a opacidade das imagens em Objetos. O verso já está espelhado para observação de cima. As duas imagens são internas ao arquivo, com centro em (148, 92) mm e dimensões de 200 × 108 mm. Use o comparador em `../../pcb_analysis/registro29/comparar.html` para fundir as imagens e escolher um terminal. O controle de malha usa a origem de J1 na vista JTAG e a de J2 nas outras vistas.

| Camada | Conteúdo |
|---|---|
| User.1 / User.2 | Frente 00569 e verso 00811 registrados |
| User.3 | 377 candidatos a via, sem furação |
| User.4 / User.5 | 17 trechos frontais e 15 traseiros observados parcialmente |
| User.6 | Referências mecânicas, possíveis furos e J105 |
| B.Fab | Teclas e encoders aproximados |
| Edge.Cuts | Perímetro estimado, inclusive recorte inferior |

A revisão tem 35 footprints. O padrão de seis ilhas é JTAG. O outro conjunto é SWD com UART. Todos compartilham a referência de coordenadas e cada terminal aparece nas duas faces por ser passante. Adotei como pino 1 a ilha quadrada. Isso muda a numeração antiga de J1. Ordem vista da frente, da esquerda para a direita.

| Referência | Pinos | Serigrafia |
|---|---|---|
| J1 | 6 a 1 | 3V3 · TDI · TDO · TCK · TMS · GND |
| J2 | 1 a 4 | 3V3 · DIO · GND · CLK |
| J3 | 3 a 1 | TX · RX · GND |

J4 corresponde ao antigo J_TFT_40P. A marca à direita indica a orientação adotada, portanto T1 do guia corresponde à ilha 40 e T40 à ilha 1. TP1, TP2 e TP3 identificam +5V, −5V e REF vistos na serigrafia. O ponto de +3V permanece sem ilha confirmada. A designação dos BNC é provisória. O corpo do BNC, o diâmetro das ilhas e dos furos, os conectores FPC, os cristais, o contorno e as margens de montagem são aproximações. A marca branca da placa guia a orientação de U3, cujo modelo exato continua em aberto. As letras A/B de U4/U5 diferenciam os encapsulamentos, sem atribuir CH1 ou CH2.

## Qualidade do registro

O modelo usa passo nominal de 2,54 mm. Os 13 pontos apresentavam RMS de 1,569 mm na malha anterior. A projeção conjunta reduziu para 0,046 mm, com máximo de 0,071 mm. A correção local força a coincidência dos 13 centros. Em três furos externos ao ajuste, o erro final foi de 0,073 a 0,197 mm. Outros nove pontos usados no ajuste global apresentam máximo de 0,310 mm. Não há garantia de precisão em regiões sem controle.

A tabela guia_kicad.csv cruza 388 marcações com ilhas por componente e deixa os dois pontos CAL em aberto. Em U3, U4 e U5 o maior desvio ao longo da fileira ficou abaixo de 0,177 mm, para passo de 0,5 mm. A distância total ao centro chega a 0,711 mm porque algumas marcações ficam junto à extremidade da perna. As correspondências geométricas são hipóteses de localização.

## Rotas e limites elétricos

As 110 retas sintéticas de 24 grupos do gerador anterior foram retiradas. O CSV rotas.csv registra cada decisão, com as coordenadas antigas. Os trechos visíveis foram traçados entre pontos de interrupção fotográfica. Nenhum equivale a uma rede completa. O arquivo pares.csv reavalia todos os 1.062 pares antigos. Apenas 54 satisfazem os critérios novos com o mesmo parceiro. A busca em ambos os sentidos exige distância até 0,18 mm e contraste local de pelo menos 25 níveis nas duas faces. Os 377 candidatos incluem esses 54. O método também detecta reflexos e perde vias ocultas.

Os 250 furos especulativos do projeto anterior foram removidos. Nenhuma trilha de cobre foi criada. Os 751 terminais têm redes individuais, inclusive as abas MP1 e MP2. O DRC sem violações comprova a consistência geométrica sob as regras atuais. O ERC mantém 735 terminais sem conexão e 16 rótulos isolados. Não há declaração artificial de NC. O funcionamento de CLK, TX, RX e JTAG depende de validação elétrica. Para registrar medições, use uma cópia de pendencias.csv em outra pasta. O gerador recria os arquivos R29. Priorize primeiro CLK, TX, RX e DIO até U3, depois as quatro linhas JTAG até pontos intermediários acessíveis. Não presuma o destino pelas cores.

Os modelos FPC_6_MP12 e FPC_40_MP12 derivam dos footprints Hirose FH12 de Connector_FFC-FPC do projeto KiCad, com identificação separada das abas. Créditos aos autores das [bibliotecas KiCad](https://www.kicad.org/libraries/license/), CC BY-SA 4.0 com exceção KiCad.
