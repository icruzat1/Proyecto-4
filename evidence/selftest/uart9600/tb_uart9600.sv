`timescale 1ns/1ps
module tb;
 reg clk=0; wire [3:0] leds; wire tx; reg [7:0] received; integer i;
 always #20 clk=~clk;
 selftest_top dut(.i_Clk(clk),.o_LED(leds),.o_UART_TX(tx));
 initial begin
  wait(dut.finished); wait(dut.uart_bit == 12); @(negedge tx); #156240;
  for(i=0;i<8;i=i+1) begin received[i]=tx; #104160; end
  $display("UART byte=%h leds=%b stop=%b",received,leds,tx);
  if(received !== 8'haf || leds !== 4'hf || tx !== 1) $fatal(1,"FAIL UART");
  $finish;
 end
 initial begin #12000000; $fatal(1,"timeout");end
endmodule
