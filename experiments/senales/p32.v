// Experimental: parallel sideband observer. The rising edge that receives the
// price also snapshots this tick's flags; idle clocks do not advance the blocks.
module p32(input wire clk, rst_n, valid, input wire [7:0] p, output reg [4:0] flags);
  reg [4:0] n;
  reg [7:0] prev, opening, lo, hi, old_lo, old_hi;
  reg ready, bear, bull;
  wire [7:0] a = p < lo ? p : lo;
  wire [7:0] b = p > hi ? p : hi;
  wire [7:0] floor_px = a < old_lo ? a : old_lo;
  wire [7:0] ceil_px  = b > old_hi ? b : old_hi;
  wire [7:0] span = b-a;
  wire [7:0] up_dist = p-opening;
  wire [7:0] dn_dist = opening-p;
  wire up = p>opening && {up_dist,1'b0}>={1'b0,span};
  wire down = p<opening && {dn_dist,1'b0}>={1'b0,span};
  wire rebound = ready && p>prev && {1'b0,p}>={1'b0,floor_px}+9'd3;
  wire pullback = ready && p<prev && {1'b0,p}+9'd3<={1'b0,ceil_px};
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      n<=0;prev<=0;opening<=0;lo<=255;hi<=0;old_lo<=0;old_hi<=0;
      ready<=0;bear<=0;bull<=0;flags<=0;
    end else if (valid) begin
      flags<={pullback,rebound,bull,bear,ready};
      prev<=p; n<=n+1'b1;
      if (n==0) opening<=p;
      if (n==31) begin
        old_lo<=a;old_hi<=b;lo<=255;hi<=0;
        ready<=1;bull<=span>=8 && up;bear<=span>=8 && down;
      end else begin
        lo<=a;hi<=b;
      end
    end
  end
endmodule
