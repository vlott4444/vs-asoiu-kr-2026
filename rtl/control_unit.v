`timescale 1ns/1ps
module Control_Unit (
    input wire clk,
    input wire rst,
    input wire [3:0] opcode,
    output wire fetch_enable,
    output wire execute_enable,
    output wire halted
);
    localparam FETCH = 2'd0;
    localparam EXEC = 2'd1;
    localparam HALTED = 2'd2;
    reg [1:0] state;
    always @(posedge clk) begin
        if (rst)
            state <= FETCH;
        else begin
            case (state)
                FETCH: state <= EXEC;
                EXEC: state <= (opcode == 4'hD) ? HALTED : FETCH;
                default: state <= HALTED;
            endcase
        end
    end
    assign fetch_enable = (state == FETCH);
    assign execute_enable = (state == EXEC);
    assign halted = (state == HALTED);
endmodule
