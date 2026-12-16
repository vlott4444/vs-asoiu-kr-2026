`timescale 1ns/1ps
module Memory_Top #(
    parameter ROM_FILE = "build/sort.rom.hex",
    parameter RAM_FILE = "build/sort.ram.hex"
) (
    input wire clk,
    input wire [15:0] pc,
    output wire [15:0] instruction,
    input wire [15:0] data_addr,
    input wire [15:0] data_write,
    input wire data_we,
    output wire [15:0] data_read
);
    reg [15:0] rom [0:1023];
    reg [15:0] ram [0:255];
    integer i;
    initial begin
        for (i = 0; i < 1024; i = i + 1)
            rom[i] = 16'hD000;
        for (i = 0; i < 256; i = i + 1)
            ram[i] = 16'h0000;
        if (ROM_FILE != "") $readmemh(ROM_FILE, rom);
        if (RAM_FILE != "") $readmemh(RAM_FILE, ram);
    end
    assign instruction = (pc < 16'd1024) ? rom[pc[9:0]] : 16'hD000;
    assign data_read = (data_addr < 16'd256) ? ram[data_addr[7:0]] : 16'h0000;
    always @(posedge clk) begin
        if (data_we && (data_addr < 16'd256))
            ram[data_addr[7:0]] <= data_write;
    end
endmodule
