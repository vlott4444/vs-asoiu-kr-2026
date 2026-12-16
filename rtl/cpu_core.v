`timescale 1ns/1ps
module CPU_Core (
    input wire clk,
    input wire rst,
    input wire [15:0] instruction_from_rom,
    input wire [15:0] data_from_bus,
    output wire [15:0] pc,
    output wire [15:0] data_address,
    output wire [15:0] data_to_bus,
    output wire data_write_enable,
    output wire halted,
    output wire [15:0] current_instruction
);
    reg [15:0] instr;
    wire [3:0] opcode = instr[15:12];
    wire fetch_enable, execute_enable;
    wire is_branch = (opcode == 4'hA || opcode == 4'hB);
    wire is_store = (opcode == 4'h9);
    wire [2:0] read_a = is_branch ? instr[11:9] : instr[8:6];
    wire [2:0] read_b = is_branch ? instr[8:6] :
                        is_store ? instr[11:9] : instr[5:3];
    wire [15:0] a, b;
    wire [15:0] sign_imm = {{10{instr[5]}}, instr[5:0]};
    wire [15:0] alu_result;
    wire alu_zero, alu_negative;
    wire [15:0] collision_result;
    wire [2:0] alu_operation = (opcode <= 4'h6) ? opcode[2:0] : 3'd0;
    wire [15:0] alu_b = (opcode == 4'h7 || opcode == 4'h8 || opcode == 4'h9)
                        ? sign_imm : b;
    wire [15:0] pc_plus_one = pc + 16'd1;
    wire branch_taken = ((opcode == 4'hA) && (a == b)) ||
                        ((opcode == 4'hB) && (a != b));
    wire [15:0] next_pc = (opcode == 4'hC) ? {4'd0, instr[11:0]} :
                          branch_taken ? (pc_plus_one + sign_imm) : pc_plus_one;
    wire rf_we = execute_enable &&
                ((opcode <= 4'h8) || (opcode == 4'hE) || (opcode == 4'hF)) &&
                (opcode != 4'h9);
    wire [15:0] rf_wdata = (opcode == 4'h8) ? data_from_bus :
                           (opcode == 4'hE) ? collision_result :
                           (opcode == 4'hF) ? {instr[8:0], 7'd0} : alu_result;
    Control_Unit control (
        .clk(clk), .rst(rst), .opcode(opcode),
        .fetch_enable(fetch_enable), .execute_enable(execute_enable), .halted(halted)
    );
    Program_Counter program_counter (
        .clk(clk), .rst(rst), .enable(execute_enable && opcode != 4'hD),
        .next_pc(next_pc), .pc(pc)
    );
    Register_File register_file (
        .clk(clk), .rst(rst), .read_addr_a(read_a), .read_addr_b(read_b),
        .read_data_a(a), .read_data_b(b),
        .write_enable(rf_we), .write_addr(instr[11:9]), .write_data(rf_wdata)
    );
    ALU alu (
        .a(a), .b(alu_b), .operation(alu_operation),
        .result(alu_result), .zero(alu_zero), .negative(alu_negative)
    );
    Collision_Chk collision (
        .ball_y(a), .paddle_y(b), .hit(collision_result)
    );
    always @(posedge clk) begin
        if (rst)
            instr <= 16'hD000;
        else if (fetch_enable)
            instr <= instruction_from_rom;
    end
    assign data_address = a + sign_imm;
    assign data_to_bus = b;
    assign data_write_enable = execute_enable && is_store;
    assign current_instruction = instr;
endmodule
