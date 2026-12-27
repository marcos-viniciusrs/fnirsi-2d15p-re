## 42-BUS · Extensão de sinal e ensaio do anel · 2026-12-26 BRT

Na janela 15–22 de MISO, 0x8C–8F têm 28 fontes distintas e x27y41.Q5 ocupa os bits 27–31. 0x90–93 têm 21 fontes e zeros acima. As escritas 94 e 98 têm 21 FFs cada. Atualizei o modelo da soma para truncar a 32 bits antes da redução. Emulei o rascunho ring.s anterior apenas em memória. Em 216 pares, 191 diferem do despacho 2.7. Os três módulos são parâmetros de teste. Não há tamanho de anel confirmado nem novo pacote.

- Arquivos — patches/memory/pipeline/index_bus.{py,csv}, patches/navigation/{check_ring.py,ring_check.csv}, logs/42-*
- Próxima ação — Reproduzir o modelo do MCU em RTL e conferir com os vetores observados.
