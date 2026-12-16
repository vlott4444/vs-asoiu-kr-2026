`timescale 1ns/1ps
module soc_top #(
    parameter ROM_FILE = "build/sort.rom.hex",
    parameter RAM_FILE = "build/sort.ram.hex",
    parameter TICK_DIV = 128
) (
    input wire clk,
    input wire rst,
    input wire key_valid,
    input wire [15:0] key_data,
    output wire [63:0] led_matrix,
    output wire [2:0] ball_x,
    output wire [2:0] ball_y,
    output wire [15:0] lift_state,
    output wire [7:0] score_p1,
    output wire [7:0] score_p2,
    output wire [15:0] tick_count,
    output wire [15:0] pending_events,
    output wire halted,
    output wire [15:0] dbg_pc,
    output wire [15:0] dbg_instr
);
    wire [15:0] pc, instruction, addr, data_out, ram_rdata, mmio_rdata;
    wire data_we;
    wire mmio_sel = (addr[15:8] == 8'hF0);
    wire [15:0] cpu_rdata = mmio_sel ? mmio_rdata : ram_rdata;
    CPU_Core cpu (
        .clk(clk), .rst(rst), .instruction_from_rom(instruction),
        .data_from_bus(cpu_rdata), .pc(pc), .data_address(addr),
        .data_to_bus(data_out), .data_write_enable(data_we), .halted(halted),
        .current_instruction(dbg_instr)
    );
    Memory_Top #(.ROM_FILE(ROM_FILE), .RAM_FILE(RAM_FILE)) memory (
        .clk(clk), .pc(pc), .instruction(instruction),
        .data_addr(addr), .data_write(data_out),
        .data_we(data_we && !mmio_sel), .data_read(ram_rdata)
    );
    MMIO_Decoder #(.TICK_DIV(TICK_DIV)) mmio (
        .clk(clk), .rst(rst), .address(addr), .write_data(data_out),
        .write_enable(data_we && mmio_sel), .read_data(mmio_rdata),
        .key_valid(key_valid), .key_data(key_data),
        .led_matrix(led_matrix), .ball_x(ball_x), .ball_y(ball_y),
        .lift_state(lift_state),
        .score_p1(score_p1), .score_p2(score_p2),
        .tick_count(tick_count), .pending_events(pending_events)
    );
    assign dbg_pc = pc;
endmodule
