`timescale 1ns/1ps
module tb;
reg clk = 0;
wire led1, led2, led3, led4;
always #20 clk = ~clk;
chip dut(.pin_15(clk), .pin_56(led1), .pin_57(led2), .pin_59(led3), .pin_60(led4));
initial begin
 #5500000;
 $display("RESULT D1=%b D2=%b D3=%b D4=%b", led1,led2,led3,led4);
 if ({led2,led1} !== 2'b10) $fatal(1, "FAIL post-route");
 $finish;
end
endmodule
