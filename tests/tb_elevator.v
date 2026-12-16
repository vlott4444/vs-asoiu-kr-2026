`timescale 1ns/1ps
module tb_elevator;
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
    reg reached2, reached1;
    soc_top #(.ROM_FILE("build/elevator.rom.hex"),
              .RAM_FILE("build/elevator.ram.hex"), .TICK_DIV(240)) dut (
        .clk(clk), .rst(rst), .key_valid(key_valid), .key_data(key_data),
        .led_matrix(led_matrix), .lift_state(lift_state), .score_p1(score_p1),
        .score_p2(score_p2), .tick_count(tick_count),
        .pending_events(pending_events), .halted(halted),
        .dbg_pc(dbg_pc), .dbg_instr(dbg_instr)
    );
    task pulse(input [15:0] mask);
        begin
            @(negedge clk); key_data = mask; key_valid = 1;
            @(negedge clk); key_valid = 0; key_data = 0;
        end
    endtask
    initial begin
        $dumpfile("waveforms/elevator.vcd");
        $dumpvars(0, tb_elevator);
        reached2=0;
        reached1=0;
        repeat (3) @(negedge clk);
        rst = 0;
        pulse(16'h0400); // External call to floor 2.
        for (cycles=0; cycles<18000; cycles=cycles+1) begin
            @(negedge clk);
            if (lift_state[3] && lift_state[1:0]==2) reached2=1;
        end
        if (!reached2) $fatal(1, "Floor 2 service timed out");
        if (dut.memory.ram[1][2] !== 1'b0) $fatal(1, "Floor 2 request not removed");
        pulse(16'h0020); // Internal call to floor 1.
        for (cycles=0; cycles<25000; cycles=cycles+1) begin
            @(negedge clk);
            if (lift_state[3] && lift_state[1:0]==1) reached1=1;
        end
        if (!reached1) $fatal(1, "Floor 1 service timed out");
        if (dut.memory.ram[1][1] !== 1'b0) $fatal(1, "Floor 1 request not removed");
        if (pending_events !== 0) $fatal(1, "Input events not acknowledged");
        $display("PASS tb_elevator");
        $finish;
    end
endmodule
