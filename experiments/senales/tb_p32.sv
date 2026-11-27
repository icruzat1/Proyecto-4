`timescale 1ns/1ps
module tb_p32;
  reg clk=0, rst_n=1, valid=0;
  reg [7:0] p=0;
  wire [4:0] flags;
  p32 dut(clk,rst_n,valid,p,flags);
  always #5 clk=~clk;
  integer fd, rc, code, val, ref_flags, count=0;
  reg [4:0] last_flags=0;
  string vector;
  initial begin
    if (!$value$plusargs("VECTOR=%s",vector)) $fatal;
    fd=$fopen(vector,"r"); if (fd==0) $fatal;
    while (!$feof(fd)) begin
      rc=$fscanf(fd,"%d %d %d\n",code,val,ref_flags);
      if (rc==3) begin
        @(negedge clk); rst_n=(code!=0); valid=(code==2); p=val;
        @(posedge clk); #1;
        if (flags!==ref_flags[4:0]) $fatal(1,"fila %0d precio %0d flags %0d esperados %0d",count,p,flags,ref_flags);
        count=count+1;
      end
    end
    $display("PASS %0d ciclos comparados", count); $finish;
  end
endmodule
