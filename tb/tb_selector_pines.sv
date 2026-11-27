`timescale 1ns/1ps

// Comprueba SPI y LEDs de la imagen selector extraída del bitstream de la placa.
module tb_selector_pines;
  parameter integer NTICKS = 288;
  reg clk = 0, cs_n = 1, sclk = 0, mosi = 0;
  reg [1:0] switches = 0;
  wire miso, led1, led2;
  always #20 clk = ~clk;

  chip dut(.pin_15(clk), .pin_65(cs_n), .pin_62(sclk), .pin_64(mosi),
           .pin_63(miso), .pin_53(switches[0]), .pin_51(switches[1]),
           .pin_54(1'b0), .pin_52(1'b0), .pin_56(led1), .pin_57(led2));

  integer fd, tick, price, expected, next_decision, cash, shares, equity;
  integer scanned, i, b, initial_switches, release_ns, change_tick, after_switches;
  reg [7:0] received;
  reg [2047:0] header;
  reg [1023:0] series;

  initial begin
    if (!$value$plusargs("serie=%s", series)) $fatal(1, "Falta la serie");
    if (!$value$plusargs("switches=%d", initial_switches)) $fatal(1, "Falta la selección");
    if (!$value$plusargs("release_ns=%d", release_ns)) release_ns = -1;
    if (!$value$plusargs("change_tick=%d", change_tick)) change_tick = -1;
    if (!$value$plusargs("after=%d", after_switches)) after_switches = 0;
    switches = initial_switches;
    fd = $fopen(series, "r");
    if (fd == 0) $fatal(1, "No se encontró la serie");
    scanned = $fgets(header, fd);
    fork
      begin
        if (release_ns >= 0) begin
          #(release_ns);
          switches = 0;
        end
      end
      begin
        #4000;
        for (i = 0; i < NTICKS; i = i + 1) begin
          if (i == change_tick) switches = after_switches;
          scanned = $fscanf(fd, "%d,%d,%h,%h,%d,%d,%d\n",
                            tick, price, expected, next_decision, cash, shares, equity);
          if (scanned != 7 || tick != i) $fatal(1, "Fila inválida en tick %0d", i);
          cs_n = 0;
          #1000;
          for (b = 7; b >= 0; b = b - 1) begin
            mosi = price[b];
            #500 sclk = 1;
            received[b] = miso;
            #500 sclk = 0;
          end
          #500 cs_n = 1;
          if (received !== expected[7:0])
            $fatal(1, "Tick %0d MISO=%02h esperado=%02h", i, received, expected[7:0]);
          #90500;
          if (i == 0 || i == NTICKS-1) begin
            if (initial_switches == 2 && {led2, led1} !== 2'b10)
              $fatal(1, "Los LEDs no indican Swing");
            if (initial_switches != 2 && {led2, led1} !== 2'b01)
              $fatal(1, "Los LEDs no indican Ancla");
          end
        end
        $fclose(fd);
        $display("PASS %0d/%0d respuestas, LEDs y selección fija", NTICKS, NTICKS);
        $finish;
      end
    join
  end
endmodule
