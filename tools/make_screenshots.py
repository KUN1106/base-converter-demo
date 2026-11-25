# -*- coding: utf-8 -*-
"""自动生成 README 用的运行截图。

这个脚本不是程序功能的一部分，只是开发时用来"摆好姿势再拍照"的小工具：

    python tools/make_screenshots.py

它会把窗口置顶，依次切换到几个有代表性的步骤，截取窗口画面存到 docs/screenshots/。
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from PIL import ImageGrab

from conversion_core import BASE_NAME
from conversion_ui import ConverterApp

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "docs", "screenshots")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    root = tk.Tk()
    root.attributes("-topmost", True)
    app = ConverterApp(root)
    root.geometry("1280x820+60+40")
    root.update()
    time.sleep(1.0)

    def shot(name: str) -> None:
        for _ in range(6):
            root.update_idletasks()
            root.update()
            time.sleep(0.12)
        # 进程默认不是 DPI 感知的，winfo_* 返回的是逻辑像素，而 ImageGrab 用的是物理像素
        scale = ImageGrab.grab().size[0] / root.winfo_screenwidth()
        x, y = root.winfo_rootx() * scale, root.winfo_rooty() * scale
        w, h = root.winfo_width() * scale, root.winfo_height() * scale
        img = ImageGrab.grab(bbox=(int(x), int(y), int(x + w), int(y + h)))
        path = os.path.join(OUT_DIR, name)
        img.save(path)
        print("saved", path, img.size)

    def convert(value: str, src: int, dst: int, step_index: int) -> None:
        app.var_value.set(value)
        app.var_src.set(BASE_NAME[src])
        app.var_dst.set(BASE_NAME[dst])
        app.convert()
        if step_index is not None:
            app._show_step(step_index)
        shot_step = None
        return shot_step

    # 1) 十进制 -> 二进制：除基取余的中途
    convert("45.625", 10, 2, 4)
    shot("01_dec_to_bin_div.png")

    # 2) 十进制 -> 二进制：乘基取整
    convert("45.625", 10, 2, 11)
    shot("02_dec_to_bin_mul.png")

    # 3) 二进制 -> 十进制：按权展开
    convert("101101.101", 2, 10, 6)
    shot("03_bin_to_dec_weight.png")

    # 4) 二进制 -> 八进制：分组法（小数部分那一组）
    convert("1101101.101", 2, 8, 4)
    shot("04_bin_to_oct_group.png")

    # 5) 最终结果
    convert("45.625", 10, 2, len(app.steps) - 1)
    shot("05_result.png")

    # 6) 无限循环小数（0.1 -> 二进制）的结果提示
    convert("0.1", 10, 2, len(app.steps) - 1)
    shot("06_approx.png")

    root.destroy()


if __name__ == "__main__":
    main()
