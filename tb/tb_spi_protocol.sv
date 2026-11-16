`timescale 1ns/1ps
module tb_spi_protocol;
  reg clk = 0;
  always #20 clk = ~clk;
  reg rst = 0, sel = 0, req = 0, we = 0;
  reg [7:0] addr = 0;
  reg [31:0] wdata = 0;
  wire [31:0] rdata;
  reg sclk = 0, mosi = 0, cs = 1;
  wire miso;
  reg [7:0] received;
  integer transactions = 0;
  pochoco_spi_slave dut (
    .clk_i(clk), .rst_ni(rst), .sel_i(sel), .req_i(req), .we_i(we),
    .addr_i(addr), .wdata_i(wdata), .rdata_o(rdata),
    .spi_sclk_i(sclk), .spi_mosi_i(mosi), .spi_cs_n_i(cs), .spi_miso_o(miso)
  );

  task automatic reset_dut;
    @(negedge clk); rst = 0; sel = 0; req = 0; we = 0; cs = 1; sclk = 0;
    repeat (4) @(posedge clk);
    #1;
    if (dut.new_price_q !== 0 || dut.tx_hold !== 0 || dut.bit_cnt !== 0)
      $fatal(1, "reset state incorrect");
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
    if (rdata !== expected)
      $fatal(1, "MMIO offset=%0d got=%h expected=%h", offset, rdata, expected);
    @(negedge clk); sel = 0; req = 0;
  endtask

  task automatic take_price(input [7:0] price);
    read_word(0, 1);
    read_word(4, {24'b0, price});
    read_word(0, 0);
  endtask

  task automatic transfer(input [7:0] price, input integer half_ns, output [7:0] answer);
    cs = 0; #1000;
    for (integer bitnum = 7; bitnum >= 0; bitnum = bitnum - 1) begin
      mosi = price[bitnum];
      #(half_ns); sclk = 1;
      if (miso !== 0 && miso !== 1) $fatal(1, "MISO unknown");
      answer[bitnum] = miso;
      #(half_ns); sclk = 0;
    end
    #500; cs = 1; #500;
    if (miso !== 0) $fatal(1, "MISO not inactive after CS release");
    transactions = transactions + 1;
  endtask

  task automatic abort_transfer(input integer bits);
    cs = 0; #1000;
    repeat (bits) begin
      mosi = 1; #500; sclk = 1; #500; sclk = 0;
    end
    #500; cs = 1; #500;
    if (dut.new_price_q !== 0) $fatal(1, "aborted transaction published PRICE");
  endtask

  initial begin
    reset_dut();
    read_word(0, 0); read_word(4, 0); read_word(8, 0);

    // All legal input bytes, multiple clock phase offsets, and varying MISO bits.
    for (integer p = 1; p <= 255; p = p + 1) begin
      write_decision(p ^ 8'ha5);
      #(p % 40);
      transfer(p, 500, received);
      if (received !== ((p ^ 8'ha5) & 255)) $fatal(1, "1 MHz MISO mismatch p=%0d", p);
      take_price(p);
    end
    $display("PASS SPI all 255 legal prices at 1 MHz with phase variation");
    write_decision(8'h96);
    transfer(8'h81, 5000, received);
    if (received !== 8'h96) $fatal(1, "100 kHz MISO mismatch");
    take_price(8'h81);
    $display("PASS SPI mode 0 at 100 kHz");

    // Updating DECISION during a frame must affect only the following frame.
    write_decision(8'h55);
    fork
      transfer(77, 500, received);
      begin #3200; write_decision(8'haa); end
    join
    if (received !== 8'h55) $fatal(1, "DECISION changed during selected frame");
    take_price(77);
    transfer(78, 500, received);
    if (received !== 8'haa) $fatal(1, "next frame did not use latest DECISION");
    take_price(78);
    $display("PASS SPI DECISION latched per CS, update applies to following transaction");

    // A read and new arrival on the same core clock keep NEW_PRICE asserted.
    transfer(101, 500, received);
    fork
      transfer(203, 500, received);
      begin
        // Sample away from NBA updates to ignore combinational delta glitches.
        @(negedge clk);
        while (dut.byte_done !== 1) @(negedge clk);
        sel = 1; req = 1; we = 0; addr = 4;
        @(posedge clk); #1;
        if (dut.new_price_q !== 1 || dut.price_q !== 203 || rdata !== 101)
          $fatal(1, "new arrival/read priority incorrect: new=%b price=%0d read=%0d byte_done=%b", dut.new_price_q, dut.price_q, rdata, dut.byte_done);
        @(negedge clk); sel = 0; req = 0;
      end
    join
    take_price(203);
    $display("PASS SPI PRICE read-clear and simultaneous arrival priority");

    for (integer bits = 1; bits <= 7; bits = bits + 1) begin
      abort_transfer(bits);
      transfer(42 + bits, 500, received);
      take_price(42 + bits);
    end
    $display("PASS SPI aborted frames 1..7 bits and recovery at next CS");

    // Reset interrupts an unfinished transaction and clears pending DECISION.
    cs = 0; #1000;
    repeat (3) begin mosi = 1; #500; sclk = 1; #500; sclk = 0; end
    reset_dut();
    transfer(211, 500, received);
    if (received !== 0) $fatal(1, "DECISION survived reset");
    take_price(211);
    $display("PASS SPI reset during partial frame and recovery");

    // Clocks while this slave is deselected must never publish a partial byte.
    abort_transfer(7);
    mosi = 1; #500; sclk = 1; #500; sclk = 0; #500;
    if (dut.new_price_q !== 0)
      $fatal(1, "SPI bug: deselected clock completed aborted 7-bit PRICE");
    transfer(17, 500, received); take_price(17);
    $display("PASS SPI ignores clocks while deselected after aborted 7-bit frame");

    // A stale seven-bit counter must also be discarded when CS and a clock
    // edge are synchronized together. This boundary stress is outside a
    // normal mode-0 frame; it must not create a phantom old byte.
    abort_transfer(7);
    @(negedge clk); cs = 0; sclk = 1; mosi = 1;
    #500;
    if (dut.new_price_q !== 0 || dut.bit_cnt !== 0)
      $fatal(1, "CS assertion published stale partial byte");
    sclk = 0; #500;
    transfer(177, 500, received); take_price(177);
    $display("PASS SPI simultaneous CS assertion/clock discards stale partial counter");

    // Deselected SCLK may remain high; returning it low at CS must recover.
    abort_transfer(7);
    sclk = 1; #1000;
    if (dut.new_price_q !== 0) $fatal(1, "deselected high SCLK published PRICE");
    cs = 0; sclk = 0; #500;
    transfer(89, 500, received); take_price(89);
    $display("PASS SPI deselected high SCLK then mode-0 recovery");
    $display("PASS protocol suite: %0d valid complete transfers", transactions);
    $finish;
  end
  initial begin #10000000; $fatal(1, "protocol test timeout"); end
endmodule
