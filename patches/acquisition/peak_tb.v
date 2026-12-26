module tb;
    reg clk=0,reset=1,valid=0,last=0;
    reg [7:0] sample;
    wire ready;
    wire [7:0] lo,hi;
    peak dut(clk,reset,valid,last,sample,ready,lo,hi);
    integer n,j,k,lower,upper,windows=0;
    task tick;
        begin
            #1 clk=1;
            #1 clk=0;
        end
    endtask
    initial begin
        tick;
        reset=0;
        for(n=1;n<=256;n=n*2) begin
            for(j=0;j<n;j=j+1) begin
                for(k=0;k<n;k=k+1) begin
                    valid=0;
                    last=1;
                    tick;
                    if(ready) $fatal;
                    valid=1;
                    sample=(j==k)?255:127;
                    last=k==n-1;
                    tick;
                    if(ready!==last) $fatal;
                end
                if(hi!==255 || lo!==(n==1?255:127)) $fatal;
                windows=windows+1;
            end
        end
        for(n=0;n<2000;n=n+1) begin
            lower=255;
            upper=0;
            for(j=0;j<1+n%101;j=j+1) begin
                sample=$urandom;
                if(sample<lower) lower=sample;
                if(sample>upper) upper=sample;
                last=j==n%101;
                tick;
            end
            if(lo!==lower || hi!==upper || !ready) $fatal;
            windows=windows+1;
        end
        $display("PASS %d janelas",windows);
        $finish;
    end
endmodule
