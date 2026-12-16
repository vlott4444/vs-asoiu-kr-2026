`timescale 1ns/1ps
module tb_sort;
    reg clk = 0;
    always #5 clk = ~clk;
    reg rst = 1;
    reg key_valid = 0;
    reg [15:0] key_data = 0;
    wire [63:0] led_matrix;
    wire [15:0] lift_state, tick_count, pending_events, dbg_pc, dbg_instr;
    wire [7:0] score_p1, score_p2;
    wire halted;
    integer i, cycles;
    reg [15:0] expected [0:9];
    soc_top #(.ROM_FILE("build/sort.rom.hex"), .RAM_FILE("build/sort.ram.hex")) dut (
        .clk(clk), .rst(rst), .key_valid(key_valid), .key_data(key_data),
        .led_matrix(led_matrix), .lift_state(lift_state), .score_p1(score_p1),
        .score_p2(score_p2), .tick_count(tick_count),
        .pending_events(pending_events), .halted(halted),
        .dbg_pc(dbg_pc), .dbg_instr(dbg_instr)
    );
    initial begin
        expected[0]=0; expected[1]=5; expected[2]=7; expected[3]=12;
        expected[4]=16; expected[5]=23; expected[6]=37; expected[7]=45;
        expected[8]=68; expected[9]=91;
        $dumpfile("waveforms/sort.vcd");
        $dumpvars(0, tb_sort);
        repeat (3) @(negedge clk);
        rst = 0;
        cycles = 0;
        while (!halted && cycles < 3000) begin
            @(negedge clk);
            cycles = cycles + 1;
        end
        if (!halted) $fatal(1, "Sort timed out");
        for (i=0; i<10; i=i+1) begin
            if (dut.memory.ram[i] !== expected[i])
                $fatal(1, "Sort failed at index %0d: got %0d, expected %0d",
                       i, dut.memory.ram[i], expected[i]);
        end
        if (dut.cpu.register_file.regs[0] !== 0)
            $fatal(1, "R0 is not zero");
        $display("PASS tb_sort cycles=%0d", cycles);
        $finish;
    end
endmodule
