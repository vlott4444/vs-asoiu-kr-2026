`timescale 1ns/1ps
module tb_interactive;
    reg clk = 0;
    always #5 clk = ~clk;
    reg rst = 1;
    reg key_valid = 0;
    reg [15:0] key_data = 0;
    wire [63:0] led_matrix;
    wire [2:0] ball_x, ball_y;
    wire [15:0] lift_state, tick_count, pending_events, dbg_pc, dbg_instr;
    wire [7:0] score_p1, score_p2;
    wire halted;
    soc_top #(.ROM_FILE("build/pong.rom.hex"),
              .RAM_FILE("build/pong.ram.hex"), .TICK_DIV(13200)) soc (
        .clk(clk), .rst(rst), .key_valid(key_valid), .key_data(key_data),
        .led_matrix(led_matrix), .ball_x(ball_x), .ball_y(ball_y),
        .lift_state(lift_state),
        .score_p1(score_p1), .score_p2(score_p2), .tick_count(tick_count),
        .pending_events(pending_events), .halted(halted),
        .dbg_pc(dbg_pc), .dbg_instr(dbg_instr)
    );
endmodule
