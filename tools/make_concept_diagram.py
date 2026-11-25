# -*- coding: utf-8 -*-
"""生成设计文档里用的概念示意图：同一个数在四种进制下的写法。

    python tools/make_concept_diagram.py

输出：docs/concept.png
"""

import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 640
NAVY = "#1B2A4A"
BLUE = "#2563EB"
AMBER = "#F59E0B"
GREEN = "#15803D"
GRAY = "#94A3B8"
INK = "#334155"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "concept.png")

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"


def font(size: int, bold: bool = False):
    path = FONT_BOLD if bold and os.path.exists(FONT_BOLD) else FONT
    return ImageFont.truetype(path, size)


def card(draw, box, color, value, label, value_size=52, label_size=20):
    draw.rounded_rectangle(box, radius=26, fill=color)
    x1, y1, x2, y2 = box
    f_value = font(value_size, bold=True)
    f_label = font(label_size)
    vw = draw.textlength(value, font=f_value)
    lh = draw.textlength(label, font=f_label)
    draw.text(((x1 + x2 - vw) / 2, y1 + (y2 - y1) / 2 - value_size * 0.78),
              value, font=f_value, fill="white")
    draw.text(((x1 + x2 - lh) / 2, y1 + (y2 - y1) / 2 + value_size * 0.42),
              label, font=f_label, fill="white")


def arrow(draw, start, end, color=GRAY, width=4):
    draw.line([start, end], fill=color, width=width)
    # 箭头
    import math
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    size = 16
    left = (end[0] - size * math.cos(angle - 0.45), end[1] - size * math.sin(angle - 0.45))
    right = (end[0] - size * math.cos(angle + 0.45), end[1] - size * math.sin(angle + 0.45))
    draw.polygon([end, left, right], fill=color)
    r = 5
    draw.ellipse([start[0] - r, start[1] - r, start[0] + r, start[1] + r], fill=color)


def main():
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    # 中心：十进制
    center = (420, 240, 780, 400)
    card(d, center, NAVY, "45", "十进制", value_size=78, label_size=22)

    # 三个卫星
    card(d, (60, 60, 330, 180), BLUE, "101101", "二进制", value_size=40, label_size=18)
    card(d, (500, 40, 700, 150), AMBER, "55", "八进制", value_size=44, label_size=18)
    card(d, (870, 60, 1140, 180), GREEN, "2D", "十六进制", value_size=44, label_size=18)

    # 连线
    arrow(d, (330, 150), (430, 250))
    arrow(d, (600, 150), (600, 235))
    arrow(d, (870, 150), (770, 250))

    # 底部说明
    f_note = font(26)
    note = "同一个数，四种写法：二进制 101101 = 八进制 55 = 十进制 45 = 十六进制 2D"
    nw = d.textlength(note, font=f_note)
    d.text(((W - nw) / 2, 500), note, font=f_note, fill=INK)

    f_sub = font(20)
    sub = "演示器要讲清楚的不是结果，而是它们之间怎么一步一步换算"
    sw = d.textlength(sub, font=f_sub)
    d.text(((W - sw) / 2, 552), sub, font=f_sub, fill="#64748B")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    main()
