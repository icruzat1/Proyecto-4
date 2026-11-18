`timescale 1ns/1ps
module tb;
 reg clk=0; wire [3:0] leds; wire tx; reg [7:0] received; integer i;
 always #20 clk=~clk;
 selftest_top dut(.i_Clk(clk),.o_LED(leds),.o_UART_TX(tx));
 initial begin
  wait(dut.finished); repeat(2) begin
   @(negedge tx); #13020;
   for(i=0;i<8;i=i+1) begin received[i]=tx; #8680; end
  end
  $display("UART byte=%h leds=%b",received,leds);
  if(received !== 8'haf || leds !== 4'hf) $fatal(1,"FAIL UART");
  $finish;
 end
 initial begin #6000000; $fatal(1,"timeout");end
endmodule
