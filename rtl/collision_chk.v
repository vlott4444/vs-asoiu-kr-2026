`timescale 1ns/1ps
module Collision_Chk (
    input wire [15:0] ball_y,
    input wire [15:0] paddle_y,
    output wire [15:0] hit
);
    // A three-cell paddle covers center-1, center and center+1.
    wire valid_hit;
    assign valid_hit = ({1'b0, ball_y} + 17'd1 >= {1'b0, paddle_y}) &&
                       ({1'b0, ball_y} <= {1'b0, paddle_y} + 17'd1);
    assign hit = valid_hit ? 16'd1 : 16'd0;
endmodule
