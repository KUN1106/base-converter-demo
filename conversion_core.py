# -*- coding: utf-8 -*-
"""进位制转换步骤演示器 —— 核心算法模块

本模块只做三件事：

1. 解析用户输入的 2 / 8 / 10 / 16 进制数（支持小数、负数）；
2. 把"转换过程"拆成一个个可以单独讲解、单独绘制的小步骤；
3. 给出最终结果与文字总结。

设计原则：
- **纯逻辑，零 GUI 依赖**，方便单独做单元测试（见 tests/test_core.py）；
- 每一步都用 :class:`Step` 描述，``data`` 字段里放的是**结构化数据**而不是字符串，
  界面层据此自己决定怎么画，从而做到「算法」与「绘制」彻底解耦。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------- 基础常量

DIGITS = "0123456789ABCDEF"
SUPPORTED_BASES = (2, 8, 10, 16)
BASE_NAME = {2: "二进制", 8: "八进制", 10: "十进制", 16: "十六进制"}
BASE_SUFFIX = {2: "₂", 8: "₈", 10: "₁₀", 16: "₁₆"}

# 小数部分最多演示多少位（超出即视为无限循环小数，结果标记为近似值）
MAX_FRAC_DIGITS = 12

# 上标数字映射，用于把 2^3 显示成 2³
_SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sup(n: int) -> str:
    """把整数转换成上标形式，例如 3 -> '³'，-2 -> '⁻²'。"""
    return str(n).translate(_SUP)


def fmt(value: Fraction | int | float) -> str:
    """把分数漂亮地显示成十进制字符串（最多 6 位小数，去掉多余的 0）。"""
    f = Fraction(value)
    if f.denominator == 1:
        return str(f.numerator)
    text = f"{float(f):.6f}".rstrip("0").rstrip(".")
    return text or "0"


class ConversionError(ValueError):
    """输入不合法时抛出，由界面层捕获后用中文提示用户。"""


# ---------------------------------------------------------------- 数据结构


@dataclass
class ParsedNumber:
    """一个已经被解析、校验过的数（记录原字符串形式，便于分组转换时保留位序列）。"""

    negative: bool
    int_digits: str      # 原始整数位，例如 "101101"
    frac_digits: str     # 原始小数位，例如 "101"
    base: int

    @property
    def int_value(self) -> int:
        return int(self.int_digits, self.base) if self.int_digits else 0

    @property
    def fraction(self) -> Fraction:
        """小数部分的精确值（用分数表示，避免二进制浮点误差）。"""
        total = Fraction(0)
        for i, ch in enumerate(self.frac_digits):
            total += Fraction(DIGITS.index(ch), self.base ** (i + 1))
        return total

    @property
    def value(self) -> Fraction:
        v = Fraction(self.int_value) + self.fraction
        return -v if self.negative else v


@dataclass
class Step:
    """一步演示。``data`` 里的结构化数据供界面层绘制。"""

    kind: str                     # div / mul / weight / group / read / result / note
    title: str                    # 步骤标题（画在画布左上角）
    note: str                     # 详细讲解（右侧说明面板）
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversionResult:
    """一次完整转换的产物。"""

    text: str                     # 最终结果字符串，例如 "101101.101"
    approx: bool                  # 小数部分是否因为无限循环被截断
    steps: List[Step]
    summary: str                  # 一句话总结，例如 "十进制 45.625 = 二进制 101101.101"
    formula: str                  # 本次转换使用的核心方法


# ---------------------------------------------------------------- 输入解析


def parse_number(text: str, base: int) -> ParsedNumber:
    """解析并校验用户输入。

    :raises ConversionError: 输入为空、字符非法、进制不支持等
    """
    if base not in SUPPORTED_BASES:
        raise ConversionError(f"暂不支持 {base} 进制，请选择 2 / 8 / 10 / 16。")

    raw = (text or "").strip().upper().replace(" ", "")
    if not raw:
        raise ConversionError("请输入需要转换的数值。")

    negative = raw.startswith("-")
    if negative:
        raw = raw[1:]
    if raw.startswith("+"):
        raw = raw[1:]

    if raw.count(".") > 1:
        raise ConversionError("小数点最多只能有一个。")

    int_s, _, frac_s = raw.partition(".")
    if int_s == "" and frac_s == "":
        raise ConversionError("数值不能为空。")
    int_s = int_s or "0"

    valid = DIGITS[:base]
    for ch in int_s + frac_s:
        if ch not in valid:
            raise ConversionError(f"字符 “{ch}” 不是 {BASE_NAME[base]} 的合法数字。")

    return ParsedNumber(negative, int_s, frac_s, base)


# ---------------------------------------------------------------- 十进制 -> R 进制


def _division_steps(int_value: int, base: int) -> Tuple[str, List[Step]]:
    """整数部分：除基取余，倒序排列。每做一次除法生成一个 Step。"""
    steps: List[Step] = []
    rows: List[Dict[str, Any]] = []
    digits: List[str] = []
    q = int_value

    while True:
        remainder = q % base
        next_q = q // base
        rows.append({"dividend": q, "quotient": next_q, "remainder": remainder})
        digits.append(DIGITS[remainder])
        steps.append(
            Step(
                "div",
                f"第 {len(rows)} 次除法：{q} ÷ {base} = {next_q} …… 余 {remainder}",
                f"{q} 除以 {base}，商 {next_q}、余数 {remainder}。"
                f"这个余数 {DIGITS[remainder]} 就是当前位的数字，"
                f"先把它记在一边；因为是从低位开始算，最后要**倒着**读。",
                {"rows": rows.copy(), "active": len(rows) - 1,
                 "divisor": base, "digits": "".join(reversed(digits))},
            )
        )
        q = next_q
        if q == 0:
            break

    int_str = "".join(reversed(digits))
    steps.append(
        Step(
            "read",
            "倒序读出余数",
            f"除基取余法是「先得到低位、后得到高位」，所以要把余数从下往上读，"
            f"得到整数部分 {int_str}。",
            {"digits": int_str, "order": "reverse", "base": base},
        )
    )
    return int_str, steps


def _multiply_steps(frac: Fraction, base: int) -> Tuple[str, List[Step], bool]:
    """小数部分：乘基取整，正序排列。

    :return: (小数位字符串, 步骤列表, 是否为近似值)
    """
    steps: List[Step] = []
    rows: List[Dict[str, Any]] = []
    digits: List[str] = []
    approx = False

    if frac == 0:
        return "", steps, False

    steps.append(
        Step(
            "note",
            "小数部分：乘基取整",
            f"小数部分每次乘以 {base}，乘出来的**整数部分**就是新的二进制位，"
            f"剩下的小数部分继续参与下一次乘法。",
            {},
        )
    )

    f = frac
    while f != 0:
        if len(digits) >= MAX_FRAC_DIGITS:
            approx = True
            steps.append(
                Step(
                    "note",
                    "小数部分出现循环",
                    f"已经算了 {MAX_FRAC_DIGITS} 位仍没有回到 0，说明该小数在 {BASE_NAME[base]} 下"
                    f"是无限循环小数，这里截断为近似值（结果后面标 …）。",
                    {},
                )
            )
            break

        product = f * base
        digit = product.numerator // product.denominator   # floor
        rest = product - digit
        rows.append({"before": f, "product": product, "digit": digit, "after": rest})
        digits.append(DIGITS[digit])
        steps.append(
            Step(
                "mul",
                f"第 {len(rows)} 次乘法：{fmt(f)} × {base} = {fmt(product)}",
                f"{fmt(f)} × {base} = {fmt(product)}，整数部分是 {digit}，"
                f"把它作为小数点后第 {len(digits)} 位；剩下 {fmt(rest)} 继续乘 {base}。",
                {"rows": rows.copy(), "active": len(rows) - 1,
                 "base": base, "digits": "".join(digits)},
            )
        )
        f = rest

    frac_str = "".join(digits)
    steps.append(
        Step(
            "read",
            "正序读出整数部分",
            f"乘基取整是「先得到高位、后得到低位」，所以小数部分要**顺着**读，得到 {frac_str}。",
            {"digits": frac_str, "order": "forward", "base": base},
        )
    )
    return frac_str, steps, approx


# ---------------------------------------------------------------- R 进制 -> 十进制


def _expansion_steps(int_digits: str, frac_digits: str, base: int) -> Tuple[Fraction, List[Step]]:
    """按权展开：每一位数字 × 基数^权值，再逐项累加。"""
    digits = [DIGITS.index(ch) for ch in (int_digits + frac_digits)]
    point = len(int_digits)
    terms: List[Dict[str, Any]] = []
    total = Fraction(0)
    steps: List[Step] = [
        Step(
            "note",
            "转换思路：按权展开",
            f"每一位数字都要乘上它对应的「权」——也就是 {base} 的若干次幂。"
            f"小数点左边权值是 0、1、2…，右边是 -1、-2…，最后把所有项加起来。",
            {},
        )
    ]

    for i, digit in enumerate(digits):
        exp = point - 1 - i
        value = Fraction(digit) * (Fraction(base) ** exp)
        total += value
        terms.append({"digit": digit, "exp": exp, "value": value})
        steps.append(
            Step(
                "weight",
                f"第 {i + 1} 位：{digit} × {base}{sup(exp)} = {fmt(value)}",
                f"数字 {digit} 在第 {i + 1} 位，权值是 {base}{sup(exp)}，"
                f"所以这一项等于 {fmt(value)}；累加到目前为止是 {fmt(total)}。",
                {"digits": digits, "point": point, "base": base,
                 "active": i, "terms": terms.copy(), "partial": total},
            )
        )

    steps.append(
        Step(
            "read",
            "把所有项相加",
            " + ".join(f"{t['digit']}×{base}{sup(t['exp'])}" for t in terms) + f" = {fmt(total)}",
            {"digits": fmt(total), "order": "sum", "base": 10},
        )
    )
    return total, steps


# ---------------------------------------------------------------- 二进制 <-> 八/十六进制（分组法）


def _grouping_steps(parsed: ParsedNumber, src: int, dst: int) -> Tuple[str, str, List[Step]]:
    """二进制与八/十六进制之间的分组转换。

    :return: (整数部分字符串, 小数部分字符串, 步骤列表)
    """
    group_size = 4 if 16 in (src, dst) else 3
    steps: List[Step] = []
    groups: List[Dict[str, Any]] = []

    steps.append(
        Step(
            "note",
            f"转换思路：{group_size} 位一组",
            f"{BASE_NAME[dst]} 的一位正好对应 {group_size} 位二进制"
            f"（因为 2^{group_size} = {2 ** group_size}）。"
            f"以小数点为界：整数部分向左每 {group_size} 位一组，小数部分向右每 {group_size} 位一组，"
            f"不足的补 0。",
            {},
        )
    )

    if src == 2:
        int_pad = "0" * ((-len(parsed.int_digits)) % group_size) + parsed.int_digits
        frac_pad = parsed.frac_digits + "0" * ((-len(parsed.frac_digits)) % group_size)
        for chunk in [int_pad[i:i + group_size] for i in range(0, len(int_pad), group_size)]:
            value = int(chunk, 2)
            groups.append({"bits": chunk, "digit": DIGITS[value], "value": value, "is_frac": False})
        for chunk in [frac_pad[i:i + group_size] for i in range(0, len(frac_pad), group_size)]:
            value = int(chunk, 2)
            groups.append({"bits": chunk, "digit": DIGITS[value], "value": value, "is_frac": True})
    else:
        for ch in parsed.int_digits:
            value = DIGITS.index(ch)
            groups.append({"bits": format(value, f"0{group_size}b"), "digit": ch, "value": value, "is_frac": False})
        for ch in parsed.frac_digits:
            value = DIGITS.index(ch)
            groups.append({"bits": format(value, f"0{group_size}b"), "digit": ch, "value": value, "is_frac": True})

    for i, group in enumerate(groups):
        if src == 2:
            note = (f"{group['bits']} 这 {group_size} 位二进制按权展开等于 {group['value']}，"
                    f"写成 {BASE_NAME[dst]} 一位就是 {group['digit']}。")
        else:
            note = (f"{BASE_NAME[src]} 的 {group['digit']} 等于 {group['value']}，"
                    f"写成 {group_size} 位二进制就是 {group['bits']}。")
        steps.append(
            Step(
                "group",
                f"第 {i + 1} 组：{group['bits']} → {group['digit']}",
                note,
                {"groups": groups[: i + 1], "active": i, "group_size": group_size,
                 "src": src, "dst": dst},
            )
        )

    # 二进制 -> 八/十六进制时每组产出一个字符；反之每组产出 group_size 个二进制位
    key = "digit" if src == 2 else "bits"
    int_str = "".join(g[key] for g in groups if not g["is_frac"])
    frac_str = "".join(g[key] for g in groups if g["is_frac"])
    int_str = int_str.lstrip("0") or "0"      # 分组补的 0 不是有效数字
    frac_str = frac_str.rstrip("0")
    return int_str, frac_str, steps


# ---------------------------------------------------------------- 总入口


def build_conversion(text: str, src_base: int, dst_base: int) -> ConversionResult:
    """根据源进制 / 目标进制自动选择最合适的方法，并生成完整步骤。

    路由策略：

    - 十进制 → R 进制：除基取余 + 乘基取整
    - R 进制 → 十进制：按权展开
    - 二进制 ↔ 八 / 十六进制：分组法（最快，也最能体现位权的含义）
    - 八进制 ↔ 十六进制：先按权展开到十进制，再除基取余
    """
    src_base, dst_base = int(src_base), int(dst_base)
    for b in (src_base, dst_base):
        if b not in SUPPORTED_BASES:
            raise ConversionError(f"暂不支持 {b} 进制，请选择 2 / 8 / 10 / 16。")
    if src_base == dst_base:
        raise ConversionError("源进制与目标进制相同，请换一个目标进制。")

    parsed = parse_number(text, src_base)
    steps: List[Step] = []

    if parsed.negative:
        steps.append(
            Step("note", "符号处理",
                 "负数只是多一个符号位，数值部分按绝对值转换即可，最后把负号补回去。", {})
        )

    approx = False
    formula = ""

    if src_base == 10:
        formula = "整数：除基取余，倒序读；小数：乘基取整，正序读"
        steps.append(
            Step(
                "note",
                "转换思路：除基取余 + 乘基取整",
                f"整数部分 {parsed.int_digits} 连续除以 {dst_base}，每次记下余数；"
                f"小数部分 .{parsed.frac_digits} 连续乘以 {dst_base}，每次取走整数部分。",
                {},
            )
        )
        int_str, s1 = _division_steps(parsed.int_value, dst_base)
        frac_str, s2, approx = _multiply_steps(parsed.fraction, dst_base)
        steps += s1 + s2

    elif dst_base == 10:
        formula = "按权展开：每位数字 × 基数^权值，再求和"
        total, steps_exp = _expansion_steps(parsed.int_digits, parsed.frac_digits, src_base)
        steps += steps_exp
        int_str, frac_str = _split_decimal(total)
        if parsed.negative:
            total = -total
        _ = total

    elif src_base == 2 and dst_base in (8, 16):
        formula = f"{4 if dst_base == 16 else 3} 位一组：二进制 ↔ {BASE_NAME[dst_base]}"
        int_str, frac_str, steps_grp = _grouping_steps(parsed, src_base, dst_base)
        steps += steps_grp

    elif src_base in (8, 16) and dst_base == 2:
        formula = f"{4 if src_base == 16 else 3} 位一组：{BASE_NAME[src_base]} ↔ 二进制"
        int_str, frac_str, steps_grp = _grouping_steps(parsed, src_base, dst_base)
        steps += steps_grp

    else:  # 八进制 <-> 十六进制，借助十进制中转
        formula = "先按权展开成十进制，再除基取余"
        total, steps_exp = _expansion_steps(parsed.int_digits, parsed.frac_digits, src_base)
        steps += steps_exp
        steps.append(
            Step(
                "note",
                "中转十进制",
                f"{BASE_NAME[src_base]} 数先按权展开，得到十进制 {fmt(total)}；"
                f"接下来把它转换成 {BASE_NAME[dst_base]}。",
                {},
            )
        )
        int_str, s_div = _division_steps(int(total), dst_base)
        frac_str, s_mul, approx = _multiply_steps(total - int(total), dst_base)
        steps += s_div + s_mul

    sign = "-" if parsed.negative else ""
    int_str = int_str or "0"
    result_text = sign + int_str + (("." + frac_str) if frac_str else "")

    steps.append(
        Step(
            "result",
            "转换完成",
            f"{BASE_NAME[src_base]} {parsed.int_digits}"
            f"{'.' + parsed.frac_digits if parsed.frac_digits else ''}"
            f" 转换成 {BASE_NAME[dst_base]} 的结果是 {result_text}{'…' if approx else ''}。",
            {"result": result_text, "approx": approx, "int": int_str, "frac": frac_str,
             "negative": parsed.negative, "base": dst_base},
        )
    )

    summary = (
        f"{BASE_NAME[src_base]} {sign}{parsed.int_digits}"
        f"{'.' + parsed.frac_digits if parsed.frac_digits else ''}"
        f" = {BASE_NAME[dst_base]} {result_text}{'…' if approx else ''}"
    )
    return ConversionResult(result_text, approx, steps, summary, formula)


def _split_decimal(total: Fraction) -> Tuple[str, str]:
    """把按权展开得到的十进制结果拆成整数位与小数位（十进制下一定是有限小数）。"""
    int_part = int(total)
    frac_part = total - int_part
    if frac_part == 0:
        return str(int_part), ""
    # 十进制分数一定是 10 的幂分之一，直接按位展开
    digits = []
    f = frac_part
    while f != 0 and len(digits) < MAX_FRAC_DIGITS:
        f *= 10
        d = int(f)
        digits.append(str(d))
        f -= d
    return str(int_part), "".join(digits)
