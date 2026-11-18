`timescale 1ns/1ps
module tb_window_bus;
  reg clk = 0;
  always #5 clk = ~clk;
  wire [3:0] leds;
  reg req = 0, we = 0;
  reg [31:0] addr = 0, wdata = 0;
  pochoco_soc #(.MemFile("")) dut (
    .i_Clk(clk), .i_Switch(4'ha), .o_LED(leds),
    .i_SPI_SCLK(1'b0), .i_SPI_MOSI(1'b0), .i_SPI_CS_n(1'b1), .o_SPI_MISO()
  );
  task automatic write_word(input [31:0] address, input [31:0] value);
    @(negedge clk); addr = address; wdata = value; we = 1; req = 1;
    @(negedge clk); req = 0; we = 0;
  endtask
  task automatic read_word(input [31:0] address, input [31:0] expected);
    @(negedge clk); addr = address; we = 0; req = 1;
    @(posedge clk); #1;
    if (dut.data_rdata !== expected)
      $fatal(1, "bus read %h got %h expected %h", address, dut.data_rdata, expected);
    @(negedge clk); req = 0;
  endtask
  initial begin
    // Isolate bus routing from firmware; full CPU integration is covered separately.
    force dut.data_req = req;
    force dut.data_we = we;
    force dut.data_addr = addr;
    force dut.data_wdata = wdata;
    force dut.data_be = 4'hf;
    wait (dut.rst_ni);
    @(posedge clk);
    write_word(32'h80000004, 9);
    #1; if (leds !== 9) $fatal(1, "legacy peripheral write failed");
    write_word(32'h80010008, 8'h55);
    write_word(32'h80020000, 10);
    read_word(32'h80020008, 0);
    read_word(32'h80020004, 640);
    if (leds !== 9 || dut.u_periph.digit_q !== 0 || dut.u_spi.tx_hold !== 8'h55)
      $fatal(1, "WINDOW write aliased another peripheral");
    read_word(32'h80000008, 10);
    read_word(32'h80010000, 0);
    write_word(32'h000007fc, 32'h12345678);
    read_word(32'h000007fc, 32'h12345678);
    write_word(32'h80020000, 1);
    read_word(32'h80020008, 0);
    read_word(32'h80020004, 54);
    if (leds !== 9) $fatal(1, "MMIO select regression");
    $display("PASS WINDOW SoC bus: window, SPI, periph, RAM, registered read mux");
    $finish;
  end
  initial begin #10000; $fatal(1, "timeout"); end
endmodule
