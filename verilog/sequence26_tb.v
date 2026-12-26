module sequence26_tb;
    reg [28:0] seq[0:1791];
    reg [7:0] sample_q,threshold;
    reg [1:0] mode;
    reg [4:0] timebase,expected;
    reg inhibit,clk=0;
    wire state,delayed,edge_q,event_q;
    trigger26 dut(clk,sample_q,threshold,mode,timebase,inhibit,state,delayed,edge_q,event_q);
    integer i;
    initial begin
        $readmemh("reconstruction/v07/trigger_sequence.hex",seq);
        for(i=0;i<1792;i=i+1) begin
            if (i%64==0) {dut.state,dut.delayed,dut.edge_q,dut.override_q,dut.event_q}=0;
            {sample_q,threshold,mode,timebase,inhibit,expected}=seq[i];
            #1 clk=1;
            #1 clk=0;
            if ({state,delayed,edge_q,dut.override_q,event_q}!==expected) $fatal(1,"pipeline mismatch %d",i);
        end
        $display("PASS 1792 CLK3 cycles, 5 FFs");
        $finish;
    end
endmodule
