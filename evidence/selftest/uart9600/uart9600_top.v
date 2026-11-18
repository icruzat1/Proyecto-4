module selftest_top(input wire i_Clk, output wire [3:0] o_LED, output wire o_UART_TX);
  reg [2:0] seen = 0;
  reg finished = 0;
  reg [11:0] uart_div = 0;
  reg [4:0] uart_bit = 0;
  reg [19:0] uart_shift = 20'hfffff;
  assign o_UART_TX = uart_shift[0];
  always @(posedge i_Clk) begin
    if (uart_div == 2603) begin
      uart_div <= 0;
      if (uart_bit == 19) begin
        uart_bit <= 0;
        uart_shift <= {11'h7ff, 4'ha, seen[2:0], finished, 1'b0};
      end else begin
        uart_bit <= uart_bit + 1'b1;
        uart_shift <= {1'b1, uart_shift[19:1]};
      end
    end else uart_div <= uart_div + 1'b1;
  end
  reg [10:0] phase = 0;
  reg [6:0] tick = 0;
  reg [7:0] received = 0;
  wire [9:0] diag;
  wire active = phase[10] && !phase[9] && !phase[8] && !finished;
  wire [7:0] price = !tick[6] ? 8'd100 : !tick[1] ? 8'd1 : 8'd200;
  wire miso;
  wire [3:0] unused_led;
  assign o_LED = {seen[2], seen[1], seen[0], finished};
  always @(posedge i_Clk) begin
    if (diag[8]) seen[0] <= 1;
    if (diag[9]) seen[1] <= 1;
    if (diag[4]) seen[2] <= 1;
    if (!finished) begin
      phase <= phase + 1'b1;
      if (active && phase[4:0] == 5'd24)
        received <= {received[6:0], miso};
      if (phase == 11'd1279) begin
        if (tick[6] && tick[1] && tick[0]) finished <= 1;
        else tick <= tick + 1'b1;
      end
    end
  end
  pochoco_soc #(.MemFile("evidence/selftest/trade.hex")) dut (
    .i_Clk(i_Clk), .o_diag(diag), .o_LED(unused_led), .i_Switch(4'b0),
    .o_Segment1_A(), .o_Segment1_B(), .o_Segment1_C(), .o_Segment1_D(),
    .o_Segment1_E(), .o_Segment1_F(), .o_Segment1_G(),
    .o_Segment2_A(), .o_Segment2_B(), .o_Segment2_C(), .o_Segment2_D(),
    .o_Segment2_E(), .o_Segment2_F(), .o_Segment2_G(),
    .i_SPI_SCLK(active && phase[4]), .i_SPI_MOSI(price[3'd7-phase[7:5]]),
    .i_SPI_CS_n(!active), .o_SPI_MISO(miso));
endmodule
