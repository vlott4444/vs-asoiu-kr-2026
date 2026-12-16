`timescale 1ns/1ps
module MMIO_Decoder #(
    parameter TICK_DIV = 128
) (
    input wire clk,
    input wire rst,
    input wire [15:0] address,
    input wire [15:0] write_data,
    input wire write_enable,
    output reg [15:0] read_data,
    input wire key_valid,
    input wire [15:0] key_data,
    output wire [63:0] led_matrix,
    output reg [2:0] ball_x,
    output reg [2:0] ball_y,
    output reg [15:0] lift_state,
    output reg [7:0] score_p1,
    output reg [7:0] score_p2,
    output reg [15:0] tick_count,
    output wire [15:0] pending_events
);
    reg [15:0] pending;
    reg [15:0] divider;
    // Double-buffered LEDs. Writes update a staging buffer; F018 publishes
    // all eight rows simultaneously so the GUI never displays half a frame.
    reg [7:0] rows [0:7];
    reg [7:0] staging_rows [0:7];
    reg [2:0] staging_ball_x, staging_ball_y;
    integer i;
    assign pending_events = pending;
    assign led_matrix = {rows[7], rows[6], rows[5], rows[4],
                         rows[3], rows[2], rows[1], rows[0]};
    always @(posedge clk) begin
        if (rst) begin
            pending <= 16'd0;
            divider <= 16'd0;
            tick_count <= 16'd0;
            lift_state <= 16'd0;
            ball_x <= 3'd4;
            ball_y <= 3'd3;
            staging_ball_x <= 3'd4;
            staging_ball_y <= 3'd3;
            score_p1 <= 8'd0;
            score_p2 <= 8'd0;
            for (i = 0; i < 8; i = i + 1) begin
                rows[i] <= 8'd0;
                staging_rows[i] <= 8'd0;
            end
        end else begin
            if (divider == TICK_DIV - 1) begin
                divider <= 16'd0;
                tick_count <= tick_count + 16'd1;
            end else begin
                divider <= divider + 16'd1;
            end
            // ACK removes only serviced events; concurrent incoming events survive.
            if (write_enable && address == 16'hF002)
                pending <= (pending & ~write_data) | (key_valid ? key_data : 16'd0);
            else if (key_valid)
                pending <= pending | key_data;
            if (write_enable) begin
                if (address >= 16'hF010 && address <= 16'hF017)
                    staging_rows[address[2:0]] <= write_data[7:0];
                if (address == 16'hF019)
                    staging_ball_x <= write_data[2:0];
                if (address == 16'hF01A)
                    staging_ball_y <= write_data[2:0];
                if (address == 16'hF018) begin
                    for (i = 0; i < 8; i = i + 1)
                        rows[i] <= staging_rows[i];
                    ball_x <= staging_ball_x;
                    ball_y <= staging_ball_y;
                end
                if (address == 16'hF020)
                    lift_state <= write_data;
                if (address == 16'hF031)
                    score_p1 <= write_data[7:0];
                if (address == 16'hF032)
                    score_p2 <= write_data[7:0];
            end
        end
    end
    always @(*) begin
        read_data = 16'd0;
        case (address)
            16'hF000: read_data = pending;
            16'hF001: read_data = (pending != 16'd0) ? 16'd1 : 16'd0;
            16'hF020: read_data = lift_state;
            16'hF022: read_data = {12'd0, (pending[7:4] | pending[11:8])};
            16'hF019: read_data = {13'd0, staging_ball_x};
            16'hF01A: read_data = {13'd0, staging_ball_y};
            16'hF030: read_data = tick_count;
            16'hF031: read_data = {8'd0, score_p1};
            16'hF032: read_data = {8'd0, score_p2};
            default: begin
                if (address >= 16'hF010 && address <= 16'hF017)
                    read_data = {8'd0, staging_rows[address[2:0]]};
            end
        endcase
    end
endmodule
