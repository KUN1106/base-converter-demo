# -*- coding: utf-8 -*-
"""生成程序图标 assets/app.ico。

    python tools/make_icon.py
"""

import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets")
OUT = os.path.join(OUT_DIR, "app.ico")

NAVY = "#1B2A4A"
AMBER = "#F59E0B"


def make(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    radius = int(size * 0.22)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=NAVY)

    # 底部一条琥珀色短横线，呼应界面里的强调色
    bar_h = max(2, int(size * 0.06))
    bar_w = int(size * 0.42)
    d.rounded_rectangle(
        [(size - bar_w) / 2, size * 0.74, (size + bar_w) / 2, size * 0.74 + bar_h],
        radius=max(1, bar_h // 2), fill=AMBER,
    )

    font_path = "C:/Windows/Fonts/msyhbd.ttc"
    f = ImageFont.truetype(font_path, int(size * 0.46))
    text = "进"
    box = d.textbbox((0, 0), text, font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    d.text(((size - w) / 2 - box[0], (size - h) / 2 - box[1] - size * 0.08),
           text, font=f, fill="white")
    return img


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    base = make(256)
    base.save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    base.save(os.path.join(OUT_DIR, "app.png"))
    print("saved", OUT)


if __name__ == "__main__":
    main()
