Pong Variant 15: boundary-visibility fix (16 December 2026)

Apply from your existing soc_variant15 directory on macOS:

  unzip -o ~/Downloads/Pong_variant15_edges_patch.zip
  make -B all
  make model-test
  make rtl-test
  make pong

This patch REQUIRES replacing RTL files as well as asm/pong.asm.
It preserves elevator, sorting, ISA and control mappings.

Changes:
- Ball is rendered at x=0/7 and y=0/7 before reflecting/scoring.
- Goal happens only after attempting to leave the last column.
- 3 physics ticks of serve pause after each goal.
- New F019/F01A MMIO staging ball coordinates, committed with LED rows by F018.
- GUI renders a distinct yellow ball even over a paddle, plus score announcement.
- 16 of 16 independent ISA model tests pass.

RTL/cocotb was not executed in this generation environment. Check with make rtl-test and make pong on your Mac.
