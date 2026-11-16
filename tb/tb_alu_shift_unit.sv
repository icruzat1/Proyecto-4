`timescale 1ns/1ps
module tb_alu_shift_unit;
  reg [3:0] op;
  reg [31:0] a, b;
  wire [31:0] result;
  wire cmp;
  espino_alu dut(op, a, b, result, cmp);
  integer seed = 41;
  integer checks = 0;
  reg [31:0] expected;

  task automatic check_result(input [3:0] operator_value, input [31:0] av,
                              input [31:0] bv, input [31:0] want);
    op = operator_value; a = av; b = bv; #1;
    if (result !== want) $fatal(1, "ALU op=%0d a=%h b=%h got=%h expected=%h", op, a, b, result, want);
    checks = checks + 1;
  endtask

  initial begin
    // All five shift-amount bits and deliberately set ignored upper bits.
    for (integer j = 0; j < 32; j = j + 1) begin
      for (integer i = 0; i < 256; i = i + 1) begin
        a = $random(seed); b = 32'hffffffE0 | j;
`ifdef P4_SHIFT
        expected = a << j;
`else
        // Unsupported shifts retain the original ALU's default ADD behavior.
        expected = a + b;
`endif
        check_result(5, a, b, expected);
      end
    end
`ifdef P4_SHIFT
    check_result(5, 32'hffffffff, 0, 32'hffffffff);
    check_result(5, 1, 31, 32'h80000000);
    check_result(5, 32'h80000000, 1, 0);
    for (integer p = 1; p <= 255; p = p + 1) check_result(5, p, 6, p * 64);
`endif
    check_result(0, 32'hffffffff, 2, 1);
    check_result(1, 1, 2, 32'hffffffff);
    check_result(4, 32'hffffaaaa, 32'h0f0f0f0f, 32'h0f0f0a0a);
    // Right shifts are deliberately absent in both variants.
    check_result(6, 7, 2, 9); check_result(7, 7, 2, 9);
    op = 12; a = 32'hffffffff; b = 1; #1;
    if (cmp !== 1) $fatal(1, "signed compare regression");
    op = 14; #1;
    if (cmp !== 0) $fatal(1, "unsigned compare regression");
    $display("PASS ALU unit: %0d result checks and comparison regression", checks);
    $finish;
  end
endmodule
