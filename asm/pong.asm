; Two-player Pong on an 8x8 LED matrix. CPU executes game logic.
; R1=F000 keys; R6=F020 score/timer; R7=F010 LED row base.
; Buttons: P1 up=1, P1 down=2, P2 up=4, P2 down=8.
; RAM[0..8] = paddle1,paddle2,ball_x,ball_y,dx,dy,last_tick,score1,score2.
.data
.org 0
.word 3, 3, 4, 3, -1, 1, 0, 0, 0
.org 16
.word 1, 2, 4, 8, 16, 32, 64, 128
.text
    LI R1, 0xF000
    LI R6, 0xF020
    LI R7, 0xF010
    ; Reinitialize RAM state on soft reset (RAM itself is not reset by rst).
    LI R2, 3
    SW R2, [R0+0]
    SW R2, [R0+1]
    SW R2, [R0+3]
    LI R2, 4
    SW R2, [R0+2]
    LI R2, -1
    SW R2, [R0+4]
    LI R2, 1
    SW R2, [R0+5]
    SW R0, [R0+6]
    SW R0, [R0+7]
    SW R0, [R0+8]
    SW R0, [R6+17]
    SW R0, [R6+18]
game:
    LW R2, [R1+0]
    SW R2, [R1+2]
    LI R3, 1
    AND R4, R2, R3
    BEQ R4, R0, p1_down
    LW R3, [R0+0]
    LI R4, 1
    BEQ R3, R4, p1_down
    ADDI R3, R3, -1
    SW R3, [R0+0]
p1_down:
    LI R3, 2
    AND R4, R2, R3
    BEQ R4, R0, p2_up
    LW R3, [R0+0]
    LI R4, 6
    BEQ R3, R4, p2_up
    ADDI R3, R3, 1
    SW R3, [R0+0]
p2_up:
    LI R3, 4
    AND R4, R2, R3
    BEQ R4, R0, p2_down
    LW R3, [R0+1]
    LI R4, 1
    BEQ R3, R4, p2_down
    ADDI R3, R3, -1
    SW R3, [R0+1]
p2_down:
    LI R3, 8
    AND R4, R2, R3
    BEQ R4, R0, timer
    LW R3, [R0+1]
    LI R4, 6
    BEQ R3, R4, timer
    ADDI R3, R3, 1
    SW R3, [R0+1]
timer:
    LW R2, [R6+16]
    LW R3, [R0+6]
    BEQ R2, R3, game
    SW R2, [R0+6]
    LW R2, [R0+3]
    LW R3, [R0+5]
    ADD R2, R2, R3
    BEQ R2, R0, top_wall
    LI R4, 7
    BEQ R2, R4, bottom_wall
    SW R2, [R0+3]
    JMP horizontal
top_wall:
    LI R2, 1
    SW R2, [R0+3]
    LI R3, 1
    SW R3, [R0+5]
    JMP horizontal
bottom_wall:
    LI R2, 6
    SW R2, [R0+3]
    LI R3, -1
    SW R3, [R0+5]
horizontal:
    LW R2, [R0+2]
    LW R3, [R0+4]
    ADD R2, R2, R3
    BEQ R2, R0, left_wall
    LI R4, 7
    BEQ R2, R4, right_wall
    SW R2, [R0+2]
    JMP render
left_wall:
    LW R3, [R0+3]
    LW R4, [R0+0]
    COLLISION_CHK R5, R3, R4
    BEQ R5, R0, goal_p2
    LI R3, 1
    SW R3, [R0+4]
    LI R2, 1
    SW R2, [R0+2]
    JMP render
right_wall:
    LW R3, [R0+3]
    LW R4, [R0+1]
    COLLISION_CHK R5, R3, R4
    BEQ R5, R0, goal_p1
    LI R3, -1
    SW R3, [R0+4]
    LI R2, 6
    SW R2, [R0+2]
    JMP render
goal_p1:
    LW R3, [R0+7]
    ADDI R3, R3, 1
    SW R3, [R0+7]
    SW R3, [R6+17]
    LI R2, -1
    JMP reset_ball
goal_p2:
    LW R3, [R0+8]
    ADDI R3, R3, 1
    SW R3, [R0+8]
    SW R3, [R6+18]
    LI R2, 1
reset_ball:
    SW R2, [R0+4]
    LI R2, 4
    SW R2, [R0+2]
    LI R2, 3
    SW R2, [R0+3]
render:
    MOV R3, R7
    LI R2, 0
    LI R4, 8
clear_rows:
    SW R0, [R3+0]
    ADDI R3, R3, 1
    ADDI R2, R2, 1
    BNE R2, R4, clear_rows
    LW R2, [R0+0]
    ADDI R2, R2, -1
    LI R3, 3
p1_draw:
    ADD R4, R7, R2
    LI R5, 1
    SW R5, [R4+0]
    ADDI R2, R2, 1
    ADDI R3, R3, -1
    BNE R3, R0, p1_draw
    LW R2, [R0+1]
    ADDI R2, R2, -1
    ; Draw the right paddle: three rows, OR with existing pixels.
    ADD R4, R7, R2
    LW R5, [R4+0]
    LI R3, 128
    OR R5, R5, R3
    SW R5, [R4+0]
    ADDI R2, R2, 1
    ADD R4, R7, R2
    LW R5, [R4+0]
    LI R3, 128
    OR R5, R5, R3
    SW R5, [R4+0]
    ADDI R2, R2, 1
    ADD R4, R7, R2
    LW R5, [R4+0]
    LI R3, 128
    OR R5, R5, R3
    SW R5, [R4+0]
    ; Draw the ball using precomputed powers of two.
    LW R2, [R0+2]
    LW R3, [R2+16]
    LW R2, [R0+3]
    ADD R4, R7, R2
    LW R5, [R4+0]
    OR R5, R5, R3
    SW R5, [R4+0]
    JMP game
