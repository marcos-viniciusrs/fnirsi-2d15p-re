module spi_bank_tb;
    reg clk=0;
    reg [7:0] addr,data;
    wire [458:0] q;
    reg [458:0] reference [0:2815];
    wire [31:0] position;
    spi_position stage(clk,q,position);
    task write_byte(input [7:0] a, input [7:0] d);
        begin addr=a; data=d; #1 clk=1; #1 clk=0; end
    endtask
    integer i;
    spi_bank dut(clk,addr,data,q);
    initial begin
        $readmemh("reconstruction/v07/spi_bank_vectors.hex",reference);
        for (i=0;i<2816;i=i+1) begin
            addr=i[7:0];
            case (i/256)
              0,10: data=0;
              1: data=255;
              default: data=1<<((i/256)-2);
            endcase
            #1 clk=1;
            #1 clk=0;
            if (i>=255 && q!==reference[i]) $fatal(1,"SPI bank mismatch %d",i);
        end
        $display("PASS SPI bank 459 FFs, 256 addresses, 2561 comparisons");
        write_byte('h1D,'h80);
        write_byte('h1A,198);
        write_byte('h09,16);
        write_byte('h1A,199);
        if (position!==32'h800000c6) $fatal(1,"198");
        write_byte('h1D,0);
        write_byte('h1A,200);
        if (position!==32'h800000c7) $fatal(1,"199 sign hold");
        write_byte('h09,0);
        if (position!==32'h800000c7) $fatal(1,"200 clamp");
        write_byte('hff,0);
        if (position!==32'd200) $fatal(1,"bypass");
        $display("PASS position pipeline and sign hold");
        $finish;
    end
endmodule
