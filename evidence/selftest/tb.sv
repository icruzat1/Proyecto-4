`timescale 1ns/1ps
module tb;
  reg clk=0; wire [3:0] leds;
  always #20 clk=~clk;
  selftest_top dut(.i_Clk(clk),.o_LED(leds));
  initial begin
    wait(dut.finished); #1;
    if (leds !== 4'b0010) $fatal(1, "FAIL led=%b tick=%d received=%h",leds,dut.tick,dut.received);
    $display("PASS leds=%b tick=%d response=%h", leds,dut.tick,dut.received);
    $finish;
  end
  initial begin #6000000; $fatal(1,"timeout"); end
endmodule
