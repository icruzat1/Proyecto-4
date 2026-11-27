// Copyright 2026 Universidad de los Andes.
// Licensed under the Solderpad Hardware License, Version 0.51 (the "License");
// you may not use this file except in compliance with the License.
// SPDX-License-Identifier: SHL-0.51
//
// Course: Arquitectura de Computadores (2026)
// 
// Authors:
// - Nicolás Villegas <navillegas@miuandes.cl>

module pochoco_periph (
  input  wire        clk_i,
  input  wire        rst_ni,
  input  wire        sel_i,
  input  wire        req_i,
  input  wire        we_i,
  input  wire [7:0]  addr_i,
  input  wire [31:0] wdata_i,
  output reg  [31:0] rdata_o,
  output wire [3:0]  leds_o,
  input  wire [3:0]  btn_i,
  output wire [6:0]  seg1_o,
  output wire [6:0]  seg2_o
);

  wire [5:0] off    = addr_i[7:2];
  wire       access = sel_i & req_i;

  // Synchronize physical push buttons used by the selectable firmware.
`ifdef P4_SELECTOR4
  reg [3:0] btn_meta_q, btn_sync_q;
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      btn_meta_q <= 4'b0;
      btn_sync_q <= 4'b0;
    end else begin
      btn_meta_q <= btn_i;
      btn_sync_q <= btn_meta_q;
    end
  end
  wire [3:0] buttons = btn_sync_q;
`elsif P4_SELECTOR3
  reg [2:0] btn_meta_q, btn_sync_q;
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      btn_meta_q <= 3'b0;
      btn_sync_q <= 3'b0;
    end else begin
      btn_meta_q <= btn_i[2:0];
      btn_sync_q <= btn_meta_q;
    end
  end
  wire [3:0] buttons = {btn_i[3], btn_sync_q};
`elsif P4_SELECTOR
  reg [1:0] btn_meta_q, btn_sync_q;
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      btn_meta_q <= 2'b0;
      btn_sync_q <= 2'b0;
    end else begin
      btn_meta_q <= btn_i[1:0];
      btn_sync_q <= btn_meta_q;
    end
  end
  wire [3:0] buttons = {btn_i[3:2], btn_sync_q};
`else
  wire [3:0] buttons = btn_i;
`endif

  // LEDs and raw digit registers
  
  reg [3:0]  led_q;
  // \\
`ifdef P4_CYCLE_COUNTER
  reg [31:0] cycles_q;
`endif
  // \\
  reg [7:0]  digit_q;



  // \\
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      led_q    <= 4'b0;
      digit_q  <= 8'b0;
`ifdef P4_CYCLE_COUNTER
      cycles_q <= 32'b0;
`endif
    end else begin
`ifdef P4_CYCLE_COUNTER
      cycles_q <= cycles_q + 32'd1;
`endif
      if (access & we_i) begin
        case (off)
          6'd0: digit_q <= wdata_i[7:0];
          6'd1: led_q   <= wdata_i[3:0];
          default: ;
        endcase
      end
    end
  end
  // \\

  assign leds_o = led_q;

  function [6:0] hex2seg;
    input [3:0] hex;
    begin
      case (hex)
        4'h0: hex2seg = 7'b0111111;
        4'h1: hex2seg = 7'b0000110;
        4'h2: hex2seg = 7'b1011011;
        4'h3: hex2seg = 7'b1001111;
        4'h4: hex2seg = 7'b1100110;
        4'h5: hex2seg = 7'b1101101;
        4'h6: hex2seg = 7'b1111101;
        4'h7: hex2seg = 7'b0000111;
        4'h8: hex2seg = 7'b1111111;
        4'h9: hex2seg = 7'b1101111;
        4'hA: hex2seg = 7'b1110111;
        4'hB: hex2seg = 7'b1111100;
        4'hC: hex2seg = 7'b0111001;
        4'hD: hex2seg = 7'b1011110;
        4'hE: hex2seg = 7'b1111001;
        4'hF: hex2seg = 7'b1110001;
        default: hex2seg = 7'b0000000;
      endcase
    end
  endfunction

`ifdef P4_SELECTOR4_DISPLAY
  // S2 y S3 son v2.1 y v3.1; S4 indica la v3 original.
  assign seg1_o = (led_q[1] | led_q[2] | led_q[3]) ? 7'b1101101 : 7'b0000000;
  assign seg2_o = led_q[0] ? 7'b1110111 :
                  led_q[1] ? 7'b1011011 :
                  led_q[2] ? 7'b1001111 :
                  led_q[3] ? 7'b1100110 : 7'b0000000;
`elsif P4_SELECTOR3_DISPLAY
  // La selección ya queda latched en LED[2:0]; muestra S2/S3 o una A aislada.
  // En siete segmentos la S se representa con el mismo patrón que el número 5.
  assign seg1_o = (led_q[1] | led_q[2]) ? 7'b1101101 : 7'b0000000;
  assign seg2_o = led_q[0] ? 7'b1110111 :
                  led_q[1] ? 7'b1011011 :
                  led_q[2] ? 7'b1001111 : 7'b0000000;
`else
  assign seg1_o = hex2seg(digit_q[7:4]);
  assign seg2_o = hex2seg(digit_q[3:0]);
`endif

  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) rdata_o <= 32'b0;
    else if (access & ~we_i) begin
      case (off)
        6'd2: rdata_o <= {28'b0, buttons};
        // \\
`ifdef P4_CYCLE_COUNTER
        6'd3: rdata_o <= cycles_q;
`endif
        // \\
        default: rdata_o <= 32'b0;
      endcase
    end
  end

endmodule
