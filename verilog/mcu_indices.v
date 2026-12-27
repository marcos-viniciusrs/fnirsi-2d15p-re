// Behavioral reconstruction of MCU dispatcher 0x8C, not an FPGA placement.
// Input words are reconstructed after SPI byte assembly, MSB first.
module mcu_indices(
    input wire [31:0] a, b,
    input wire [7:0] mode428, base42b,
    output wire [31:0] w94, w98
);
    wire [31:0] center = mode428 != 2 && base42b >= 22 ? 32'd25000 : b;
    reg [31:0] delta, total, gap;
    integer i;
    always @* begin
        delta = center - a;
        total = center + a;
        gap = a - center;
        // At equality the first addition is still made.
        for (i=0; i<41; i=i+1)
            if (a >= center && (i == 0 || gap > i*50000))
                delta = delta + 32'd50000;
        for (i=0; i<40; i=i+1)
            if (total > 32'd50000)
                total = total - 32'd50000;
    end
    assign w94 = delta == 0 ? 0 : delta - 32'd1;
    assign w98 = total == 0 ? 0 : total - 32'd1;
endmodule
