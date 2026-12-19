# -*- coding: utf-8 -*-
"""界面冒烟测试：驱动真实窗口逐项检查操作是否生效。

这个脚本不是程序功能的一部分，只是测试时使用的小工具：

    python tools/ui_smoke_test.py

它会依次执行回车转换、方向键切换步骤、自动播放、日志跳转、外观切换、
非法输入等操作，并把每一项的结果打印出来，最后给出合计。
"""

import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk

from conversion_core import BASE_NAME
from conversion_ui import ConverterApp


def main() -> None:
    passed = 0
    total = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal passed, total
        total += 1
        passed += 1 if ok else 0
        print(("通过" if ok else "未通过"), "|", name, ("| " + detail) if detail else "")

    def pump(n: int = 4) -> None:
        for _ in range(n):
            root.update_idletasks()
            root.update()

    root = tk.Tk()
    app = ConverterApp(root)
    root.geometry("1280x820+40+30")
    pump()

    def set_input(text: str, src: int, dst: int) -> None:
        app.var_value.set(text)
        app.var_src.set(BASE_NAME[src])
        app.var_dst.set(BASE_NAME[dst])

    # 1 回车开始转换
    set_input("45.625", 10, 2)
    app.entry.event_generate("<Return>")
    pump()
    n = len(app.steps)
    check("回车开始转换", n > 10 and app.index == 0, "共 %d 步，停在第 %d 步" % (n, app.index + 1))

    # 2 右方向键前进
    root.event_generate("<Right>")
    pump()
    check("右方向键前进一步", app.index == 1, "当前第 %d 步" % (app.index + 1))

    # 3 左方向键后退
    root.event_generate("<Left>")
    pump()
    check("左方向键后退一步", app.index == 0)

    # 4 最后一步不再前进
    app._show_step(n - 1)
    root.event_generate("<Right>")
    pump()
    check("最后一步按右方向键不再前进", app.index == n - 1)

    # 5 空格开始 / 暂停自动播放
    app._show_step(0)
    root.event_generate("<space>")
    pump()
    started = app.auto_playing
    root.event_generate("<space>")
    pump()
    check("空格开始并暂停自动播放", started and not app.auto_playing)

    # 6 回到第 1 步
    app._show_step(5)
    app.reset_steps()
    pump()
    check("回到第 1 步", app.index == 0)

    # 7 点击步骤日志跳转
    app._show_step(0)
    pump()
    line = min(4, n)
    box = app.txt_log.bbox("%d.0" % line)
    if box:
        x = box[0] + 10
        y = box[1] + box[3] // 2
        app._on_log_click(types.SimpleNamespace(x=x, y=y))
        pump()
        check("点击步骤日志跳转", app.index == line - 1,
              "点击第 %d 行，当前第 %d 步" % (line, app.index + 1))
    else:
        check("点击步骤日志跳转", False, "取不到日志行的位置")

    # 8 切换外观后停留在原步骤
    app._show_step(6)
    before = app.index
    app.toggle_theme()
    pump()
    light = app.theme
    app.toggle_theme()
    pump()
    check("切换外观后停留在原步骤",
          light == "light" and app.theme == "dark" and app.index == before)

    # 9-11 非法输入不崩溃
    for name, text, src, dst in (("八进制输入 129", "129", 8, 10),
                                 ("空输入", "", 10, 2),
                                 ("源进制与目标进制相同", "10", 10, 10)):
        set_input(text, src, dst)
        app.convert()
        pump()
        check(name + "给出提示",
              app.lbl_step_title.cget("text") == "输入有误" and bool(root.winfo_exists()))

    # 12 恢复一次合法转换
    set_input("725", 8, 16)
    app.convert()
    pump()
    check("八进制 725 转十六进制",
          app.result is not None and app.result.text == "1D5",
          app.result.text if app.result else "")

    # 13 随机示例
    app.load_random_example()
    pump()
    check("随机示例", bool(app.var_value.get()) and bool(root.winfo_exists()),
          "数值为「%s」" % app.var_value.get())

    # 14 清空
    app.clear_all()
    pump()
    check("清空", app.var_value.get() == "")

    # 15 最小窗口
    root.geometry("1240x700")
    pump(8)
    check("最小窗口 1240x700 下正常显示",
          app.canvas.winfo_width() > 500 and app.canvas.winfo_height() > 100,
          "画布 %d x %d" % (app.canvas.winfo_width(), app.canvas.winfo_height()))

    # 16 关闭窗口
    root.destroy()
    check("关闭窗口", True)

    print("合计：%d 项，通过 %d 项，未通过 %d 项" % (total, passed, total - passed))


if __name__ == "__main__":
    main()
