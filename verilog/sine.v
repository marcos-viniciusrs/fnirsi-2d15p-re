// Projeção lógica do conteúdo de ED 0x002B a partir de 0xA2F1B.
// Leitura combinacional para consulta. Latência física e destino em aberto.
module sine_image(input [9:0] address, output [8:0] word);
  reg [8:0] content[0:1023];
  initial $readmemh("verilog/sine.hex",content);
  assign word = content[address];
endmodule
