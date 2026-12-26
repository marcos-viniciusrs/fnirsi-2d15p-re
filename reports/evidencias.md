# FNIRSI 2D15P | Evidências da revisão v0.7

O arquivo FPGA_2D15P_v0.7.bin é uma cópia literal da seção do pacote. Uso para análise offline. Não foi testado como atualização independente.

## Reprodução

Execute `python3 conferir.py 2D15P_Firmware_V2.7.0.7.zip` em pasta vazia com o script e o ZIP original. Requer apenas a biblioteca padrão. Recria o CSV e a seção FPGA. O script verifica esta versão específica.

SHA-256 do BIN completo
`f35ff1a06f6b295d22b8982c58bb6fc8a02228ff8927e32790f21219e11433ae`

O descritor a partir de 0x002C contém FPGA_2D15P_v0.7(251118).bin. Os três inteiros little-endian em 0x004C indicam início 0x6C000, tamanho 0xB9EE9 e fim inclusivo 0x125EE8. A aplicação começa em 0x1000.

## Dentro da seção FPGA

- 0x20 contém CC55AA33. O comando F0 indica 0A014C35. C7 indica 0x04EB quadros de 0x01E8 bytes de dados. C8 contém 0x480.
- Desde 0x84, 1259 unidades de 494 bytes passam no CRC-16/BUYPASS, incluindo prefixo de quatro bytes e CRC. A primeira começa por ECF004EB.
- Desde 0x97E11, 118 registros ED com passo de 1162 bytes. O CRC cobre cabeçalho de 4 bytes e dados de 1152 bytes. Seguem 2 bytes de CRC e 4 de separação. Somente 0x002B, 0x0101 e 0x0103 têm conteúdo diferente de zero. Memória inicializada com zeros também pode estar em uso. Os dois últimos registros não foram interpretados.
- 0xB95AD contém F70000040000E8AA. A seção preserva o preenchimento final.
- ED00002B começa em 0xA2F17. Seus dados começam em 0xA2F1B (0x10EF1B no pacote BIN). Lendo MSB primeiro em grupos de 9 bits, os valores coincidem com round(127 + 127 sen(2πi/1024)). O índice lógico tem 10 bits. A configuração das portas físicas da RAM e o destino dos valores exigem o roteamento.

## Código ARM Thumb no BIN completo

Offsets em bytes a partir do início do BIN, sem assumir a base de execução. 0x3E68 inicia o despachante. Em 0x3E90–0x3EA4 o código limpa o bit 3 de 0x40004000 e escreve o seletor em 0x40044004. Consulta o bit 3 de 0x40044008 e lê 0x40044004. A sequência se parece com uma transação serial com seleção ativa baixa. Não foi confirmado o periférico.

A rotina 0x7D24 recebe B em R0 e D em R1. O seletor inicial já foi enviado pelo chamador. Os offsets das escritas de dados são 0x7D36, 0x7DBC, 0x7E2E e 0x7E8E. Entre elas há escritas de B+1, B+2 e B+3 em 0x7D96, 0x7E0A e 0x7E6C. São instruções STR com valores de dados limitados a um byte. As chamadas localizadas são:

| Offset BL | B | Faixa lógica |
|---|---|---|
| 0x49B8 | 0x10 | 0x10–0x13 |
| 0x5110 | 0x1A | 0x1A–0x1D |
| 0x595E | 0x94 | 0x94–0x97 |
| 0x7D08 | 0x98 | 0x98–0x9B |

Não há atribuição comprovada dessas faixas a parâmetros específicos. Para verificar o destino, correlacionar as transações com os pinos de U1 e U3 e observar se os índices aparecem ao variar um ajuste por vez.

## Referências
- Inventario_2D15P.csv do projeto da placa, U1 a U5. As identificações de U4 e U5 são estimativas.
- https://github.com/mmicko/prjtang/blob/master/docs/architecture/bitstream_format.rst
- https://media.digikey.com/pdf/Data%20Sheets/Winbond%20PDFs/W9864G6KH_RevA01.pdf#page=5
