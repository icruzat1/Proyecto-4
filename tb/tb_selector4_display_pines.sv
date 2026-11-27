`timescale 1ns/1ps

// Comprueba SPI y LEDs de la imagen selector extraída del bitstream de la placa.
module tb_selector4_display_pines;
  parameter integer NTICKS = 288;
  reg clk = 0, cs_n = 1, sclk = 0, mosi = 0;
  reg [3:0] switches = 0;
  wire miso, led1, led2, led3, led4;
  wire [6:0] seg1, seg2; // G..A, activos en bajo en los pines de la placa
  always #20 clk = ~clk;

  chip dut(.pin_15(clk), .pin_65(cs_n), .pin_62(sclk), .pin_64(mosi),
           .pin_63(miso), .pin_53(switches[0]), .pin_51(switches[1]),
           .pin_54(switches[2]), .pin_52(switches[3]), .pin_56(led1), .pin_57(led2),
           .pin_59(led3), .pin_60(led4),
           .pin_3(seg1[0]), .pin_4(seg1[1]), .pin_93(seg1[2]), .pin_91(seg1[3]),
           .pin_90(seg1[4]), .pin_1(seg1[5]), .pin_2(seg1[6]),
           .pin_100(seg2[0]), .pin_99(seg2[1]), .pin_97(seg2[2]), .pin_95(seg2[3]),
           .pin_94(seg2[4]), .pin_8(seg2[5]), .pin_96(seg2[6]));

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
            if ({led4, led3, led2, led1} !== initial_switches[3:0])
              $fatal(1, "Los LEDs no indican la estrategia seleccionada");
            case (initial_switches)
              1: if (seg1 !== 7'b1111111 || seg2 !== 7'b0001000)
                   $fatal(1, "Los displays no muestran A: %b %b", seg1, seg2);
              2: if (seg1 !== 7'b0010010 || seg2 !== 7'b0100100)
                   $fatal(1, "Los displays no muestran S2: %b %b", seg1, seg2);
              4: if (seg1 !== 7'b0010010 || seg2 !== 7'b0110000)
                   $fatal(1, "Los displays no muestran S3: %b %b", seg1, seg2);
              8: if (seg1 !== 7'b0010010 || seg2 !== 7'b0011001)
                   $fatal(1, "Los displays no muestran S4: %b %b", seg1, seg2);
              default: $fatal(1, "La prueba requiere un solo pulsador SW1 a SW4");
            endcase
          end
        end
        $fclose(fd);
        $display("PASS %0d/%0d respuestas, LEDs, displays y selección fija", NTICKS, NTICKS);
        $finish;
      end
    join
  end
endmodule
