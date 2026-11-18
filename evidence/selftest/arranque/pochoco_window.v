// Proyecto 4: numeric rolling-window accelerator, not a trading controller.
// One price write followed by one update cycle; software must obey BUSY.
// The 64x8 array has synchronous ports and no reset, permitting BRAM inference.
module pochoco_window (
  input wire clk_i,
  input wire rst_ni,
  input wire sel_i,
  input wire req_i,
  input wire we_i,
  input wire [7:0] addr_i,
  input wire [31:0] wdata_i,
  output wire diag_full, output wire diag_buy, output wire diag_accept,
  output reg [31:0] rdata_o
);
  reg [7:0] prices [0:63];
  reg [5:0] index_q;
  reg [6:0] count_q;
  reg [13:0] sum_q;
  reg [14:0] difference_q;
  reg [7:0] old_price_q, new_price_q;
  reg busy_q;

  assign diag_full = count_q == 64;
  assign diag_buy = $signed(difference_q) <= -15'sd512;
  wire [5:0] offset = addr_i[7:2];
  wire access = sel_i & req_i;
  wire accept_price = rst_ni & access & we_i & (offset == 0) & ~busy_q;
  assign diag_accept = accept_price;
  wire [13:0] removed = (count_q == 64) ? {6'b0, old_price_q} : 14'b0;

  // Read-before-write: the overwritten entry is the oldest of the previous 64.
  // No initialized value is consumed during warmup or following a reset.
  always @(posedge clk_i) begin
    if (accept_price) begin
      old_price_q <= prices[index_q];
      prices[index_q] <= wdata_i[7:0];
    end
  end

  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      index_q <= 0;
      count_q <= 0;
      sum_q <= 0;
      difference_q <= 0;
      new_price_q <= 0;
      busy_q <= 0;
    end else begin
      if (accept_price) begin
        new_price_q <= wdata_i[7:0];
        busy_q <= 1;
      end
      if (busy_q) begin
        // Signed range is -16320..16320, represented in 15 bits.
        difference_q <= {1'b0, new_price_q, 6'b0} - {1'b0, sum_q};
        sum_q <= sum_q - removed + {6'b0, new_price_q};
        index_q <= index_q + 1'b1;
        if (count_q != 64) count_q <= count_q + 1'b1;
        busy_q <= 0;
      end
    end
  end

  // Synchronous read response matches the Espino load/store bus.
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) rdata_o <= 0;
    else if (access && !we_i) begin
      case (offset)
        6'd1: rdata_o <= {{17{difference_q[14]}}, difference_q};
        6'd2: rdata_o <= {31'b0, busy_q};
        default: rdata_o <= 0;
      endcase
    end
  end
endmodule
