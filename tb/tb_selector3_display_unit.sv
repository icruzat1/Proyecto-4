`timescale 1ns/1ps

// El periférico entrega segmentos activos en alto; el SoC los invierte al pin.
module tb_selector3_display_unit;
  reg clk = 0, rst_n = 0, sel = 0, req = 0, we = 0;
  reg [7:0] addr = 0;
  reg [31:0] data = 0;
  wire [31:0] rdata;
  wire [3:0] leds;
  wire [6:0] seg1, seg2;
  always #20 clk = ~clk;

  pochoco_periph dut(.clk_i(clk), .rst_ni(rst_n), .sel_i(sel), .req_i(req),
                     .we_i(we), .addr_i(addr), .wdata_i(data), .rdata_o(rdata),
                     .leds_o(leds), .btn_i(4'b0), .seg1_o(seg1), .seg2_o(seg2));

  task write_register(input [7:0] address, input [31:0] value);
    begin
      @(negedge clk);
      addr = address; data = value; sel = 1; req = 1; we = 1;
      @(posedge clk); #1;
      @(negedge clk);
      sel = 0; req = 0; we = 0;
    end
  endtask

  task check(input [3:0] expected_leds, input [6:0] expected1,
             input [6:0] expected2);
    begin
      #1;
      if ({leds, seg1, seg2} !== {expected_leds, expected1, expected2})
        $fatal(1, "Salida incorrecta LED=%b seg1=%b seg2=%b", leds, seg1, seg2);
    end
  endtask

  initial begin
    repeat (2) @(posedge clk);
    @(negedge clk); rst_n = 1;
    check(4'b0000, 7'b0000000, 7'b0000000);
    write_register(8'd4, 1); // SW1 -> A en el segundo display
    check(4'b0001, 7'b0000000, 7'b1110111);
    write_register(8'd4, 2); // SW2 -> S2
    check(4'b0010, 7'b1101101, 7'b1011011);
    write_register(8'd0, 8'hff); // otro registro no cambia la selección visual
    check(4'b0010, 7'b1101101, 7'b1011011);
    write_register(8'd4, 4); // SW3 -> S3
    check(4'b0100, 7'b1101101, 7'b1001111);
    $display("PASS displays: A, S2 y S3 con LEDs correspondientes");
    $finish;
  end
endmodule
