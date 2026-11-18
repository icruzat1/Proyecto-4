module uart_cal_top(input wire i_Clk, output wire o_UART_TX, output wire [3:0] o_LED);
 reg [11:0] divider = 0;
 reg [3:0] bit_index = 0;
 reg [9:0] frame = 10'b1111111111;
 assign o_UART_TX = frame[0];
 assign o_LED = 4'b0001;
 always @(posedge i_Clk) begin
  if (divider == 2603) begin
   divider <= 0;
   if (bit_index == 9) begin
    bit_index <= 0;
    frame <= {1'b1, 8'h55, 1'b0};
   end else begin
    bit_index <= bit_index + 1'b1;
    frame <= {1'b1, frame[9:1]};
   end
  end else divider <= divider + 1'b1;
 end
endmodule
