"""Layout-independent reset recognition without requiring pygame/cocotb."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from keyboard_input import is_reset_keydown


class PygameStub:
    KEYDOWN = 768
    KEYUP = 769
    K_r = ord('r')
    KSCAN_R = 21


class ResetMappingTests(unittest.TestCase):
    def test_english_layout(self):
        self.assertTrue(is_reset_keydown(SimpleNamespace(
            type=768, key=ord('r'), scancode=21), PygameStub))

    def test_russian_layout_physical_r(self):
        self.assertTrue(is_reset_keydown(SimpleNamespace(
            type=768, key=ord('к'), scancode=21), PygameStub))

    def test_unrelated_key(self):
        self.assertFalse(is_reset_keydown(SimpleNamespace(
            type=768, key=ord('s'), scancode=22), PygameStub))

    def test_keyup_not_reset(self):
        self.assertFalse(is_reset_keydown(SimpleNamespace(
            type=769, key=ord('r'), scancode=21), PygameStub))

    def test_auto_repeat_not_reset(self):
        self.assertFalse(is_reset_keydown(SimpleNamespace(
            type=768, key=ord('r'), scancode=21, repeat=1), PygameStub))

    def test_sdl_scancode_fallback(self):
        pg = SimpleNamespace(KEYDOWN=768, K_r=ord('r'))
        self.assertTrue(is_reset_keydown(SimpleNamespace(
            type=768, key=ord('к'), scancode=21), pg))


if __name__ == '__main__':
    unittest.main()
