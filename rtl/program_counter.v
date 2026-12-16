`timescale 1ns/1ps
module Program_Counter (
    input wire clk,
    input wire rst,
    input wire enable,
    input wire [15:0] next_pc,
    output reg [15:0] pc
);
    always @(posedge clk) begin
        if (rst)
            pc <= 16'd0;
        else if (enable)
            pc <= next_pc;
    end
endmodule
