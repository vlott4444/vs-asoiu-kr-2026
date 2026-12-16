; Tests all ALU operations, jumps, a store, a load, branches and collision.
.text
    LI R1, 13
    LI R2, 5
    ADD R3, R1, R2
    SW R3, [R0+20]
    LW R4, [R0+20]
    SUB R5, R4, R2
    AND R6, R1, R2
    OR R6, R1, R2
    XOR R6, R1, R2
    NOT R6, R2
    SLT R6, R2, R1
    BEQ R5, R1, branch_ok
    HALT
branch_ok:
    BNE R4, R2, good
    HALT
good:
    LI R1, 3
    LI R2, 4
    COLLISION_CHK R7, R1, R2
    SW R7, [R0+21]
    LI R1, 1
    COLLISION_CHK R7, R1, R2
    SW R7, [R0+22]
    HALT
