; 4-floor elevator controller. RAM[1] holds the pending request bitmask.
; F022 merges internal calls (bits 4..7) and hall calls (bits 8..11).
.data
.org 0
.word 0, 0, 1, 0, 0
.org 16
.word 1, 2, 4, 8
.text
    LI R1, 0xF000
    LI R7, 0xF020
    ; Reset logical state on CPU reset. RAM initialization is not a reset.
    SW R0, [R0+0]
    SW R0, [R0+1]
    LI R2, 1
    SW R2, [R0+2]
    SW R0, [R0+3]
    SW R0, [R0+4]
    SW R0, [R7+0]
main:
    LW R2, [R7+2]            ; normalize new requests to four bits
    LW R3, [R0+1]
    OR R3, R3, R2
    SW R3, [R0+1]
    LW R2, [R1+0]            ; acknowledge the exact raw event bits
    SW R2, [R1+2]
    LW R2, [R7+16]           ; advance only on a fresh timer tick
    LW R3, [R0+3]
    BEQ R2, R3, main
    SW R2, [R0+3]
    LW R2, [R0+0]            ; current floor
    LW R3, [R0+4]            ; open-door latch
    BEQ R3, R0, check_current
    SW R0, [R0+4]            ; close door after one tick
    SW R2, [R7+0]
    JMP main
check_current:
    ADDI R4, R2, 16
    LW R5, [R4+0]            ; 1 << floor, from ROM-initialized RAM table
    LW R3, [R0+1]
    AND R6, R3, R5
    BEQ R6, R0, check_move
    NOT R5, R5
    AND R3, R3, R5
    SW R3, [R0+1]            ; dequeue the serviced stop
    LI R3, 1
    SW R3, [R0+4]
    ADDI R2, R2, 8            ; lift_state bit3 = door open
    SW R2, [R7+0]
    JMP main
check_move:
    LW R3, [R0+1]
    BEQ R3, R0, idle
    LW R4, [R0+2]            ; direction: +1 or -1
    LI R5, 3
    BEQ R2, R5, go_down
    BEQ R2, R0, go_up
    JMP advance
go_down:
    LI R4, -1
    SW R4, [R0+2]
    JMP advance
go_up:
    LI R4, 1
    SW R4, [R0+2]
advance:
    ADD R2, R2, R4           ; travel exactly one floor
    SW R2, [R0+0]
    ADDI R2, R2, 4            ; bit2 = moving
    LI R5, 1
    BNE R4, R5, no_up_flag
    ADDI R2, R2, 16           ; bit4 = moving upwards
no_up_flag:
    SW R2, [R7+0]
    JMP main
idle:
    SW R2, [R7+0]            ; idle, doors closed
    JMP main
