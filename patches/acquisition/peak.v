// Uma janela termina na amostra marcada por last. Valid pode ficar baixo entre amostras.
module peak(input wire clk, reset, valid, last, input wire [7:0] sample,
            output reg ready, output reg [7:0] minimum, maximum);
    reg active;
    reg [7:0] lo, hi;
    wire [7:0] low_next = !active || sample < lo ? sample : lo;
    wire [7:0] high_next = !active || sample > hi ? sample : hi;
    always @(posedge clk) begin
        if (reset) begin
            active <= 0;
            ready <= 0;
            minimum <= 0;
            maximum <= 0;
        end else begin
            ready <= valid && last;
            if (valid) begin
                lo <= low_next;
                hi <= high_next;
                active <= !last;
                if (last) begin
                    minimum <= low_next;
                    maximum <= high_next;
                end
            end
        end
    end
endmodule

module peak4(input wire clk,reset,valid,last,input wire [31:0] samples,
             output wire [31:0] minimum,maximum,output wire ready);
    wire [3:0] flags;
    genvar i;
    generate for(i=0;i<4;i=i+1) begin: channel
        peak p(clk,reset,valid,last,samples[8*i+:8],flags[i],minimum[8*i+:8],maximum[8*i+:8]);
    end endgenerate
    assign ready = &flags;
endmodule
