`timescale 1ns/1ps

// Pines extraídos de un bitstream experimental independiente.
module tb_candidata_practica_pines;
  parameter integer NTICKS = 400;
  reg clk = 0, cs_n = 1, sclk = 0, mosi = 0;
  wire miso;
  always #20 clk = ~clk;
  chip dut(.pin_15(clk), .pin_65(cs_n), .pin_62(sclk), .pin_64(mosi),
           .pin_63(miso), .pin_53(1'b0), .pin_51(1'b0), .pin_54(1'b0), .pin_52(1'b0));
  integer fd, tick, price, expected, next_decision, cash, shares, equity;
  integer scanned, i, b;
  reg [7:0] received;
  reg [2047:0] header;
  reg [1023:0] series;
  initial begin
    if (!$value$plusargs("serie=%s", series)) $fatal(1, "Falta la serie de referencia");
    fd = $fopen(series, "r");
    if (fd == 0) $fatal(1, "No se encontró la serie");
    scanned = $fgets(header, fd);
    #4000;
    for (i = 0; i < NTICKS; i = i + 1) begin
      scanned = $fscanf(fd, "%d,%d,%h,%h,%d,%d,%d\n",
                        tick, price, expected, next_decision, cash, shares, equity);
      if (scanned != 7 || tick != i) $fatal(1, "Fila inválida en tick %0d", i);
      cs_n = 0; #1000;
      for (b = 7; b >= 0; b = b - 1) begin
        mosi = price[b]; #500 sclk = 1; received[b] = miso; #500 sclk = 0;
      end
      #500 cs_n = 1;
      if (received !== expected[7:0])
        $fatal(1, "Tick %0d MISO=%02h esperado=%02h", i, received, expected[7:0]);
      #90500;
    end
    $fclose(fd);
    $display("PASS %0d/%0d respuestas SPI del bitstream experimental", NTICKS, NTICKS);
    $finish;
  end
endmodule
