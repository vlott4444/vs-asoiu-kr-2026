Pong (variant 15) - physics update, 16 December 2026

Changed files:
- asm/pong.asm: five trajectories, impact-dependent angles, different serves.
- build/pong.*: regenerated machine code and maps.
- tools/interactive.py: three colors for paddles and ball, short mechanics hint.
- tests/test_reference.py: three targeted physics regression tests.
- README.md, docs/ISA.md, docs/RESULTS.md: documentation.
- tools/make_report.py and docs/course report: updated description and tests.

Install (from soc_variant15 directory on macOS):
  unzip -o ~/Downloads/Pong_variant15_angles_patch.zip
  make -B all
  make model-test
  make rtl-test
  make pong

The Python ISA regression suite passes. Verilog tests need Icarus on your Mac.
