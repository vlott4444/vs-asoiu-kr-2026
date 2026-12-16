; Variant 15: bubble sort on ten unsigned nonnegative integers in RAM[0..9].
.data
.org 0
.word 37, 5, 91, 12, 0, 68, 23, 45, 7, 16
.text
    LI R1, 9
outer:
    LI R2, 0
inner:
    LW R3, [R2+0]
    LW R4, [R2+1]
    SLT R5, R4, R3
    BEQ R5, R0, no_swap
    SW R4, [R2+0]
    SW R3, [R2+1]
no_swap:
    ADDI R2, R2, 1
    BNE R2, R1, inner
    ADDI R1, R1, -1
    BNE R1, R0, outer
    HALT
