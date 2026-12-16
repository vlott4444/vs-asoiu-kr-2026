`timescale 1ns/1ps
module tb_isa;
    reg clk = 0;
    always #5 clk = ~clk;
    reg rst = 1;
    wire halted;
    wire [63:0] led_matrix;
    wire [15:0] lift_state, tick_count, pending_events, dbg_pc, dbg_instr;
    wire [7:0] score_p1, score_p2;
    integer cycles;
    soc_top #(.ROM_FILE("build/isa_test.rom.hex"), .RAM_FILE("build/isa_test.ram.hex")) dut (
        .clk(clk), .rst(rst), .key_valid(1'b0), .key_data(16'd0),
        .led_matrix(led_matrix), .lift_state(lift_state), .score_p1(score_p1),
        .score_p2(score_p2), .tick_count(tick_count),
        .pending_events(pending_events), .halted(halted),
        .dbg_pc(dbg_pc), .dbg_instr(dbg_instr)
    );
    initial begin
        $dumpfile("waveforms/isa.vcd");
        $dumpvars(0, tb_isa);
        repeat (3) @(negedge clk);
        rst = 0;
        cycles=0;
        while (!halted && cycles < 1000) begin
            @(negedge clk);
            cycles=cycles+1;
        end
        if (!halted) $fatal(1, "ISA test timed out");
        if (dut.memory.ram[20] !== 16'd18) $fatal(1, "ADD/LW/SW failed");
        if (dut.memory.ram[21] !== 16'd1) $fatal(1, "COLLISION hit failed");
        if (dut.memory.ram[22] !== 16'd0) $fatal(1, "COLLISION miss failed");
        $display("PASS tb_isa cycles=%0d", cycles);
        $finish;
    end
endmodule
