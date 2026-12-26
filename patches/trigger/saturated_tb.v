module saturated_tb;
    reg [255:0] vectors[0:2047];
    reg [7:0] sample_q,t;
    reg [1:0] m;
    reg p,d;
    wire ns,pulse,old,old_pulse,clamped,clamped_pulse;
    wire [7:0] tc = t<8 ? 8 : t>247 ? 247 : t;
    trigger_logic ref0(sample_q,t,m,p,d,old,old_pulse);
    trigger_logic ref1(sample_q,tc,m,p,d,clamped,clamped_pulse);
    trigger_saturated dut(sample_q,t,m,p,d,ns,pulse);
    integer i,j,limit,delta,clamp_delta;
    initial begin
        $readmemh("reconstruction/v07/trigger_vectors.hex",vectors);
        delta=0;
        clamp_delta=0;
        for (i=0;i<2048;i=i+1) begin
            {m,t,p}=i;
            case (m)
                0: limit = t-(p?7:0);
                1: limit = t+(p?1:8);
                default: limit = t|1;
            endcase
            if(limit<0) limit=0;
            if(limit>255) limit=255;
            for (j=0;j<256;j=j+1) begin
                sample_q=j;
                d=i[1];
                #1;
                if (old!==vectors[i][j] || ns!==(j>=limit) || pulse!==old_pulse || pulse!==clamped_pulse) $fatal(1,"mismatch %d %d",i,j);
                if (clamped!==vectors[{m,tc,p}][j]) $fatal(1,"clamp %d %d",i,j);
                if (old!==ns) delta=delta+1;
                if (old!==clamped) clamp_delta=clamp_delta+1;
                if (t>=8 && t<=247 && (old!==ns || old!==clamped)) $fatal(1,"interior");
                if (m>=2 && old!==ns) $fatal(1,"both edges");
            end
        end
        $display("PASS 524288 transicoes, diferencas saturacao %d, limite MCU %d",delta,clamp_delta);
        $finish;
    end
endmodule
