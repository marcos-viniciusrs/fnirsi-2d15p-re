`timescale 1ns/1ps
module b3_tb;
    reg clk = 0;
    wire level;
    reg [14:0] expected [0:32767];
    integer i;
    b3_divider dut(clk, level);
    initial begin
        $readmemh("reconstruction/v07/b3_next.hex", expected);
        for (i=0; i<32768; i=i+1) begin
            {dut.count,dut.level} = i[14:0];
            #1 clk=1;
            #1 clk=0;
            if ({dut.count,level} !== expected[i]) $fatal(1,"Mismatch %h",i);
        end
        $display("PASS B3: 32768 transitions");
        $finish;
    end
endmodule
