`timescale 1ns/1ps

// La red sintetizada debe aceptar pulsaciones sucesivas antes de recibir el primer precio.
module tb_selector4_interaccion;
  reg clk = 0, cs_n = 1, sclk = 0, mosi = 0;
  reg [3:0] switches = 0;
  wire miso, led1, led2, led3, led4;
  wire [6:0] seg1, seg2;
  always #20 clk = ~clk;

  chip dut(.pin_15(clk), .pin_65(cs_n), .pin_62(sclk), .pin_64(mosi),
           .pin_63(miso), .pin_53(switches[0]), .pin_51(switches[1]),
           .pin_54(switches[2]), .pin_52(switches[3]), .pin_56(led1),
           .pin_57(led2), .pin_59(led3), .pin_60(led4),
           .pin_3(seg1[0]), .pin_4(seg1[1]), .pin_93(seg1[2]), .pin_91(seg1[3]),
           .pin_90(seg1[4]), .pin_1(seg1[5]), .pin_2(seg1[6]),
           .pin_100(seg2[0]), .pin_99(seg2[1]), .pin_97(seg2[2]),
           .pin_95(seg2[3]), .pin_94(seg2[4]), .pin_8(seg2[5]), .pin_96(seg2[6]));

  task check(input [3:0] expected);
    begin
      if ({led4, led3, led2, led1} !== expected)
        $fatal(1, "LED inesperado: %b, esperado %b", {led4, led3, led2, led1}, expected);
      case (expected)
        1: if (seg1 !== 7'b1111111 || seg2 !== 7'b0001000)
             $fatal(1, "Display A incorrecto");
        2: if (seg1 !== 7'b0010010 || seg2 !== 7'b0100100)
             $fatal(1, "Display S2 incorrecto");
        4: if (seg1 !== 7'b0010010 || seg2 !== 7'b0110000)
             $fatal(1, "Display S3 incorrecto");
        8: if (seg1 !== 7'b0010010 || seg2 !== 7'b0011001)
             $fatal(1, "Display S4 incorrecto");
        default: $fatal(1, "Selección inválida");
      endcase
    end
  endtask

  task press(input [3:0] value, input [3:0] expected);
    begin
      switches = value;
      #30000;
      check(expected);
      switches = 0;
      #30000;
      check(expected);
    end
  endtask

  integer b;
  reg [7:0] received;
  initial begin
    #40000;
    check(1);
    press(2, 2);
    press(4, 4);
    press(8, 8);
    press(1, 1);
    press(8, 8);
    press(3, 8);
    press(15, 8);
    press(2, 2);

    // La primera trama consume la selección; pulsaciones posteriores no la alteran.
    cs_n = 0;
    #1000;
    for (b = 7; b >= 0; b = b - 1) begin
      mosi = (8'd151 >> b) & 1;
      #500 sclk = 1;
      received[b] = miso;
      #500 sclk = 0;
    end
    #500 cs_n = 1;
    #100000;
    check(2);
    press(8, 2);
    press(1, 2);
    if (received !== 8'h00) $fatal(1, "Respuesta inicial inesperada: %02h", received);
    $display("PASS selección sucesiva, simultánea y fijación tras primer precio");
    $finish;
  end
endmodule
