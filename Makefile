PYTHON ?= python3

.PHONY: all model-test rtl-test synth pong elevator
all: build/sort.rom.hex build/isa_test.rom.hex build/elevator.rom.hex build/pong.rom.hex
build/%.rom.hex: asm/%.asm tools/assembler.py
	$(PYTHON) tools/assembler.py $< --name $*

model-test: all
	$(PYTHON) -m unittest discover -s tests -p test_reference.py -v
rtl-test: all
	$(PYTHON) tools/run_rtl.py
synth: all
	$(PYTHON) tools/synthesize.py
pong: all
	$(PYTHON) tools/play.py pong
elevator: all
	$(PYTHON) tools/play.py elevator
