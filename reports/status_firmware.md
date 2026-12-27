# Estado das melhorias · 26/12/2026

| Trabalho | Entrega | Limite |
|---|---|---|
| DDS e sintonia | Editor, pacotes, simulação e emulação | Frequência real, ganho e offset físico |
| Trigger nos extremos | Clamp MCU e modelo saturado | Faixa reduzida e indicação de nível. Saturação em FPGA ainda sem patch |
| Normal e Roll | Patch FPGA restringe override a Auto | Persistência, holdoff, temporização e reação do display |
| Posição | Duas variantes independentes, em MCU e FPGA | Confirmação do significado da retenção de sinal |
| Profundidade | S+0, varredura de comandos, modelo de índices | Identificar consumidores locais e controlador antes de alterar limites |
| Pico e decimação | RTL de quatro entradas, síntese e simulação | Integração, largura de banda e temporização |
| Medições | 64 bits rastreados até o seletor de MISO | Janela de contagem, escala, medições de pulso único |
| Exportação | Decodificador de transações SPI e mapeamento 0x5A–5F | Formato dos dados e acesso físico |
| Comparação | Capstone, emulação de três versões, seis variantes anteriores | Identificação completa de funções e diferenças de UI pendentes |
| Novas funções | Edição de formas de onda, chirp e multitone | Modulação dinâmica, FFT, SCPI, protocolos, filtros, Bode e exportação bruta pendentes |

As 13 imagens são experimentais. Os hashes e resultados de validação estão em [builds.csv](builds.csv) e [legacy.csv](legacy.csv). Consulte [procedimentos de teste](bancada.md) e [detalhes técnicos](desenvolvimento.md).

[Rodadas 37–43](navigation.md) detalham o mapa DQ, os índices, os testes de profundidade e a divergência de um ciclo no display.
