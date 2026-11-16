`timescale 1ns/1ps
module tb_window_unit;
  reg clk = 0;
  always #5 clk = ~clk;
  reg rst = 0, sel = 0, req = 0, we = 0;
  reg [7:0] addr = 0;
  reg [31:0] wdata = 0;
  wire [31:0] rdata;
  pochoco_window dut(clk, rst, sel, req, we, addr, wdata, rdata);
  integer ring [0:63];
  integer sum = 0, count = 0, index = 0, expected_diff = 0, checks = 0;
  integer seed = 41;

  task automatic clear_model;
    sum = 0; count = 0; index = 0; expected_diff = 0;
    for (integer i = 0; i < 64; i = i + 1) ring[i] = 0;
  endtask

  task automatic reset_dut;
    @(negedge clk); rst = 0; req = 0; sel = 0; we = 0;
    clear_model();
    @(posedge clk); #1;
    if (dut.busy_q !== 0 || dut.sum_q !== 0 || rdata !== 0)
      $fatal(1, "reset failed");
    @(negedge clk); rst = 1;
  endtask

  task automatic read_word(input [7:0] offset, input integer expected);
    @(negedge clk); sel = 1; req = 1; we = 0; addr = offset;
    @(posedge clk); #1;
    if (rdata !== expected) $fatal(1, "read %0d: got %0d expected %0d", offset, $signed(rdata), expected);
    checks = checks + 1;
    @(negedge clk); req = 0; sel = 0;
  endtask

  task automatic price(input integer value);
    @(negedge clk);
    if (dut.busy_q !== 0) $fatal(1, "model violated BUSY");
    sel = 1; req = 1; we = 1; addr = 0; wdata = value;
    expected_diff = (value & 255) * 64 - sum;
    if (count == 64) sum = sum - ring[index];
    else count = count + 1;
    ring[index] = value & 255;
    sum = sum + ring[index]; index = (index + 1) % 64;
    @(posedge clk); #1;
    if (dut.busy_q !== 1) $fatal(1, "write did not set BUSY");
    @(negedge clk); req = 0; sel = 0; we = 0;
    @(posedge clk); #1;
    if (dut.busy_q !== 0 || dut.sum_q !== sum || dut.count_q !== count || dut.index_q !== index)
      $fatal(1, "window state mismatch count=%0d", count);
    read_word(4, expected_diff);
  endtask

  initial begin
    reset_dut();
    read_word(4, 0); read_word(8, 0); read_word(0, 0); read_word(12, 0);
    for (integer i = 0; i < 80; i = i + 1) price(255);
    price(1); // Negative difference and full unsigned 14-bit sum.
    for (integer i = 0; i < 80; i = i + 1) price(1);
    price(255); // Positive difference.
    for (integer i = 0; i < 512; i = i + 1) price((i % 2) ? 255 : 1);
    for (integer i = 0; i < 1024; i = i + 1) price(($random(seed) & 255));
    price(32'h123456ab); // Defined truncation to the low byte.

    // An unselected write, missing request, or unimplemented offset is inert.
    @(negedge clk); sel = 0; req = 1; we = 1; addr = 0; wdata = 33;
    @(negedge clk); sel = 1; req = 0;
    @(negedge clk); req = 1; addr = 4;
    @(negedge clk); req = 0; sel = 0; we = 0;
    read_word(4, expected_diff);

    reset_dut(); // Old unreset BRAM contents must not contaminate warmup.
    for (integer i = 0; i < 130; i = i + 1) price(i + 1);
    reset_dut();
    // Back-to-back writes: second write arrives while BUSY and must be ignored.
    @(negedge clk); sel = 1; req = 1; we = 1; addr = 0; wdata = 7;
    @(posedge clk); #1;
    if (dut.busy_q !== 1) $fatal(1, "BUSY not raised");
    @(negedge clk); wdata = 99;
    @(posedge clk); #1;
    if (dut.busy_q !== 0 || dut.sum_q !== 7 || dut.count_q !== 1)
      $fatal(1, "BUSY write was not ignored");
    @(negedge clk); req = 0; sel = 0; we = 0;
    read_word(4, 448);

    reset_dut();
    // Synchronous BUSY read on the update edge sees the pre-edge value 1.
    @(negedge clk); sel = 1; req = 1; we = 1; addr = 0; wdata = 11;
    @(negedge clk); we = 0; addr = 8;
    @(posedge clk); #1;
    if (rdata !== 1 || dut.busy_q !== 0) $fatal(1, "BUSY read timing mismatch");
    @(posedge clk); #1;
    if (rdata !== 0) $fatal(1, "BUSY did not clear in read response");
    @(negedge clk); req = 0; sel = 0;
    read_word(4, 704);

    // Reset during the update stage cancels the pending input.
    @(negedge clk); sel = 1; req = 1; we = 1; addr = 0; wdata = 200;
    @(posedge clk); #1; rst = 0;
    #1;
    if (dut.busy_q !== 0 || dut.sum_q !== 0) $fatal(1, "reset while BUSY failed");
    reset_dut(); price(3);
    $display("PASS window unit: %0d checked reads, warmup/wrap/limits/reset/BUSY", checks);
    $finish;
  end

  initial begin #2000000; $fatal(1, "timeout"); end
endmodule
