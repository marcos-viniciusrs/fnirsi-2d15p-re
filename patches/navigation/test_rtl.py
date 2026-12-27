"""Reproduz as saídas originais Thumb usando o modelo Verilog, sem o rascunho."""
import csv,subprocess,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
def vectors():
    for name,keys in [('indices','A B mode428 base42b SPI94 SPI98'),
                      ('ring_check','A_signed B mode base stock94 stock98')]:
        with (here/(name+'.csv')).open() as f:
            for row in csv.DictReader(f):
                yield ''.join(f'{int(row[k]) & 0xffffffff:08x}' for k in keys.split())
def main():
    rows=list(vectors())
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        (work/'cases.hex').write_text('\n'.join(rows)+'\n')
        (work/'tb.v').write_text("""
module tb;
reg [191:0] cases_mem[0:N-1];
reg [31:0] a,b,m,t,x,y;
wire [31:0] u,v;
integer i;
mcu_indices dut(a,b,m[7:0],t[7:0],u,v);
initial begin
    $readmemh("cases.hex",cases_mem);
    for(i=0;i<N;i=i+1) begin
        {a,b,m,t,x,y}=cases_mem[i];
        #1;
        if ({u,v} !== {x,y}) $fatal(1,"case %d",i);
    end
end
endmodule
""".replace('N',str(len(rows))))
        subprocess.run(['iverilog','-g2012','-o','sim',here.parents[1]/'verilog/mcu_indices.v','tb.v'],cwd=work,check=True)
        subprocess.run(['vvp','sim'],cwd=work,check=True)
    print(len(rows),'pares Thumb reproduzidos,',len(set(rows)),'vetores RTL distintos')
if __name__=='__main__':main()
