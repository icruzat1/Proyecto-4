`timescale 1ns/1ps
module tb;
 reg clk=0, select=0;
 wire [3:0] leds;
 always #20 clk=~clk;
 selftest_top dut(.i_Clk(clk),.i_Select(select),.o_LED(leds));
 initial begin
  wait(dut.finished); #1;
  if(leds !== 4'h0) $fatal(1,"low nibble %h",leds);
  select=1; #1;
  if(leds !== 4'h5) $fatal(1,"high nibble %h",leds);
  $display("PASS respuesta %h",dut.response); $finish;
 end
 initial begin #6000000; $fatal(1,"timeout"); end
endmodule
