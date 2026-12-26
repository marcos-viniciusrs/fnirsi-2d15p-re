module trigger26_tb;
    reg [255:0] vectors[0:2047];
    reg edges[0:15];
    reg [7:0] sample_q,t;
    reg [1:0] m;
    reg p,d;
    wire ns,pulse;
    trigger_logic dut(sample_q,t,m,p,d,ns,pulse);
    integer i,j;
    initial begin
        $readmemh("reconstruction/v07/trigger_vectors.hex",vectors);
        $readmemh("reconstruction/v07/trigger_edges.hex",edges);
        for(i=0;i<16;i=i+1) begin
            {m,d,p}=i; #1;
            if(pulse!==edges[i]) $fatal(1,"edge %d",i);
        end
        for(i=0;i<2048;i=i+1) begin
            {m,t,p}=i;
            for(j=0;j<256;j=j+1) begin
                sample_q=j; #1;
                if(ns!==vectors[i][j]) $fatal(1,"mode %d threshold %d prior %d sample %d",m,t,p,j);
            end
        end
        $display("PASS trigger 524288 transitions and 16 edge cases");
        $finish;
    end
endmodule
