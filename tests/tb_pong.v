`timescale 1ns/1ps
module tb_pong;
    reg clk = 0;
    always #5 clk = ~clk;
    reg rst = 1;
    reg key_valid = 0;
    reg [15:0] key_data = 0;
    wire [63:0] led_matrix;
    wire [15:0] lift_state, tick_count, pending_events, dbg_pc, dbg_instr;
    wire [7:0] score_p1, score_p2;
    wire halted;
    integer cycles;
    reg seen_matrix, seen_score;
    soc_top #(.ROM_FILE("build/pong.rom.hex"),
              .RAM_FILE("build/pong.ram.hex"), .TICK_DIV(500)) dut (
        .clk(clk), .rst(rst), .key_valid(key_valid), .key_data(key_data),
        .led_matrix(led_matrix), .lift_state(lift_state), .score_p1(score_p1),
        .score_p2(score_p2), .tick_count(tick_count),
        .pending_events(pending_events), .halted(halted),
        .dbg_pc(dbg_pc), .dbg_instr(dbg_instr)
    );
    initial begin
        $dumpfile("waveforms/pong.vcd");
        $dumpvars(0, tb_pong);
        seen_matrix=0;
        seen_score=0;
        repeat (3) @(negedge clk);
        rst = 0;
        for (cycles=0; cycles<14000; cycles=cycles+1) begin
            @(negedge clk);
            if (led_matrix != 64'd0) seen_matrix = 1;
        end
        if (!seen_matrix) $fatal(1, "No LED matrix updates");
        @(negedge clk); key_data=16'h0009; key_valid=1; // P1 up, P2 down.
        @(negedge clk); key_data=0; key_valid=0;
        repeat (1000) @(negedge clk);
        if (dut.memory.ram[0] !== 16'd2) $fatal(1, "P1 button ignored");
        if (dut.memory.ram[1] !== 16'd4) $fatal(1, "P2 button ignored");
        for (cycles=0; cycles<130000; cycles=cycles+1) begin
            @(negedge clk);
            if ((score_p1 + score_p2) > 0) seen_score=1;
        end
        if (!seen_score) $fatal(1, "No goals scored");
        if (pending_events !== 0) $fatal(1, "Button ACK is broken");
        $display("PASS tb_pong score=%0d:%0d", score_p1, score_p2);
        $finish;
    end
endmodule
