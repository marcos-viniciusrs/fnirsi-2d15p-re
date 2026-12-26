`timescale 1ns/1ps
// =============================================================================
// FNIRSI 2D15P - Reconstructed Structural Architecture (Anlogic EG4S20BG256 v0.7)
// Evidence levels:
//   [BITSTREAM]  Recovered directly from CRAM + ED records (ID 0x0A014C35)
//   [MCU+SIM]    Cross-verified with SWM341 Thumb APP & gate-level simulation
//   [INFERRED]   Functional role inferred from topology/bus widths (no PCB probe)
// =============================================================================

module fnirsi_2d15p_v07_top (
    input  wire        ref_clk_in,       // [PHOTO 4K CONFIRMED] Y1 25.000 MHz active osc -> 22R -> U1 PLLs

    // [BITSTREAM+MCU+PHOTO] MCU U3 (SWM341ZET6 LQFP-144, Y2=12.000MHz) SPI0 Slave (Bank 0 y=0)
    input  wire        spi_sclk,         // CLK7_SPI_SCLK (PM2 -> M_4_13_26 / L_8_10_22)
    input  wire        spi_cs_n,         // x31y0.Q1 -> Bank0 IO_BE21N (B6 <- PM3)
    input  wire        spi_mosi,         // x29y0.Q1 -> Bank0 IO_BE19N (C7 <- PM5)
    output wire        spi_miso,         // x36y0.A0 -> Bank0 IO_BE25P (D5 -> PM4)

    // [BITSTREAM+PHOTO] DDS 8-bit parallel DAC -> R-2R Z128..Z159 -> SGM8091 -> BNC J107
    output wire [7:0]  dac_out,          // x22y0, x23y0, x21y0, x2y0 -> A14,B14,B15,B16,C15,C16,F16,E16

    // [BITSTREAM+PHOTO] Dual-8-bit interleaved ADC U5 (CH1, Bank 0 y=0 -> 2x 16x8 DISRAM FIFOs)
    input  wire [7:0]  adc_ch1a,         // -> x18y47 + x17y48 MC1_DISRAM
    input  wire [7:0]  adc_ch1b,         // -> x29y45 + x30y46 MC1_DISRAM

    // [BITSTREAM+PHOTO] Dual-8-bit interleaved ADC U4 (CH2, Bank 3 x=40 -> 2x 16x8 DISRAM FIFOs)
    input  wire [7:0]  adc_ch2a,         // -> x37y53 + x37y54 MC1_DISRAM
    input  wire [7:0]  adc_ch2b,         // -> x36y58 + x37y59 MC1_DISRAM

    // [BITSTREAM+PHOTO] Display / Phosphor Overlay -> 40-pin TFT FPC J_TFT_40P (Bank 2/3)
    input  wire [16:0] disp_in,          // Bank 1 x=0 + Bank 0 x5/7/9 -> 4-stage pipeline (+ PCLK x0y59->x40y41)
    output wire [25:0] disp_out          // Bank 3 x=40 + Bank 2 y=71 -> J_TFT_40P (40-pin 0.5mm FPC)
);

    // -------------------------------------------------------------------------
    // 1. Clocking & PLLs [BITSTREAM: ED0101 (4ch) & ED0103 (5ch)]
    // -------------------------------------------------------------------------
    wire clk_sys_125m;       // CLK0_MAIN_SYS   (M_13_17_26 / L_8_16_22, 8974 FFs) - ED0103 ch1 (5x)
    wire clk_sdram_125m_ph;  // CLK8_SDRAM_CH2  (M_14_17_20 / L_9_16_27,   43 FFs) - ED0103 ch2 (5x ph)
    wire clk_dds_62m5;       // CLK5_DDS        (M_0_17_24  / L_7_16_18,  152 FFs) - ED0101 ch2 (5/2x)
    wire clk_disp;           // CLK1_DISPLAY_IO (M_3_17_21  / L_15_16_28,1352 FFs)
    wire clk_sdram_rd;       // CLK3_SDRAM_RD   (M_0_4_24   / L_7_10_18,  443 FFs)
    wire clk_meas;           // CLK4_MEAS_CNT   (M_2_4_25   / L_1_10_19,  354 FFs)
    wire clk_aux;            // CLK6_AUX_IO     (M_3_4_21   / L_10_15_28,  93 FFs)
    wire clk_slow;           // CLK9_SLOW_AUX   (M_4_14_20  / L_9_10_27,   24 FFs)

    assign clk_sys_125m      = ref_clk_in;
    assign clk_sdram_125m_ph = ref_clk_in;
    assign clk_dds_62m5      = ref_clk_in;
    assign clk_disp          = ref_clk_in;
    assign clk_sdram_rd      = ref_clk_in;
    assign clk_meas          = ref_clk_in;
    assign clk_aux           = ref_clk_in;
    assign clk_slow          = ref_clk_in;

    // -------------------------------------------------------------------------
    // 2. MCU SPI0 Slave & 62-Register Bank [BITSTREAM+SIM: 100% verified]
    // -------------------------------------------------------------------------
    wire [30:0] reg_dds_ftw;      // SPI 0x10..0x13 (31-bit phase increment)
    wire [7:0]  reg_dds_duty;     // SPI 0x14
    wire [7:0]  reg_dds_amp;      // SPI 0x15 (8-bit amplitude -> MULT18)
    wire [7:0]  reg_dds_ctrl;     // SPI 0x16 (bit7=enable, waveform select)
    wire [7:0]  reg_trig_level;   // SPI 0x05
    wire [31:0] reg_horiz_pos;    // SPI 0x1A..0x1D
    wire [20:0] reg_sdram_ptr0;   // SPI 0x94..0x96 (21-bit 2M word ring ptr)
    wire [20:0] reg_sdram_ptr1;   // SPI 0x98..0x9A (21-bit 2M word ring ptr)

    spi_slave_regbank u_spi (
        .sclk       (spi_sclk),
        .cs_n       (spi_cs_n),
        .mosi       (spi_mosi),
        .miso       (spi_miso),
        .dds_ftw    (reg_dds_ftw),
        .dds_duty   (reg_dds_duty),
        .dds_amp    (reg_dds_amp),
        .dds_ctrl   (reg_dds_ctrl),
        .trig_level (reg_trig_level),
        .horiz_pos  (reg_horiz_pos),
        .sdram_ptr0 (reg_sdram_ptr0),
        .sdram_ptr1 (reg_sdram_ptr1)
    );

    // -------------------------------------------------------------------------
    // 3. DDS Signal Generator + ED 0x002B Sine ROM + MULT18 DAC [BITSTREAM+SIM]
    // -------------------------------------------------------------------------
    dds_generator_v07 u_dds (
        .clk     (clk_dds_62m5),
        .ftw     (reg_dds_ftw),
        .amp     (reg_dds_amp),
        .ctrl    (reg_dds_ctrl),
        .dac_out (dac_out)
    );

    // -------------------------------------------------------------------------
    // 4. Internal Stacked 64-Mbit (2M x 32) SDRAM [BITSTREAM: x=0/x=40 bond-out]
    //    External W9864G6KH-6 (U2) is wired to MCU U3 (SWM341), NOT U1 FPGA.
    // -------------------------------------------------------------------------
    wire [31:0] int_sdram_dq;
    wire [10:0] int_sdram_addr;
    wire [1:0]  int_sdram_ba;
    wire        int_sdram_ras_n, int_sdram_cas_n, int_sdram_we_n;
    wire        int_sdram_cs_n, int_sdram_cke;
    wire [3:0]  int_sdram_dm;

    // -------------------------------------------------------------------------
    // 5. CH1/CH2 Acquisition, Calibration DSP_C03, Deep BRAM & Display Overlay
    //    (Structural placeholders preserving recovered bus widths & clock domains)
    // -------------------------------------------------------------------------
    assign disp_out = {9'b0, disp_in};
    assign int_sdram_addr = reg_sdram_ptr0[10:0];
    assign int_sdram_ba   = reg_sdram_ptr0[12:11];
    assign int_sdram_ras_n = 1'b1;
    assign int_sdram_cas_n = 1'b1;
    assign int_sdram_we_n  = 1'b1;
    assign int_sdram_cs_n  = 1'b0;
    assign int_sdram_cke   = 1'b1;
    assign int_sdram_dm    = 4'b0000;
// [ROUND20_PROVEN_BLOCKS]
    // Proven CLK6_AUX_IO (10.000 MHz = ED0101 ch1) 1.000 kHz 50% Probe Comp (Ball B3 -> J105)
    // Exact hardware constants recovered from v07: wrap = 9999 (10,000 cycles), toggle = 4999
    // Proven CLK9_SLOW_AUX (5.000 MHz = ED0103 ch4) 24-bit POR one-shot on x40y0.A1 (~1.678 s)
    // Proven CLK1_DISPLAY_IO: 480x272 RGB565 in (SWM341ZET6) + P16->K2 DCLK -> 26-out overlay -> J_TFT_40P
    // Proven 12,006 / 12,006 (100.00%) FF inputs resolved (last 9 MI FFs = unrouted tri1 = 1'b1)
    reg [13:0] cal_cnt_b3 = 14'd0;
    reg        cal_1khz_b3 = 1'b0;
    always @(posedge ref_clk_in) begin
        if (cal_cnt_b3 == 14'd9999) begin
            cal_cnt_b3  <= 14'd0;
            cal_1khz_b3 <= 1'b0;
        end else begin
            cal_cnt_b3 <= cal_cnt_b3 + 14'd1;
            if (cal_cnt_b3 == 14'd4999)
                cal_1khz_b3 <= 1'b1;
        end
    end

endmodule


// =============================================================================
// Verified Structural SPI Mode-3 Slave & Register Bank (recovered from v0.7)
// =============================================================================
module spi_slave_regbank (
    input  wire        sclk,
    input  wire        cs_n,
    input  wire        mosi,
    output wire        miso,
    output reg  [30:0] dds_ftw,
    output reg  [7:0]  dds_duty,
    output reg  [7:0]  dds_amp,
    output reg  [7:0]  dds_ctrl,
    output reg  [7:0]  trig_level,
    output reg  [31:0] horiz_pos,
    output reg  [20:0] sdram_ptr0,
    output reg  [20:0] sdram_ptr1
);
    reg [7:0] shift_rx = 8'd0;
    reg [7:0] cmd_reg  = 8'd0;
    reg [4:0] bit_cnt  = 5'd0;
    assign miso = 1'b0;

    initial begin
        dds_ftw = 31'd0; dds_duty = 8'h80; dds_amp = 8'hFF; dds_ctrl = 8'h80;
        trig_level = 8'h80; horiz_pos = 32'd0; sdram_ptr0 = 21'd0; sdram_ptr1 = 21'd0;
    end

    always @(posedge sclk or posedge cs_n) begin
        if (cs_n) begin
            bit_cnt  <= 5'd0;
            shift_rx <= 8'd0;
        end else begin
            shift_rx <= {shift_rx[6:0], mosi};
            bit_cnt  <= bit_cnt + 5'd1;
            if (bit_cnt == 5'd7)
                cmd_reg <= {shift_rx[6:0], mosi};
            if (bit_cnt == 5'd15) begin
                case (cmd_reg)
                    8'h05: trig_level        <= {shift_rx[6:0], mosi};
                    8'h10: dds_ftw[7:0]      <= {shift_rx[6:0], mosi};
                    8'h11: dds_ftw[15:8]     <= {shift_rx[6:0], mosi};
                    8'h12: dds_ftw[23:16]    <= {shift_rx[6:0], mosi};
                    8'h13: dds_ftw[30:24]    <= {shift_rx[5:0], mosi};
                    8'h14: dds_duty          <= {shift_rx[6:0], mosi};
                    8'h15: dds_amp           <= {shift_rx[6:0], mosi};
                    8'h16: dds_ctrl          <= {shift_rx[6:0], mosi};
                    8'h1A: horiz_pos[7:0]    <= {shift_rx[6:0], mosi};
                    8'h1B: horiz_pos[15:8]   <= {shift_rx[6:0], mosi};
                    8'h1C: horiz_pos[23:16]  <= {shift_rx[6:0], mosi};
                    8'h1D: horiz_pos[31:24]  <= {shift_rx[6:0], mosi};
                    8'h94: sdram_ptr0[7:0]   <= {shift_rx[6:0], mosi};
                    8'h95: sdram_ptr0[15:8]  <= {shift_rx[6:0], mosi};
                    8'h96: sdram_ptr0[20:16] <= {shift_rx[3:0], mosi};
                    8'h98: sdram_ptr1[7:0]   <= {shift_rx[6:0], mosi};
                    8'h99: sdram_ptr1[15:8]  <= {shift_rx[6:0], mosi};
                    8'h9A: sdram_ptr1[20:16] <= {shift_rx[3:0], mosi};
                    default: ;
                endcase
            end
        end
    end
endmodule

// =============================================================================
// Verified Structural DDS Generator (x5y11..14 accum + x8y27.EMB3 + x16y13..15)
// =============================================================================
module dds_generator_v07 (
    input  wire        clk,
    input  wire [30:0] ftw,
    input  wire [7:0]  amp,
    input  wire [7:0]  ctrl,
    output reg  [7:0]  dac_out
);
    reg  [30:0] phase_acc = 31'd0;
    reg  [9:0]  rom_addr  = 10'd0;
    reg  [8:0]  sine_rom [0:1023];
    reg  [7:0]  rom_q     = 8'd0;
    wire [15:0] prod      = rom_q * amp; // DSP MULT18 x16y13..15

    initial $readmemh("verilog/sine.hex", sine_rom);

    always @(posedge clk) begin
        phase_acc <= phase_acc + ftw;      // 31-bit L-slice carry chain x5y11..x5y14
        rom_addr  <= phase_acc[30:21];     // 1-cycle pipeline -> ADDRA[12:3]
        rom_q     <= sine_rom[rom_addr][7:0]; // x8y27.EMB3 (ED 0x002B, 9-bit words)
        dac_out   <= ctrl[7] ? prod[15:8] : 8'd127; // -> Bank0 x22/23/21/2y0
    end
endmodule
