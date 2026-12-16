`timescale 1ns/1ps
module tb_mmio;
    reg clk=0;
    always #5 clk=~clk;
    reg rst=1;
    reg [15:0] address=0;
    reg [15:0] write_data=0;
    reg write_enable=0;
    reg key_valid=0;
    reg [15:0] key_data=0;
    wire [15:0] read_data, lift_state, tick_count, pending_events;
    wire [63:0] led_matrix;
    wire [2:0] ball_x, ball_y;
    wire [7:0] score_p1, score_p2;
    MMIO_Decoder #(.TICK_DIV(4)) dut (
        .clk(clk), .rst(rst), .address(address), .write_data(write_data),
        .write_enable(write_enable), .read_data(read_data),
        .key_valid(key_valid), .key_data(key_data),
        .led_matrix(led_matrix), .ball_x(ball_x), .ball_y(ball_y),
        .lift_state(lift_state),
        .score_p1(score_p1), .score_p2(score_p2), .tick_count(tick_count),
        .pending_events(pending_events)
    );
    initial begin
        repeat (3) @(negedge clk);
        rst=0;
        key_data=16'h0010; key_valid=1; // internal button 0
        @(negedge clk); key_valid=0;
        if (pending_events !== 16'h0010) $fatal(1,"No event captured");
        address=16'hF022; #1;
        if (read_data !== 16'h0001) $fatal(1,"Normalized lift event invalid");
        @(negedge clk);
        address=16'hF002; write_data=16'h0010; write_enable=1;
        key_data=16'h0200; key_valid=1; // incoming during ACK
        @(negedge clk); write_enable=0; key_valid=0;
        if (pending_events !== 16'h0200) $fatal(1,"ACK lost concurrent input");
        address=16'hF011; write_data=16'h00AA; write_enable=1;
        @(negedge clk); write_enable=0;
        if (led_matrix[15:8] !== 8'h00)
            $fatal(1, "Uncommitted LED row leaked to display");
        address=16'hF018; write_data=16'h0001; write_enable=1;
        @(negedge clk); write_enable=0;
        if (led_matrix[15:8] !== 8'hAA)
            $fatal(1, "LED frame commit invalid");
        // Staging position updates must not appear until the frame is published.
        address=16'hF019; write_data=16'd7; write_enable=1;
        @(negedge clk); write_enable=0;
        address=16'hF01A; write_data=16'd6; write_enable=1;
        @(negedge clk); write_enable=0;
        if (ball_x !== 3'd4 || ball_y !== 3'd3)
            $fatal(1,"Ball position leaked before frame commit");
        address=16'hF018; write_data=16'd0; write_enable=1;
        @(negedge clk); write_enable=0;
        if (ball_x !== 3'd7 || ball_y !== 3'd6)
            $fatal(1,"Ball position not published atomically");
        $display("PASS tb_mmio");
        $finish;
    end
endmodule
