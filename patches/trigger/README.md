# TRG-05-CLAMP-27

**Estado** — BIN experimental gerado, reversão exata, validação em Unicorn e Icarus. Acessibilidade dos extremos pela interface, temporização no hardware e integridade externa do pacote ainda por verificar.

O comparador de 0x05 tem dois pontos de descontinuidade. Em subida, T=7 exige 256 e T=8 exige 8. Na descida, T=247 com estado anterior zero exige 255 e T=248 exige 249. A histerese de sete códigos desaparece nos extremos. O limiar de 256 é inalcançável em oito bits. A [análise original](../../reports/aquisicao_trigger.md) detalha os controles e o pipeline. A [tabela de registradores](registers.csv) e os [bits de configuração](init.csv) foram extraídos dos cones do comparador, mux e evento. As 58 palavras INIT conferem bit a bit com o BIN. A avaliação do comparador usa LUTs e o mux FX0, sem carry. Os limites de entrada são os FFs do mux, o nível e os bits de controle estabilizados.

O controle 0x02[5:4] define a borda. O resultado de x5y57.Q0 passa pelo atraso x10y57.Q2 e pela detecção de borda x10y57.Q3. x27y59.Q6 combina a borda com a condição registrada em x26y53.Q1. Essa condição força o evento a cada ciclo com 0x01[4:0] ≥ 22 e 0x02[7] = 0. A supressão do disparo por limiar nessa faixa exige uma intervenção distinta. Os três consumidores diretos são x25y57.B4, x26y53.C0 e x26y56.D1. A identificação dos modos no aplicativo continua em aberto.

## Mitigação no MCU

O patch troca 34 bytes nos offsets 0x49FA e 0x5998 do BIN 2.7.0.7. O despacho de 0x05 escolhe S+0x18 quando S+0x2F é diferente de zero, senão S+0x42A. Os dois caminhos aplicam min(247,max(8,T)) antes de escrever no SPI. O laço de espera continua testando o bit 3 em [r5], agora com uma leitura por iteração. O patch conserva a quantidade de bytes e a seção FPGA, inclusive seus CRCs. A indicação do nível pode divergir do valor transmitido. A limitação também atinge os modos 10 e 11, que originalmente usam T|1. A faixa excluída tem 16 códigos. O [manifesto](manifest.json) contém os bytes, as máscaras de alteração e os hashes. O [ensaio](test.log) cobriu 512 combinações de nível e caminho, mais 510 comparações dos demais seletores com RAM sintética.

## Alternativa na FPGA

O modelo [saturado](saturated.v) conserva T em subida, com max(0,T−7) no estado alto, e usa min(255,T+8) ou min(255,T+1) em descida. Em T=0 na subida, a amostra sempre satisfaz o limite. Em T=255 na descida, ambos os limites coincidem. A [simulação](sim.log) verificou 524.288 transições. A saturação altera 4.035 e a limitação no MCU altera 4.490. Ambas conservam o intervalo 8–247. A saturação conserva também os modos 10/11.

A [varredura](mutations.csv) avaliou 640 inversões unitárias de INIT no cone de próximo estado. A melhor troca, CCC6 → CCC4 em x7y56.F2, ainda diverge em 1.987 transições. Em T=0 o limiar passaria de 249 para 121. A [verificação](rejected.log) documenta a rejeição desse patch. A síntese do modelo exigiria uma solução de placement e roteamento ou uma busca com múltiplas LUTs.

## Reprodução na raiz do projeto

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools
python patches/trigger/cone.py
python patches/trigger/search.py
python patches/trigger/check_lut.py
.venv/bin/python patches/trigger/test.py
iverilog -g2012 -s saturated_tb -o patches/trigger/sim verilog/trigger26.v patches/trigger/saturated{,_tb}.v
vvp patches/trigger/sim
python patches/trigger/apply.py firmware/2D15P_V2.7.0.7_260826.bin patches/trigger/novo.bin
python patches/trigger/apply.py --reverse patches/trigger/novo.bin patches/trigger/restaurado.bin
```

O script exige o SHA-256 da versão original e cria arquivos novos. O ensaio físico depende de recuperação validada e de confirmação da aceitação do pacote. A comparação indicada é uma onda quadrada de 1 kHz em CH1, centrada em zero e com amplitude ajustada para atravessar o nível escolhido, em modo Normal. Registrar nível exibido, bytes SPI 0x02 e 0x05, estabilidade e número de disparos em subida e descida. Repetir com T entre 8 e 247 e nos extremos acessíveis. Usar uma base de tempo com 0x01[4:0] abaixo de 22 para isolar o comparador.
