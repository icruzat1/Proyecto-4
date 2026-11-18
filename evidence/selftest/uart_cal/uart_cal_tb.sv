`timescale 1ns/1ps
module tb;
reg clk=0;wire tx,a,b,c,d;reg [7:0] value;integer i;
always #20 clk=~clk;
chip dut(.pin_15(clk),.pin_74(tx),.pin_56(a),.pin_57(b),.pin_59(c),.pin_60(d));
initial begin @(negedge tx); #156240; for(i=0;i<8;i=i+1) begin value[i]=tx; #104160; end
$display("UART=%h stop=%b",value,tx); if(value!==8'h55 || tx!==1) $fatal(1,"FAIL");$finish;end
initial begin #3000000;$fatal(1,"timeout");end
endmodule
