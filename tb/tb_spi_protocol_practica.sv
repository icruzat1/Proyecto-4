`timescale 1ns/1ps

// Comprobación de transporte SPI: todos los bytes de precio se extraen del
// practica.csv autorizado. Los patrones de DECISION son pruebas de interfaz,
// no órdenes enviadas a una cartera ni datos de otro mercado.
module tb_spi_protocol_practica;
  reg clk = 0;
  always #20 clk = ~clk;
  reg rst = 0, sel = 0, req = 0, we = 0;
  reg [7:0] addr = 0;
  reg [31:0] wdata = 0;
  wire [31:0] rdata;
  reg sclk = 0, mosi = 0, cs = 1;
  wire miso;
  reg [7:0] received;
  reg [7:0] prices [0:254];
  reg seen [0:255];
  integer count, transactions, fd, tick, value, scanned, i;
  reg [1023:0] header;

  pochoco_spi_slave dut(.clk_i(clk), .rst_ni(rst), .sel_i(sel), .req_i(req),
    .we_i(we), .addr_i(addr), .wdata_i(wdata), .rdata_o(rdata),
    .spi_sclk_i(sclk), .spi_mosi_i(mosi), .spi_cs_n_i(cs), .spi_miso_o(miso));

  task automatic reset_dut;
    @(negedge clk); rst = 0; sel = 0; req = 0; we = 0; cs = 1; sclk = 0;
    repeat (4) @(posedge clk);
    #1;
    if (dut.new_price_q !== 0 || dut.tx_hold !== 0 || dut.bit_cnt !== 0)
      $fatal(1, "Estado incorrecto al reiniciar");
    @(negedge clk); rst = 1;
    repeat (4) @(posedge clk);
  endtask

  task automatic write_decision(input [7:0] decision);
    @(negedge clk); sel = 1; req = 1; we = 1; addr = 8; wdata = decision;
    @(negedge clk); sel = 0; req = 0; we = 0;
  endtask

  task automatic read_word(input [7:0] offset, input [31:0] expected);
    @(negedge clk); sel = 1; req = 1; we = 0; addr = offset;
    @(posedge clk); #1;
    if (rdata !== expected) $fatal(1, "MMIO offset=%0d recibido=%h esperado=%h", offset, rdata, expected);
    @(negedge clk); sel = 0; req = 0;
  endtask

  task automatic take_price(input [7:0] price);
    read_word(0, 1); read_word(4, {24'b0, price}); read_word(0, 0);
  endtask

  task automatic transfer(input [7:0] price, input integer half_ns, output [7:0] answer);
    cs = 0; #1000;
    for (integer bitnum = 7; bitnum >= 0; bitnum = bitnum - 1) begin
      mosi = price[bitnum]; #(half_ns); sclk = 1;
      if (miso !== 0 && miso !== 1) $fatal(1, "MISO indefinido");
      answer[bitnum] = miso;
      #(half_ns); sclk = 0;
    end
    #500; cs = 1; #500;
    if (miso !== 0) $fatal(1, "MISO activo después de liberar CS");
    transactions = transactions + 1;
  endtask

  task automatic abort_transfer(input integer bits);
    cs = 0; #1000;
    repeat (bits) begin mosi = 1; #500; sclk = 1; #500; sclk = 0; end
    #500; cs = 1; #500;
    if (dut.new_price_q !== 0) $fatal(1, "Una trama interrumpida publicó precio");
  endtask

  initial begin
    for (i = 0; i < 256; i = i + 1) seen[i] = 0;
    count = 0; transactions = 0;
    fd = $fopen("tb/practica.csv", "r");
    if (fd == 0) $fatal(1, "No se pudo leer tb/practica.csv");
    scanned = $fgets(header, fd);
    for (i = 0; i < 20000; i = i + 1) begin
      scanned = $fscanf(fd, "%d,%d\n", tick, value);
      if (scanned != 2 || tick != i || value < 1 || value > 255)
        $fatal(1, "Fila inválida en practica.csv, tick %0d", i);
      if (!seen[value]) begin
        seen[value] = 1; prices[count] = value; count = count + 1;
      end
    end
    $fclose(fd);
    if (count < 10) $fatal(1, "No hay suficientes precios distintos en la práctica");
    reset_dut();
    read_word(0, 0); read_word(4, 0); read_word(8, 0);

    // Cuatro vueltas de todos los valores distintos del archivo, con fases distintas.
    for (i = 0; i < count * 4; i = i + 1) begin
      write_decision((i ^ 8'ha5) & 255);
      #(i % 40);
      transfer(prices[i % count], 500, received);
      if (received !== ((i ^ 8'ha5) & 255)) $fatal(1, "MISO incorrecto en transacción %0d", i);
      take_price(prices[i % count]);
    end
    $display("PASS SPI a 1 MHz: %0d valores distintos de la práctica, cuatro fases", count);
    write_decision(8'h96); transfer(prices[0], 5000, received);
    if (received !== 8'h96) $fatal(1, "MISO incorrecto a 100 kHz");
    take_price(prices[0]);
    $display("PASS SPI a 100 kHz");

    write_decision(8'h55);
    fork
      transfer(prices[1], 500, received);
      begin #3200; write_decision(8'haa); end
    join
    if (received !== 8'h55) $fatal(1, "DECISION cambió durante la trama");
    take_price(prices[1]);
    transfer(prices[2], 500, received);
    if (received !== 8'haa) $fatal(1, "La próxima trama no tomó la nueva DECISION");
    take_price(prices[2]);
    $display("PASS la decisión de una trama no cambia a mitad de transmisión");

    transfer(prices[3], 500, received);
    fork
      transfer(prices[4], 500, received);
      begin
        @(negedge clk);
        while (dut.byte_done !== 1) @(negedge clk);
        sel = 1; req = 1; we = 0; addr = 4;
        @(posedge clk); #1;
        if (dut.new_price_q !== 1 || dut.price_q !== prices[4] || rdata !== {24'b0,prices[3]})
          $fatal(1, "Lectura y nueva llegada simultánea incorrecta");
        @(negedge clk); sel = 0; req = 0;
      end
    join
    take_price(prices[4]);
    $display("PASS nueva llegada simultánea a lectura");

    for (i = 1; i <= 7; i = i + 1) begin
      abort_transfer(i); transfer(prices[4+i], 500, received); take_price(prices[4+i]);
    end
    $display("PASS tramas interrumpidas y recuperación");
    cs = 0; #1000;
    repeat (3) begin mosi = 1; #500; sclk = 1; #500; sclk = 0; end
    reset_dut(); transfer(prices[0], 500, received);
    if (received !== 0) $fatal(1, "DECISION sobrevivió al reinicio");
    take_price(prices[0]);
    $display("PASS reinicio durante trama y recuperación");
    abort_transfer(7);
    mosi = 1; #500; sclk = 1; #500; sclk = 0; #500;
    if (dut.new_price_q !== 0) $fatal(1, "Clock sin selección completó trama abortada");
    transfer(prices[1], 500, received); take_price(prices[1]);
    $display("PASS reloj sin selección no publica trama abortada");
    $display("PASS protocolo: %0d tramas completas", transactions);
    $finish;
  end
  initial begin #14000000; $fatal(1, "Se agotó el tiempo de la prueba SPI"); end
endmodule
