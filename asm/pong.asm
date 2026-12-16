; Two-player Pong on an 8x8 LED matrix. CPU executes game logic.
; R1=F000 keys; R6=F020 score/timer; R7=F010 LED row base.
; Buttons: P1 up=1, P1 down=2, P2 up=4, P2 down=8.
; RAM[0..8] = paddle1,paddle2,ball_x,ball_y,dx,dy,last_tick,score1,score2.
; RAM[9..13] = serve_pattern,reserved,reserved,rally_hits,goal_pause.
; Every edge hit gives a strict 45-degree diagonal (dx=+/-1, dy=+/-1).
; Hitting the paddle centre gives a horizontal shot (dy=0).
; Five distinct serve positions/directions are used after goals.
; Paddle pixels are at x=0 and x=7. A collision is handled at x=1/6
; before the ball can enter a paddle pixel.
.data
.org 0
.word 3, 3, 4, 3, -1, 1, 0, 0, 0, 0, 0, 0, 0, 0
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
    SW R0, [R0+9]
    SW R0, [R0+10]
    SW R0, [R0+11]
    SW R0, [R0+12]
    SW R0, [R0+13]
    SW R0, [R6+17]
    SW R0, [R6+18]
game:
    LW R2, [R1+0]
    SW R2, [R1+2]
    MOV R5, R2         ; Remember whether we handled input, even without a timer tick
    ; A missed shot in column 0 or 7 is already beyond the paddle face.
    ; Freeze paddle movement until the goal is awarded: no late overlap.
    LW R3, [R0+2]
    BEQ R3, R0, timer
    LI R4, 7
    BEQ R3, R4, timer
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
    BEQ R2, R3, input_render
    SW R2, [R0+6]
    ; Briefly hold the new serve after scoring, so a point is easy to follow.
    LW R4, [R0+13]
    BEQ R4, R0, advance_ball
    ADDI R4, R4, -1
    SW R4, [R0+13]
    JMP render
advance_ball:
    ; On each ball tick, x and y move together. No half-speed Y movement:
    ; the previous half-speed mode created zigzag / staircase trajectories.
    LW R3, [R0+5]
    BEQ R3, R0, horizontal
    LW R2, [R0+3]
    ADD R2, R2, R3
    ; If a paddle gives the ball an outward angle on row 0/7, reflect
    ; it into the field rather than wrapping 16-bit coordinates.
    LI R4, -1
    BEQ R2, R4, top_outward
    LI R4, 8
    BEQ R2, R4, bottom_outward
    BEQ R2, R0, top_wall
    LI R4, 7
    BEQ R2, R4, bottom_wall
    SW R2, [R0+3]
    JMP horizontal
top_outward:
    LI R2, 1
    SW R2, [R0+3]
    SW R2, [R0+5]
    JMP horizontal
bottom_outward:
    LI R2, 6
    SW R2, [R0+3]
    LI R3, -1
    SW R3, [R0+5]
    JMP horizontal
top_wall:
    ; Actually display row 0 before reversing the vertical direction.
    SW R2, [R0+3]
    LI R3, 1
    SW R3, [R0+5]
    JMP horizontal
bottom_wall:
    ; Actually display row 7 before reversing the vertical direction.
    SW R2, [R0+3]
    LI R3, -1
    SW R3, [R0+5]
horizontal:
    ; Look for a paddle ONLY when leaving its adjacent cell towards it.
    ; A hit reflects at x=1 / x=6, so the yellow ball never overlays
    ; the paddle drawn in column 0 / 7. A miss may enter column 0 / 7,
    ; where it is visible for one full frame before the point is awarded.
    LW R2, [R0+2]
    LW R3, [R0+4]
    LI R4, 0
    BEQ R2, R4, left_outer
    LI R4, 7
    BEQ R2, R4, right_outer
    LI R4, 1
    BEQ R2, R4, left_face
    LI R4, 6
    BEQ R2, R4, right_face
move_horizontal:
    ; The collision check uses R3 for Y, so reload DX on miss.
    LW R3, [R0+4]
    ADD R2, R2, R3
    SW R2, [R0+2]
    JMP render
left_outer:
    LI R4, -1
    BEQ R3, R4, goal_p2
    JMP move_horizontal
right_outer:
    LI R4, 1
    BEQ R3, R4, goal_p1
    JMP move_horizontal
left_face:
    LI R4, -1
    BNE R3, R4, move_horizontal
    LW R3, [R0+3]
    LW R4, [R0+0]
    COLLISION_CHK R5, R3, R4
    BEQ R5, R0, move_horizontal
    ; Reflect at the inner side of the left racket, not on the wall.
    LI R3, 1
    SW R3, [R0+4]
    JMP bounce_angle
right_face:
    LI R4, 1
    BNE R3, R4, move_horizontal
    LW R3, [R0+3]
    LW R4, [R0+1]
    COLLISION_CHK R5, R3, R4
    BEQ R5, R0, move_horizontal
    LI R3, -1
    SW R3, [R0+4]
    JMP bounce_angle
bounce_angle:
    ; Hardware COLLISION_CHK confirmed the paddle overlap by Y coordinate.
    ; Horizontal direction is reversed in the respective face handler.
    ; A hit one row above/below the centre sends the ball up/down respectively.
    LW R2, [R0+4]
    LI R3, 1
    BEQ R2, R3, bounce_left
    LW R4, [R0+1]
    JMP bounce_compare
bounce_left:
    LW R4, [R0+0]
bounce_compare:
    LW R3, [R0+3]
    SUB R5, R3, R4  ; offset = ball_y - paddle_centre (-1, 0, +1)
    BEQ R5, R0, bounce_centre
    LI R3, -1
    BEQ R5, R3, bounce_top
    LI R3, 1
    SW R3, [R0+5]
    JMP bounce_edge
bounce_top:
    LI R3, -1
    SW R3, [R0+5]
bounce_edge:
    ; A top/bottom paddle contact is ALWAYS a 45-degree diagonal.
    ; Each physics tick moves both X and Y exactly one grid cell.
    LW R2, [R0+12]
    ADDI R2, R2, 1
    SW R2, [R0+12]
    SW R0, [R0+10]
    SW R0, [R0+11]
    JMP render
bounce_centre:
    ; Centre of the paddle produces a straight horizontal shot.
    SW R0, [R0+5]
    SW R0, [R0+10]
    SW R0, [R0+11]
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
    SW R0, [R0+11]
    LI R3, 3
    SW R3, [R0+13]
    ; Five serves: centre-flat, middle-up, middle-down,
    ; low-to-high diagonal, high-to-low diagonal. All diagonals are 45 deg.
    LW R3, [R0+9]
    ADDI R3, R3, 1
    LI R4, 5
    BNE R3, R4, serve_choose
    LI R3, 0
serve_choose:
    SW R3, [R0+9]
    SW R0, [R0+10]
    SW R0, [R0+11]
    BEQ R3, R0, serve_horizontal
    LI R4, 1
    BEQ R3, R4, serve_middle_up
    LI R4, 2
    BEQ R3, R4, serve_middle_down
    LI R4, 3
    BEQ R3, R4, serve_low_up
serve_high_down:
    LI R2, 1
    SW R2, [R0+3]
    SW R2, [R0+5]
    JMP render
serve_low_up:
    LI R2, 5
    SW R2, [R0+3]
    LI R2, -1
    SW R2, [R0+5]
    JMP render
serve_middle_up:
    LI R2, 4
    SW R2, [R0+3]
    LI R2, -1
    SW R2, [R0+5]
    JMP render
serve_middle_down:
    LI R2, 2
    SW R2, [R0+3]
    LI R2, 1
    SW R2, [R0+5]
    JMP render
serve_horizontal:
    SW R0, [R0+5]
    JMP render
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
    ; Publish the ball coordinates with the same atomic LED frame.
    ; Paddle contact at x=1/6 cannot overlay a paddle at x=0/7.
    LW R2, [R0+2]
    SW R2, [R7+9]     ; F019: staging ball x
    LW R2, [R0+3]
    SW R2, [R7+10]    ; F01A: staging ball y
    SW R0, [R7+8]     ; F018: publish pixels and ball together
    JMP game
input_render:
    BEQ R5, R0, game
    JMP render
