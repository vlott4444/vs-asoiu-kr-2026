`timescale 1ns/1ps
module Register_File (
    input wire clk,
    input wire rst,
    input wire [2:0] read_addr_a,
    input wire [2:0] read_addr_b,
    output wire [15:0] read_data_a,
    output wire [15:0] read_data_b,
    input wire write_enable,
    input wire [2:0] write_addr,
    input wire [15:0] write_data
);
    reg [15:0] regs [0:7];
    integer i;
    always @(posedge clk) begin
        if (rst) begin
            for (i = 0; i < 8; i = i + 1)
                regs[i] <= 16'd0;
        end else if (write_enable && write_addr != 3'd0) begin
            regs[write_addr] <= write_data;
        end
    end
    assign read_data_a = (read_addr_a == 3'd0) ? 16'd0 : regs[read_addr_a];
    assign read_data_b = (read_addr_b == 3'd0) ? 16'd0 : regs[read_addr_b];
endmodule
