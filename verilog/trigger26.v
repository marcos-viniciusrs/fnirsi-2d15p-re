// CLK3, stable control inputs. sample_q is the registered mux output.
// Compare and edge inputs are separated for exhaustive checking.
module trigger_logic(input [7:0] sample_q, threshold, input [1:0] mode,
    input prior, delayed, output next_state, pulse);
    reg [8:0] boundary;
    always @* case(mode)
        0: boundary = threshold<8 ? 9'd249+threshold : threshold-(prior?7:0);
        1: boundary = threshold>=248 ? 9'd1+threshold : threshold+(prior?1:8);
        default: boundary = threshold | 8'h01;
    endcase
    assign next_state = {1'b0,sample_q} >= boundary;
    assign pulse = mode[1] ? prior ^ delayed :
                   mode[0] ? delayed & ~prior : prior & ~delayed;
endmodule

module trigger26(input clk3, input [7:0] sample_q,threshold,input [1:0] mode,
    input [4:0] timebase,input inhibit_override,
    output reg state, delayed, edge_q, event_q);
    wire ns, pulse;
    reg override_q;
    trigger_logic u(sample_q,threshold,mode,state,delayed,ns,pulse);
    always @(posedge clk3) begin
        state <= ns;
        delayed <= state;
        edge_q <= pulse;
        override_q <= timebase>=22 && !inhibit_override;
        event_q <= edge_q | override_q;
    end
endmodule
