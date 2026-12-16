# ISA Manual: Variant-15 16-bit RISC

## Machine model

- 16-bit data bus, 16-bit instructions; wraparound arithmetic modulo 2^16.
- Register file: R0..R7, asynchronous reads, synchronous write/reset;
  R0 always returns zero and ignores writes.
- 16-bit program counter, instruction ROM valid for indices 0..1023.
  Each instruction takes two clock cycles: FETCH, then EXEC. No pipeline
  or cache is implemented; there are no pipeline hazards or cache misses.
- Data RAM: 256 words, addresses 0x0000..0x00FF; memory-mapped I/O:
  0xF000..0xF0FF. All other data addresses read zero and ignore writes.
- Immediate in ADDI/LW/SW/BEQ/BNE is sign-extended six-bit integer (-32..31).
- Branch offset is relative to the **next** program counter: PC+1+imm.
- JMP uses absolute instruction index (0..1023, physically limited by ROM).

## Binary formats

`R`: `15..12 opcode | 11..9 rd | 8..6 rs | 5..3 rt | 2..0 unused=0`

`I`: `15..12 opcode | 11..9 rd/src | 8..6 rs/base | 5..0 imm6`

`J`: `15..12 opcode | 11..0 absolute target`  
`L`: `15..12 opcode | 11..9 rd | 8..0 imm9` (LUI sets Rd=imm9<<7)

| Opcode | Mnemonic | Format | Effect |
| --- | --- | --- | --- |
| 0 | `ADD rd,rs,rt` | R | Rd = Rs + Rt |
| 1 | `SUB rd,rs,rt` | R | Rd = Rs - Rt |
| 2 | `AND rd,rs,rt` | R | Bitwise AND |
| 3 | `OR rd,rs,rt` | R | Bitwise OR |
| 4 | `XOR rd,rs,rt` | R | Bitwise XOR |
| 5 | `NOT rd,rs` | R | Rd = ~Rs; Rt ignored |
| 6 | `SLT rd,rs,rt` | R | Signed (Rs < Rt) ? 1 : 0 |
| 7 | `ADDI rd,rs,imm` | I | Rd = Rs + sign_extend(imm) |
| 8 | `LW rd,[base+imm]` | I | Rd = RAM/MMIO[base+imm] |
| 9 | `SW src,[base+imm]` | I | RAM/MMIO[base+imm] = src |
| A | `BEQ rs,rt,offset` | I | PC = PC+1+offset if Rs==Rt |
| B | `BNE rs,rt,offset` | I | PC = PC+1+offset if Rs!=Rt |
| C | `JMP target` | J | PC = target |
| D | `HALT` | J | Transition to HALTED state |
| E | `COLLISION_CHK rd,ball_y,paddle_y` | R | Rd=1 if abs(ball_y-paddle_y)<=1, else 0 |
| F | `LUI rd,imm9` | L | Rd = imm9<<7 |

Arithmetic output flags: ALU internally exposes `zero` and `negative`.
Branching uses direct equality comparison rather than flags from a previous
instruction, so no architectural flags register is required.

## Assembler rules

- `.text` contains instructions, `.data` contains initialized RAM words.
- `.org N` sets current address, labels can refer to positions in their section.
- `.word` accepts a comma-separated list of expressions and 16-bit words.
- `LI Rd, const` is a pseudo-op expanded into `ADDI` or `LUI` plus `ADDI`.
- `MOV Rd,Rs` -> `ADDI Rd,Rs,0`; `NOP` -> `ADD R0,R0,R0`.
- Branch to a **label** is always expanded into inverted BEQ/BNE + absolute
  JMP, avoiding the 6-bit conditional branch range restriction.
- Comments begin with `;`, `#`, or `//`.
- Full images pad ROM with `D000` (HALT) and RAM with `0000`.

## MMIO map

| Address | R/W | Meaning |
| --- | --- | --- |
| F000 | R | Pending keyboard events, bit-mask |
| F001 | R | `pending != 0` |
| F002 | W | ACK mask, cleared bits; newly arriving events preserved |
| F010..F017 | R/W | Backbuffer LED matrix row 0..7, bits 0..7 = x=0..7 |
| F018 | W | Atomically publish LED rows and ball X/Y coordinates |
| F019 | R/W | Staging ball X coordinate (0..7), published on F018 |
| F01A | R/W | Staging ball Y coordinate (0..7), published on F018 |
| F020 | R/W | Lift state: floor [1:0], moving bit2, door bit3, up bit4 |
| F022 | R | Normalized lift calls: pending[7:4] OR pending[11:8] |
| F030 | R | Free-running 16-bit tick count, rollover allowed |
| F031 | R/W | Player 1 score, low 8 bits |
| F032 | R/W | Player 2 score, low 8 bits |

Key event mapping: bit0 P1 up, bit1 P1 down, bit2 P2 up, bit3 P2 down;
bits4..7 internal elevator calls for floors 0..3, bits8..11 hall calls.

## Cross-verification examples

| Instruction | Expected hexadecimal encoding |
| --- | --- |
| `ADD R3,R1,R2` | `0650` |
| `ADDI R1,R1,-1` | `727F` |
| `COLLISION_CHK R5,R3,R4` | `EAE0` |
| `JMP 12` | `C00C` |
| First sort instruction `LI R1,9` | `7209` |
| First sort conditional branch (`BEQ R5,R0,no_swap` inversion) | `BA01` |

A separate test checks these constants in `tests/test_reference.py`.

## Pong flight model

Ball state is kept in RAM: `x=RAM[2]`, `y=RAM[3]`, `dx=RAM[4]`
(`-1` or `+1`), `dy=RAM[5]` (`-1`, `0`, `+1`). `RAM[10]` selects
shallow vertical motion, which advances `y` on alternating ball ticks;
`RAM[11]` stores the alternating phase. This gives horizontal,
shallow up/down and steep up/down trajectories without extra opcodes.

When `COLLISION_CHK` reports a hit, firmware changes `dx` and sets `dy`
from the impact row relative to the paddle centre: `-1` top, `0`
centre, `+1` bottom. Successful edge hits alternate between shallow
and steep movement using `RAM[12]`. A miss increments the relevant
score **only after the ball has been visible in border column 0 or 7**,
resets the ball, and uses `RAM[9]` to select the next of five
serve patterns. The top and bottom rows (0 and 7) are also visible before
vertical reflection. A three-tick serve pause is kept in `RAM[13]`.
Ball coordinates are staged at MMIO `F019/F01A` and published together
with the LED matrix on `F018`, so the Pygame bridge draws a distinct
circle even if the ball overlaps a paddle. The simulator frontend only forwards keys and displays
MMIO LED/score output; it does not calculate ball physics.
