`timescale 1ns/1ps
module tb_fnirsi_2d15p_dds_spi;
    reg clk = 0;
    reg sclk = 1, cs_n = 1, mosi = 0;
    wire miso;
    wire [7:0] dac_out;
    wire [25:0] disp_out;

    fnirsi_2d15p_v07_top dut (
        .ref_clk_in(clk), .spi_sclk(sclk), .spi_cs_n(cs_n), .spi_mosi(mosi), .spi_miso(miso),
        .dac_out(dac_out), .adc_ch1a(8'd0), .adc_ch1b(8'd0), .adc_ch2a(8'd0), .adc_ch2b(8'd0),
        .disp_in(17'd0), .disp_out(disp_out)
    );

    always #8 clk = ~clk; // 62.5 MHz

    task spi_wr(input [7:0] addr, input [7:0] val);
        integer i;
        begin
            cs_n = 0; #20;
            for (i = 7; i >= 0; i = i - 1) begin
                sclk = 0; mosi = addr[i]; #10; sclk = 1; #10;
            end
            for (i = 7; i >= 0; i = i - 1) begin
                sclk = 0; mosi = val[i]; #10; sclk = 1; #10;
            end
            #20; cs_n = 1; #20;
        end
    endtask

    integer k, vmin, vmax;
    initial begin
        #10;
        // 1. Write 1 kHz MCU FTW 0x0000866D
        spi_wr(8'h10, 8'h6D); spi_wr(8'h11, 8'h86); spi_wr(8'h12, 8'h00); spi_wr(8'h13, 8'h00);
        spi_wr(8'h15, 8'hA5);
        if (dut.reg_dds_ftw !== 31'h0000866D || dut.reg_dds_amp !== 8'hA5) begin
            $display("FAIL SPI latch: ftw=%h amp=%h", dut.reg_dds_ftw, dut.reg_dds_amp);
            $finish(1);
        end
        $display("PASS SPI 1kHz FTW=0x%08h AMP=0x%02h", dut.reg_dds_ftw, dut.reg_dds_amp);

        // 2. Write fast FTW = 0x02000000 (64 samples/period) and full amp 0xFF
        spi_wr(8'h10, 8'h00); spi_wr(8'h11, 8'h00); spi_wr(8'h12, 8'h00); spi_wr(8'h13, 8'h02);
        spi_wr(8'h15, 8'hFF); spi_wr(8'h16, 8'h80);
        vmin = 255; vmax = 0;
        for (k = 0; k < 70; k = k + 1) begin
            @(posedge clk);
            if (k >= 5) begin
                if (dac_out < vmin) vmin = dac_out;
                if (dac_out > vmax) vmax = dac_out;
            end
        end
        $display("PASS DDS 64-pt sine sweep: min=%0d max=%0d (expected 0..253)", vmin, vmax);
        if (vmin != 0 || vmax < 252) $finish(1);
        $finish(0);
    end
endmodule
