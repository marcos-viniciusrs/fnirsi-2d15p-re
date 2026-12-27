## 43-RTL · Modelo de índices e consolidação · 2026-12-26 BRT

O modelo comportamental do despacho MCU reproduziu 756 pares de palavras observadas em Unicorn, 117 vetores distintos em Icarus. Consolidei os barramentos, o rastreio do menu e a divergência de fase em reports/navigation.md. Sem gravação ou geração de pacotes. Equivalência fora dos vetores não demonstrada.

- Arquivos — verilog/mcu_indices.v, patches/navigation/test_rtl.py, logs/43-rtl.log, checkpoints/37–43
- Próxima ação — Investigar x36y0.A0 e o estado de CS com referências de IOB e testar a janela 15–22 contra outro registrador conhecido. Seguir a origem de A[27] e os limites de endereço do controlador da SDRAM.
