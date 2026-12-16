`timescale 1ns/1ps
module ALU (
    input wire [15:0] a,
    input wire [15:0] b,
    input wire [2:0] operation,
    output reg [15:0] result,
    output wire zero,
    output wire negative
);
    // All operations are 16-bit. Overflow is intentionally modular.
    always @(*) begin
        case (operation)
            3'd0: result = a + b;
            3'd1: result = a - b;
            3'd2: result = a & b;
            3'd3: result = a | b;
            3'd4: result = a ^ b;
            3'd5: result = ~a;
            3'd6: result = ($signed(a) < $signed(b)) ? 16'd1 : 16'd0;
            default: result = 16'd0;
        endcase
    end
    assign zero = (result == 16'd0);
    assign negative = result[15];
endmodule
