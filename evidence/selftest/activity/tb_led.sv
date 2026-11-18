`timescale 1ns/1ps
module tb_led;
  reg clk = 0;
  wire d1, d2;
  always #20 clk = ~clk;
  chip dut(.pin_15(clk), .pin_56(d1), .pin_57(d2));
  initial begin
    #20000;
    if ({d2,d1} !== 2'b00) $fatal(1, "Indicador prematuro");
    #29000000;
    if ({d2,d1} !== 2'b10) $fatal(1, "FAIL D1=%b D2=%b", d1, d2);
    $display("PASS D2 encendido tras 288 tramas internas, D1 apagado");
    $finish;
  end
endmodule
