`timescale 1ns/1ps
module tb;
  reg clk = 0;
  wire [3:0] leds;
  integer inject_tick = -1;
  integer expected = 0;
  selftest_top dut(.i_Clk(clk), .o_LED(leds));
  always #20 clk = ~clk;
  initial begin
    if ($value$plusargs("tick=%d", inject_tick)) begin
      if (!$value$plusargs("expected=%d", expected)) $fatal(1, "missing expected");
      wait(dut.tick == inject_tick && dut.phase == 1278);
      force dut.received = 8'hff;
      @(posedge clk); #1;
      release dut.received;
    end
  end
  initial begin
    wait(dut.finished); #1;
    if (leds !== expected[3:0]) $fatal(1, "FAIL leds=%b expected=%b", leds, expected[3:0]);
    $display("PASS leds=%b injected_tick=%0d", leds, inject_tick);
    $finish;
  end
  initial begin #6000000; $fatal(1,"timeout"); end
endmodule
