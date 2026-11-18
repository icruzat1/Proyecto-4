// Diagnostic image only. Its SPI master sends the public test vector to Espino.
module selftest_top #(
  parameter MemFile = "evidence/synthesis/channel100r/candidata/trade.hex",
  parameter VectorFile = "evidence/selftest/channel100r/spi.hex",
  parameter LastTick = 287
)(input wire i_Clk, output wire [3:0] o_LED);
  reg [15:0] vector [0:511];
  initial $readmemh(VectorFile, vector);
  reg [8:0] tick = 0;
  reg [15:0] frame;
  always @(posedge i_Clk) frame <= vector[tick];

  reg [11:0] phase = 0;
  reg [7:0] received = 0;
  reg failed = 0, finished = 0;
  wire selected = !finished && phase[11:8] == 4'd1;
  wire miso;
  wire [7:0] price = frame[15:8];
  assign o_LED = {2'b00, finished && !failed, failed};
  always @(posedge i_Clk) begin
    if (!finished) begin
      phase <= phase == 12'd2499 ? 12'd0 : phase + 1'b1;
      if (selected && phase[4:0] == 5'd24)
        received <= {received[6:0], miso};
      if (phase == 12'd512) begin
        if (received != frame[7:0]) failed <= 1;
        if (tick == LastTick) finished <= 1;
        else tick <= tick + 1'b1;
      end
    end
  end

  pochoco_soc #(.MemFile(MemFile)) dut (
    .i_Clk(i_Clk), .i_Switch(4'b0), .i_SPI_CS_n(!selected),
    .i_SPI_SCLK(selected && phase[4]), .i_SPI_MOSI(price[7-phase[7:5]]), .o_SPI_MISO(miso));
endmodule
