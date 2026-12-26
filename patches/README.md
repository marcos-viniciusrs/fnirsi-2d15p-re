# FNIRSI 2D15P · Desenvolvimento experimental 2.7.0.7

O projeto usa o pacote original de 26/08/2026, 1.203.945 bytes, CRC32 B43E8C2D e SHA-256 f35ff1a06f6b295d22b8982c58bb6fc8a02228ff8927e32790f21219e11433ae. A compatibilidade dos pacotes completos se restringe a esse hash. [Tabela dos resultados](../reports/builds.csv) · [Registro de problemas](../reports/relatos.md) · [Mapa revisado](../reports/registradores_v34.csv)

## Imagens geradas

| Diretório em builds/ | Alteração | Estado |
|---|---|---|
| [dds-13](../builds/dds-13/) | ROM ED 0x002B em 0x10EF1B, fundamental e terceira harmônica de peso 0,5. | FPGA reconstruída, simulação de 1.024 endereços. |
| [dds-cal](../builds/dds-cal/) | Constante float64 em 0x4CF0. Calibração do divisor para 62,5 MHz nominal. | MCU reconstruído, emulação de 18 casos. |
| [position-fpga-exp](../builds/position-fpga-exp/) | LUTF0 e LUTG0 em x29y65, CCF0 → F0F0, mantém magnitude 199 e propaga o novo sinal. | FPGA reconstruída, 2.240 casos de lógica. |
| [position-exp](../builds/position-exp/) | Limite ±198 em Thumb quando S+2F ativo e S+3DE zero. | MCU reconstruído, emulação nas três revisões. |
| [trigger-exp](../builds/trigger-exp/) | Limite 8–247 no envio de 0x05. | MCU reconstruído, 512 casos, 510 regressões. |
| [normal-fpga-exp](../builds/normal-fpga-exp/) | Três PIPs e LUT x26y53.F1. Restringe a sobreposição do evento a Auto. | FPGA reconstruída, 128 combinações e 1.536 ciclos. |
| [combined-exp](../builds/combined-exp/) | DDS-13, DDS-FTW-CAL, MCU-POS-198-EXP e TRG-05-CLAMP-27. | Ensaio de composição. |

Cada pasta contém o BIN completo, APP e FPGA separadas, pacote ZIP e manifesto. O script [verify.py](verify.py) conferiu os 1.259 CRCs de frames e 118 CRCs ED de cada imagem. Também comparou ZIP, BIN, seções e reversão exata. Na emulação de 256 seletores por variante, somente os comandos esperados mudaram no cenário de teste. As respostas de periféricos foram sintéticas. A aceitação pelo atualizador, a recuperação e os efeitos físicos seguem em aberto. Os dois patches de posição são alternativas e devem ser avaliados separadamente.

## Editor e construção

Abra [editor.html](dds/editor.html), gere a onda, desenhe com o ponteiro ou altere as amostras individuais. Salve CSV ou HEX. O editor funciona localmente. O script aceita 1.024 amplitudes de 0 a 255 e empacota os nove bits MSB-first. Evite saturar a soma de centro e pico. Os pesos das harmônicas são normalizados pela soma dos módulos.

Na raiz do projeto, use um diretório novo para cada saída.

```bash
python patches/dds/editor.py extract original.csv
python patches/dds/editor.py import builds/onda --table onda.csv
python patches/dds/editor.py tones builds/tons --tone 1:1 --tone 3:0.5 --phase 45
python patches/dds/editor.py chirp builds/chirp
python patches/dds/editor.py triangle builds/triangular
.venv/bin/python patches/dds/tune.py builds/calibracao --clock 62500000
python patches/firmware.py verify builds/onda/pacote.zip
python patches/firmware.py apply input/2D15P_Firmware_V2.7.0.7.zip builds/novo builds/onda/patch.json
python patches/firmware.py reverse builds/novo/pacote.zip builds/restaurado builds/onda/patch.json
python patches/firmware.py lut firmware/2D15P_V2.7.0.7_260826.bin exemplo.json x29y65 2.LUTF0 0xf0f0
python patches/firmware.py arm firmware/2D15P_V2.7.0.7_260826.bin divisor.json 0x4cf0 676d2e2867c16d40 0000000065cd6d40
```

Os dois últimos comandos geram manifestos de edição manual. Para a correção de posição use a alteração conjunta de ambas as LUTs em [position_fpga.py](position_fpga.py). O motor rejeita sobreposição de bytes, incompatibilidade de hash e mudanças de tamanho. A composição aceita vários JSON depois do diretório de saída. Os CRCs de registros alterados são recalculados sobre os dados finais. O CRC32 e SHA-256 do manifesto servem para identificar arquivos. O ZIP conserva as entradas originais e gera os CRCs do contêiner. O comando reverse restitui o BIN original e recompõe o ZIP. Para restaurar o arquivo ZIP original, use a cópia em input/.

A tabela periódica permite formas arbitrárias, harmônicas, fase fixa, offset digital, chirp repetido e envelopes periódicos. A frequência de repetição permanece vinculada à palavra de sintonia. Para H3, uma fundamental acima de 10,416 MHz excederia Nyquist no modelo. A resposta analógica e a amplitude útil exigem medição. A UI identifica seno com código 0, e a forma substituída ocupa essa posição. Modulação independente, FSK/PSK com dados, burst controlado e sweep de disparo único exigem controle temporal do MCU ou FPGA. Resolução nominal do acumulador de 31 bits é 0,0291 Hz. A UI e o arredondamento do MCU limitam a resolução efetiva. [Mapeamento do gerador](https://github.com/dmitrkov/fnirsi-2d15p-custom-mod/blob/main/notes/findings.md)

## Ensaios e reprodução

```bash
python patches/dds/test.py
.venv/bin/python patches/dds/test_browser.py
.venv/bin/python patches/verify.py
.venv/bin/python patches/trigger/modes.py
python patches/trigger/consumers.py
python patches/trigger/normal_test.py
.venv/bin/python patches/mcu/depth.py
.venv/bin/python patches/mcu/diff.py
python patches/trigger/fit.py
python patches/acquisition/measure.py
.venv/bin/python patches/acquisition/image.py
python patches/acquisition/register_map.py
bash patches/acquisition/test.sh
python patches/acquisition/diagnostic.py patches/acquisition/diagnostic_example.csv
```

Os scripts usam os resultados existentes de reconstruction/, architecture/ e tools/. O editor, empacotador e diagnóstico básico usam Python padrão. A emulação exige Unicorn e Capstone. A síntese usa Yosys Anlogic e a simulação usa Icarus. O teste do editor usa Chromium e ChromeDriver. [Procedimento de bancada](../reports/bancada.md) · [Resultados funcionais](../reports/desenvolvimento.md)

## Versões 2.0 e 2.6

O [port.py](mcu/port.py) gera as variantes isoladas de MCU para os ZIPs oficiais de vendor/fnirsi/. A sintonia usa 0x4CE0, o limite de posição usa 0x50C6 e o clamp de trigger usa 0x49EA e 0x5988. A seleção depende do hash do pacote e dos bytes em cada local. Os seis BINs foram revertidos e conferidos com os originais. O trigger foi testado em 512 casos por versão e a sintonia em cinco frequências. Os testes de posição constam no módulo MCU. Os arquivos estão em builds/legacy/ e seus hashes em [legacy.csv](../reports/legacy.csv).

```bash
.venv/bin/python patches/mcu/port.py 2.6.0.7 trigger builds/novo-26
.venv/bin/python patches/mcu/port.py 2.6.0.7 trigger recuperado.bin --reverse builds/novo-26/pacote.zip
```

As versões anteriores requerem o pacote oficial correspondente à revisão do aparelho. O procedimento de bancada usa 2.7.0.7 como alvo principal.
