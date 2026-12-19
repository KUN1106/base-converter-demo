# -*- coding: utf-8 -*-
"""conversion_core 的单元测试。

运行方式：
    python -m unittest discover -s tests -v
"""

import unittest
from fractions import Fraction

from conversion_core import (
    BASE_NAME,
    ConversionError,
    build_conversion,
    fmt,
    parse_number,
)


class TestParse(unittest.TestCase):
    def test_parse_integer(self):
        n = parse_number("45", 10)
        self.assertEqual(n.int_value, 45)
        self.assertEqual(n.fraction, 0)

    def test_parse_fraction_exact(self):
        n = parse_number("0.625", 10)
        self.assertEqual(n.fraction, Fraction(5, 8))

    def test_parse_binary(self):
        n = parse_number("101101.101", 2)
        self.assertEqual(n.int_value, 45)
        self.assertEqual(n.fraction, Fraction(5, 8))

    def test_parse_hex(self):
        n = parse_number("2D.A", 16)
        self.assertEqual(n.int_value, 45)
        self.assertEqual(n.fraction, Fraction(10, 16))

    def test_parse_negative(self):
        n = parse_number("-45", 10)
        self.assertTrue(n.negative)
        self.assertEqual(n.value, -45)

    def test_reject_illegal_char(self):
        with self.assertRaises(ConversionError):
            parse_number("129", 8)          # 9 不是八进制数字
        with self.assertRaises(ConversionError):
            parse_number("10A2", 2)         # A 不是二进制数字
        with self.assertRaises(ConversionError):
            parse_number("", 10)
        with self.assertRaises(ConversionError):
            parse_number("1.2.3", 10)


class TestDecToBin(unittest.TestCase):
    def test_integer(self):
        r = build_conversion("45", 10, 2)
        self.assertEqual(r.text, "101101")
        self.assertFalse(r.approx)

    def test_fraction_exact(self):
        r = build_conversion("45.625", 10, 2)
        self.assertEqual(r.text, "101101.101")

    def test_fraction_repeating(self):
        r = build_conversion("0.1", 10, 2)
        self.assertTrue(r.approx)
        self.assertTrue(r.text.startswith("0.000110011"))

    def test_to_hex(self):
        self.assertEqual(build_conversion("255", 10, 16).text, "FF")
        self.assertEqual(build_conversion("0.5", 10, 16).text, "0.8")
        # 讲解文字要写明目标进制，不能固定写成「二进制位」
        notes = [s.note for s in build_conversion("0.5", 10, 16).steps if s.kind == "note"]
        self.assertTrue(any("十六进制位" in n for n in notes))
        self.assertFalse(any("二进制位" in n for n in notes))

    def test_zero(self):
        r = build_conversion("0", 10, 2)
        self.assertEqual(r.text, "0")


class TestBinToDec(unittest.TestCase):
    def test_integer(self):
        r = build_conversion("101101", 2, 10)
        self.assertEqual(r.text, "45")

    def test_fraction(self):
        r = build_conversion("101101.101", 2, 10)
        self.assertEqual(r.text, "45.625")

    def test_hex_to_dec(self):
        self.assertEqual(build_conversion("FF", 16, 10).text, "255")
        self.assertEqual(build_conversion("2D.A", 16, 10).text, "45.625")

    def test_oct_to_dec(self):
        self.assertEqual(build_conversion("17", 8, 10).text, "15")


class TestGrouping(unittest.TestCase):
    def test_bin_to_oct(self):
        r = build_conversion("101101", 2, 8)
        self.assertEqual(r.text, "55")
        r2 = build_conversion("101101.101", 2, 8)
        self.assertEqual(r2.text, "55.5")

    def test_bin_to_hex(self):
        self.assertEqual(build_conversion("101101", 2, 16).text, "2D")
        self.assertEqual(build_conversion("1111101011", 2, 16).text, "3EB")

    def test_oct_to_bin(self):
        self.assertEqual(build_conversion("55", 8, 2).text, "101101")
        self.assertEqual(build_conversion("55.5", 8, 2).text, "101101.101")

    def test_hex_to_bin(self):
        self.assertEqual(build_conversion("2D", 16, 2).text, "101101")


class TestOctHex(unittest.TestCase):
    def test_oct_to_hex(self):
        self.assertEqual(build_conversion("55", 8, 16).text, "2D")

    def test_hex_to_oct(self):
        self.assertEqual(build_conversion("2D", 16, 8).text, "55")


class TestSteps(unittest.TestCase):
    def test_steps_are_ordered_and_renderable(self):
        r = build_conversion("45.625", 10, 2)
        self.assertGreater(len(r.steps), 5)
        # 第一步是思路说明，最后一步是结果
        self.assertEqual(r.steps[0].kind, "note")
        self.assertEqual(r.steps[-1].kind, "result")
        # 每个除法步骤都带着当前行为高亮数据
        div_steps = [s for s in r.steps if s.kind == "div"]
        self.assertEqual(len(div_steps), 6)     # 45 -> 22 -> 11 -> 5 -> 2 -> 1 -> 0
        self.assertEqual(div_steps[-1].data["rows"][-1]["remainder"], 1)

    def test_same_base_rejected(self):
        with self.assertRaises(ConversionError):
            build_conversion("10", 10, 10)

    def test_fmt(self):
        self.assertEqual(fmt(Fraction(5, 8)), "0.625")
        self.assertEqual(fmt(Fraction(3)), "3")


if __name__ == "__main__":
    unittest.main()
