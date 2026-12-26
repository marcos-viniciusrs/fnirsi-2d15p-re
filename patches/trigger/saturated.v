// Modelo de substituição de trigger_logic. Latência do pipeline externo preservada.
module trigger_saturated(input [7:0] sample_q, threshold,
    input [1:0] mode, input prior, delayed, output next_state, pulse);
    reg [7:0] bound;
    wire [8:0] plus = {1'b0,threshold} + (prior ? 9'd1 : 9'd8);
    always @* case (mode)
        0: bound = !prior ? threshold : threshold < 7 ? 0 : threshold - 7;
        1: bound = plus[8] ? 8'hff : plus[7:0];
        default: bound = threshold | 8'h01;
    endcase
    assign next_state = sample_q >= bound;
    assign pulse = mode[1] ? prior ^ delayed :
                   mode[0] ? delayed & ~prior : prior & ~delayed;
endmodule
