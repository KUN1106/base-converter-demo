# -*- coding: utf-8 -*-
"""进位制转换步骤演示器 —— 界面层

职责划分：
- :mod:`conversion_core` 只负责"算"，输出一串带结构化数据的 :class:`Step`；
- 本模块只负责"画"和"交互"：根据 Step.kind 选择绘制函数，把每一步动画化。

界面分三块：
- 左上：输入区与步骤控制条；
- 左中：Canvas 画布，负责把当前步骤画成图（除法竖式 / 乘法表格 / 权值方块 / 分组框）；
- 左下：步骤日志，点击任意一行可跳转到对应步骤；
- 右侧：当前步骤的详细讲解、最终转换结果、知识点卡片。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, font as tkfont
from typing import List, Optional

from conversion_core import (
    BASE_NAME,
    BASE_SUFFIX,
    SUPPORTED_BASES,
    ConversionError,
    ConversionResult,
    Step,
    build_conversion,
    fmt,
    sup,
)

# ---------------- 配色（深蓝 + 琥珀高亮 + 绿色结果） ----------------
C_BG = "#EEF1F6"
C_HEADER = "#1B2A4A"
C_HEADER_SUB = "#A9B7CE"
C_CARD = "#FFFFFF"
C_TEXT = "#111827"
C_MUTED = "#6B7280"
C_LINE = "#D8DEE9"
C_ACCENT = "#2563EB"
C_ACTIVE_BG = "#FEF3C7"
C_ACTIVE_LINE = "#F59E0B"
C_RED = "#DC2626"
C_GREEN = "#15803D"

EXAMPLES = [
    ("45.625", 10, 2),
    ("101101.101", 2, 10),
    ("2D.A", 16, 2),
    ("0.1", 10, 2),
    ("1101101", 2, 8),
    ("725", 8, 16),
]


def _clean(text: str) -> str:
    """把 Markdown 加粗标记去掉，界面里用不着。"""
    return text.replace("**", "")


class ConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("进位制转换步骤演示器")
        root.geometry("1280x820")
        root.minsize(1080, 720)
        root.configure(bg=C_BG)

        self._init_fonts()
        self.steps: List[Step] = []
        self.index = 0
        self.result: Optional[ConversionResult] = None
        self.auto_playing = False
        self._after_id: Optional[str] = None

        self._build_layout()
        self._bind_shortcuts()
        self.root.after(60, self._load_example)

    # ------------------------------------------------------------------ 字体与样式

    def _init_fonts(self) -> None:
        families = set(tkfont.families())
        self.cn = next(
            (f for f in ("微软雅黑", "Microsoft YaHei", "思源黑体", "SimHei", "PingFang SC") if f in families),
            "TkDefaultFont",
        )
        self.mono = next(
            (f for f in ("Consolas", "Cascadia Mono", "JetBrains Mono", "Courier New") if f in families),
            "TkDefaultFont",
        )
        self.scale = 1.0

    def f(self, size: int, bold: bool = False, mono: bool = False) -> tuple:
        family = self.mono if mono else self.cn
        weight = "bold" if bold else "normal"
        return (family, max(8, int(round(size * self.scale))), weight)

    def _build_layout(self) -> None:
        # ---------------- 顶部标题栏 ----------------
        header = tk.Frame(self.root, bg=C_HEADER, height=74)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="进位制转换步骤演示器", font=self.f(21, bold=True),
                 fg="white", bg=C_HEADER).pack(pady=(11, 0))
        tk.Label(header, text="把「除基取余、乘基取整、按权展开、分组法」一步一步画给你看",
                 font=self.f(10), fg=C_HEADER_SUB, bg=C_HEADER).pack()

        body = tk.Frame(self.root, bg=C_BG)
        body.pack(fill="both", expand=True, padx=14, pady=10)

        # ======================================================== 左侧主区
        left = tk.Frame(body, bg=C_BG)
        left.pack(side="left", fill="both", expand=True)

        # ---------- ① 输入区 ----------
        ctrl = self._card(left, "①  输入与转换设置")
        ctrl.configure(height=122)
        ctrl.pack_propagate(False)
        ctrl.pack(fill="x")

        # 第一行：数值 + 源进制 + 目标进制 + 开始转换
        tk.Label(ctrl, text="数值", bg=C_CARD, fg=C_MUTED, font=self.f(10)).place(x=22, y=15)
        self.var_value = tk.StringVar(value="45.625")
        self.entry = tk.Entry(ctrl, textvariable=self.var_value, font=self.f(15, mono=True),
                              width=16, relief="solid", bd=1, justify="center")
        self.entry.place(x=68, y=8, height=36)
        self.entry.bind("<Return>", lambda _e: self.convert())

        tk.Label(ctrl, text="源进制", bg=C_CARD, fg=C_MUTED, font=self.f(10)).place(x=238, y=15)
        self.var_src = tk.StringVar(value="十进制")
        self.cmb_src = ttk.Combobox(ctrl, textvariable=self.var_src, state="readonly",
                                    values=[BASE_NAME[b] for b in SUPPORTED_BASES], width=6,
                                    font=self.f(11))
        self.cmb_src.place(x=292, y=10, height=32)

        tk.Label(ctrl, text="→", bg=C_CARD, fg=C_MUTED, font=self.f(13, bold=True)).place(x=378, y=12)

        tk.Label(ctrl, text="目标进制", bg=C_CARD, fg=C_MUTED, font=self.f(10)).place(x=412, y=15)
        self.var_dst = tk.StringVar(value="二进制")
        self.cmb_dst = ttk.Combobox(ctrl, textvariable=self.var_dst, state="readonly",
                                    values=[BASE_NAME[b] for b in SUPPORTED_BASES], width=6,
                                    font=self.f(11))
        self.cmb_dst.place(x=478, y=10, height=32)

        ttk.Button(ctrl, text="开始转换", command=self.convert).place(x=570, y=9, width=92, height=34)

        # 第二行：示例 / 清空 / 提示
        ttk.Button(ctrl, text="随机示例", command=self.load_random_example).place(x=22, y=68, width=88, height=30)
        ttk.Button(ctrl, text="清空", command=self.clear_all).place(x=118, y=68, width=66, height=30)

        self.var_hint = tk.StringVar(value="支持小数与负数，例如 45.625、-2D.A、101101.101")
        tk.Label(ctrl, textvariable=self.var_hint, bg=C_CARD, fg=C_MUTED,
                 font=self.f(9), anchor="w").place(x=200, y=68, relwidth=0.72, height=30)

        # ---------- 步骤控制条 ----------
        bar = tk.Frame(left, bg=C_BG)
        bar.pack(fill="x", pady=(8, 6))
        self.btn_prev = ttk.Button(bar, text="◀ 上一步", command=self.prev_step, width=11)
        self.btn_prev.pack(side="left")
        self.btn_next = ttk.Button(bar, text="下一步 ▶", command=self.next_step, width=11)
        self.btn_next.pack(side="left", padx=6)
        self.btn_auto = ttk.Button(bar, text="▶ 自动播放", command=self.toggle_auto, width=12)
        self.btn_auto.pack(side="left")
        self.btn_reset = ttk.Button(bar, text="↺ 回到第一步", command=self.reset_steps, width=12)
        self.btn_reset.pack(side="left", padx=6)

        self.var_progress = tk.StringVar(value="尚未开始转换")
        tk.Label(bar, textvariable=self.var_progress, bg=C_BG, fg=C_ACCENT,
                 font=self.f(10, bold=True)).pack(side="left", padx=10)

        tk.Label(bar, text="播放速度", bg=C_BG, fg=C_MUTED, font=self.f(9)).pack(side="left", padx=(18, 4))
        self.var_speed = tk.DoubleVar(value=900)
        ttk.Scale(bar, from_=200, to=2000, variable=self.var_speed, length=110).pack(side="left")

        # ---------- ② 可视化画布 ----------
        canvas_card = self._card(left, "②  转换过程可视化")
        canvas_card.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(canvas_card, bg=C_CARD, highlightthickness=0, height=300)
        self.canvas.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # ---------- ③ 步骤日志 ----------
        log_card = self._card(left, "③  步骤日志（点击任意行可跳转）")
        log_card.configure(height=190)
        log_card.pack_propagate(False)
        log_card.pack(fill="x", pady=(8, 0))

        log_inner = tk.Frame(log_card, bg=C_CARD)
        log_inner.pack(fill="both", expand=True, padx=6, pady=(6, 6))
        self.txt_log = tk.Text(log_inner, font=self.f(10), bg="#FAFBFD", fg=C_TEXT,
                               wrap="word", bd=0, highlightthickness=0, cursor="hand2")
        scroll = ttk.Scrollbar(log_inner, command=self.txt_log.yview)
        scroll.pack(side="right", fill="y")
        self.txt_log.pack(side="left", fill="both", expand=True)
        self.txt_log.config(yscrollcommand=scroll.set, state="disabled")
        self.txt_log.tag_configure("active", background=C_ACTIVE_BG, foreground="#7C2D12")
        self.txt_log.tag_configure("idx", foreground="#9CA3AF")
        self.txt_log.bind("<Button-1>", self._on_log_click)

        # ======================================================== 右侧说明区
        right = tk.Frame(body, bg=C_CARD, bd=1, relief="solid")
        right.pack(side="right", fill="y", padx=(10, 0))
        right.configure(width=372)
        right.pack_propagate(False)

        tk.Label(right, text="当前步骤", bg=C_CARD, fg=C_HEADER,
                 font=self.f(12, bold=True), anchor="w").pack(fill="x", padx=16, pady=(14, 4))
        self.lbl_step_no = tk.Label(right, text="准备就绪", bg=C_CARD, fg=C_MUTED,
                                    font=self.f(9), anchor="w")
        self.lbl_step_no.pack(fill="x", padx=16)
        self.lbl_step_title = tk.Label(right, text="", bg=C_CARD, fg=C_ACCENT,
                                       font=self.f(13, bold=True), anchor="w", justify="left",
                                       wraplength=330)
        self.lbl_step_title.pack(fill="x", padx=16, pady=(2, 0))

        self.txt_note = tk.Text(right, font=self.f(10), bg=C_CARD, fg="#374151",
                                wrap="word", bd=0, highlightthickness=0, height=7)
        self.txt_note.pack(fill="x", padx=16, pady=(6, 4))
        self.txt_note.insert("1.0", "输入一个数，选择源进制和目标进制，点击「开始转换」。\n\n"
                                    "每一步都会在画布上画出当前在算什么，右侧同步讲解。")
        self.txt_note.config(state="disabled")

        ttk.Separator(right).pack(fill="x", padx=16, pady=6)

        tk.Label(right, text="转换结果", bg=C_CARD, fg=C_HEADER,
                 font=self.f(12, bold=True), anchor="w").pack(fill="x", padx=16, pady=(4, 2))
        self.lbl_result = tk.Label(right, text="—", bg="#F8FAFC", fg=C_GREEN,
                                   font=self.f(22, bold=True, mono=True), pady=10)
        self.lbl_result.pack(fill="x", padx=16, pady=4)
        self.lbl_detail = tk.Label(right, text="", bg=C_CARD, fg=C_MUTED,
                                   font=self.f(9), anchor="w", justify="left")
        self.lbl_detail.pack(fill="x", padx=16)

        ttk.Separator(right).pack(fill="x", padx=16, pady=8)

        tk.Label(right, text="知识点", bg=C_CARD, fg=C_HEADER,
                 font=self.f(12, bold=True), anchor="w").pack(fill="x", padx=16, pady=(0, 2))
        self.txt_knowledge = tk.Text(right, font=self.f(9), bg=C_CARD, fg="#4B5563",
                                     wrap="word", bd=0, highlightthickness=0, height=9)
        self.txt_knowledge.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.txt_knowledge.insert(
            "1.0",
            "▸ 十进制 → R 进制\n"
            "   整数：除基取余，余数倒序读；\n"
            "   小数：乘基取整，整数正序读。\n\n"
            "▸ R 进制 → 十进制\n"
            "   按权展开：每位数字 × 基数^权值，再求和。\n\n"
            "▸ 二进制 ↔ 八 / 十六进制\n"
            "   以小数点为界分组，3 位一组对八进制，\n"
            "   4 位一组对十六进制，不足补 0。\n"
        )
        self.txt_knowledge.config(state="disabled")

    def _card(self, parent: tk.Widget, title: str) -> tk.LabelFrame:
        frame = tk.LabelFrame(parent, text=f" {title} ", font=self.f(11, bold=True),
                              bg=C_CARD, fg=C_HEADER, bd=1, relief="solid")
        return frame

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Left>", lambda _e: self.prev_step())
        self.root.bind("<Right>", lambda _e: self.next_step())
        self.root.bind("<space>", lambda _e: self.toggle_auto())
        self.root.bind("<Configure>", self._on_resize)

    # ------------------------------------------------------------------ 转换与导航

    @staticmethod
    def _base_of(name: str) -> int:
        for base, text in BASE_NAME.items():
            if text == name:
                return base
        return 10

    def convert(self) -> None:
        text = self.var_value.get().strip()
        src = self._base_of(self.var_src.get())
        dst = self._base_of(self.var_dst.get())
        try:
            result = build_conversion(text, src, dst)
        except ConversionError as exc:
            self.var_hint.set(f"输入有误：{exc}")
            return

        self.var_hint.set("支持小数与负数，例如 45.625、-2D.A、101101.101")
        self.result = result
        self.steps = result.steps
        self.index = 0
        self._stop_auto()
        self._fill_log()
        self.lbl_result.config(
            text=("≈ " if result.approx else "") + result.text + BASE_SUFFIX[dst],
            fg=C_GREEN,
        )
        self.lbl_detail.config(text=f"{BASE_NAME[src]} → {BASE_NAME[dst]}   |   {result.formula}")
        self._show_step(0)

    def _fill_log(self) -> None:
        self.txt_log.config(state="normal")
        self.txt_log.delete("1.0", "end")
        for i, step in enumerate(self.steps, start=1):
            self.txt_log.insert("end", f"{i:>2}  ", "idx")
            self.txt_log.insert("end", f"{step.title}\n")
        self.txt_log.config(state="disabled")

    def _show_step(self, index: int) -> None:
        if not self.steps:
            return
        self.index = max(0, min(index, len(self.steps) - 1))
        step = self.steps[self.index]

        # 画布
        self.canvas.delete("all")
        drawer = {
            "div": self._draw_div, "mul": self._draw_mul, "weight": self._draw_weight,
            "group": self._draw_group, "read": self._draw_read, "result": self._draw_result,
            "note": self._draw_note,
        }.get(step.kind, self._draw_note)
        drawer(step)

        # 右侧说明
        self.lbl_step_no.config(text=f"第 {self.index + 1} 步 / 共 {len(self.steps)} 步")
        self.lbl_step_title.config(text=step.title)
        self.txt_note.config(state="normal")
        self.txt_note.delete("1.0", "end")
        self.txt_note.insert("1.0", _clean(step.note))
        self.txt_note.config(state="disabled")

        # 进度与按钮
        self.var_progress.set(f"第 {self.index + 1} / {len(self.steps)} 步")
        self.btn_prev.config(state="normal" if self.index > 0 else "disabled")
        self.btn_next.config(state="normal" if self.index < len(self.steps) - 1 else "disabled")

        # 日志高亮
        self.txt_log.tag_remove("active", "1.0", "end")
        line = self.index + 1
        self.txt_log.tag_add("active", f"{line}.0", f"{line}.end")
        self.txt_log.see(f"{line}.0")

    def next_step(self) -> None:
        if self.steps and self.index < len(self.steps) - 1:
            self._show_step(self.index + 1)

    def prev_step(self) -> None:
        if self.steps and self.index > 0:
            self._show_step(self.index - 1)

    def reset_steps(self) -> None:
        self._stop_auto()
        if self.steps:
            self._show_step(0)

    def toggle_auto(self) -> None:
        if not self.steps:
            return
        if self.auto_playing:
            self._stop_auto()
        else:
            if self.index >= len(self.steps) - 1:
                self._show_step(0)
            self.auto_playing = True
            self.btn_auto.config(text="⏸ 暂停播放")
            self._auto_tick()

    def _auto_tick(self) -> None:
        if not self.auto_playing:
            return
        if self.index >= len(self.steps) - 1:
            self._stop_auto()
            return
        self.next_step()
        self._after_id = self.root.after(int(self.var_speed.get()), self._auto_tick)

    def _stop_auto(self) -> None:
        self.auto_playing = False
        if self._after_id:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        if hasattr(self, "btn_auto"):
            self.btn_auto.config(text="▶ 自动播放")

    def clear_all(self) -> None:
        self._stop_auto()
        self.var_value.set("")
        self.steps = []
        self.result = None
        self.index = 0
        self.var_progress.set("尚未开始转换")
        self.lbl_step_no.config(text="准备就绪")
        self.lbl_step_title.config(text="")
        self.lbl_result.config(text="—", fg=C_MUTED)
        self.lbl_detail.config(text="")
        self.txt_note.config(state="normal")
        self.txt_note.delete("1.0", "end")
        self.txt_note.insert("1.0", "输入一个数，选择源进制和目标进制，点击「开始转换」。")
        self.txt_note.config(state="disabled")
        self.txt_log.config(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.config(state="disabled")
        self.canvas.delete("all")
        self._draw_welcome()

    def load_random_example(self) -> None:
        import random
        value, src, dst = random.choice(EXAMPLES)
        self.var_value.set(value)
        self.var_src.set(BASE_NAME[src])
        self.var_dst.set(BASE_NAME[dst])
        self.convert()

    def _load_example(self) -> None:
        self.convert()

    def _on_log_click(self, event) -> None:
        try:
            line = int(self.txt_log.index(f"@{event.x},{event.y}").split(".")[0]) - 1
        except (ValueError, tk.TclError):
            return
        if 0 <= line < len(self.steps):
            self._stop_auto()
            self._show_step(line)

    def _on_resize(self, _event) -> None:
        width = self.root.winfo_width()
        new_scale = max(0.8, min(1.35, width / 1280))
        if abs(new_scale - self.scale) > 0.02:
            self.scale = new_scale
            if self.steps:
                self._show_step(self.index)

    # ------------------------------------------------------------------ 画布绘制

    def _draw_welcome(self) -> None:
        w = self.canvas.winfo_width()
        self.canvas.create_text(w / 2, 70, text="输入数值后点击「开始转换」",
                                font=self.f(16, bold=True), fill=C_TEXT)
        self.canvas.create_text(w / 2, 110, text="左侧选进制，右侧看讲解，画布上逐步演示",
                                font=self.f(11), fill=C_MUTED)

    def _draw_caption(self, step: Step) -> None:
        self.canvas.create_rectangle(14, 12, 20, 40, fill=C_ACCENT, outline="")
        self.canvas.create_text(30, 16, text=step.title, anchor="nw",
                                font=self.f(13, bold=True), fill=C_TEXT)

    def _draw_note(self, step: Step) -> None:
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.canvas.create_text(w / 2, h / 2 - 12, text=_clean(step.note),
                                font=self.f(12), fill="#374151", width=w - 160,
                                justify="center")

    # ---- 除基取余 ----
    def _draw_div(self, step: Step) -> None:
        c, w, h = self.canvas, self.canvas.winfo_width(), self.canvas.winfo_height()
        self._draw_caption(step)
        data = step.data
        rows, active, base = data["rows"], data["active"], data["divisor"]

        n = len(rows)
        top = 84
        # 行高自适应：步骤多时压紧，步骤少时放宽
        row_h = max(12, min(40, (h - top - 20) / max(n, 1)))
        num_size = 15 if row_h >= 26 else (13 if row_h >= 18 else 11)
        x_div, x_op, x_quot, x_rem = 140, 192, 322, 352

        c.create_text(x_rem + 24, top - 20, text="余数", font=self.f(9), fill=C_MUTED)
        c.create_text(x_quot - 6, top - 20, text="商", font=self.f(9), fill=C_MUTED, anchor="e")
        c.create_text(x_div - 6, top - 20, text="被除数", font=self.f(9), fill=C_MUTED, anchor="e")
        c.create_text(w - 60, top - 20, text="倒序", font=self.f(9, bold=True), fill="#B45309", anchor="e")

        for i, row in enumerate(rows):
            y = top + i * row_h + row_h / 2
            if i == active:
                c.create_rectangle(24, y - row_h / 2 + 2, 560, y + row_h / 2 - 2,
                                   fill=C_ACTIVE_BG, outline="")
            c.create_text(x_div, y, text=str(row["dividend"]), anchor="e",
                          font=self.f(num_size, mono=True), fill=C_TEXT)
            c.create_text(x_op, y, text=f"÷ {base} =", font=self.f(12, mono=True), fill=C_MUTED)
            c.create_text(x_quot, y, text=str(row["quotient"]), anchor="e",
                          font=self.f(num_size, mono=True, bold=(i == active)), fill=C_TEXT)
            c.create_rectangle(x_rem, y - row_h / 2 + 5, x_rem + 46, y + row_h / 2 - 5,
                               fill="#FEE2E2" if i == active else "#F8FAFC",
                               outline=C_RED, width=2 if i == active else 1)
            c.create_text(x_rem + 23, y, text=str(row["remainder"]),
                          font=self.f(num_size - 2, mono=True, bold=True), fill=C_RED)

            # 右侧竖排：每一步产生的位，自下而上读
            c.create_text(w - 60, y, text=str(row["remainder"]), anchor="e",
                          font=self.f(num_size - 1, mono=True, bold=(i == active)),
                          fill="#B45309" if i != active else C_RED)

        # 自下而上的读数箭头
        y_bottom = top + (n - 0.5) * row_h
        c.create_line(w - 26, y_bottom - 6, w - 26, top + 4,
                      arrow="last", fill="#B45309", width=2)
        c.create_text(w - 26, y_bottom + 14, text="↑", font=self.f(10), fill="#B45309")

        # 画一条竖线分隔余数列
        c.create_line(x_rem - 14, top - 6, x_rem - 14, top + n * row_h - 6,
                      fill=C_LINE, dash=(2, 3))

    # ---- 乘基取整 ----
    def _draw_mul(self, step: Step) -> None:
        c, w, h = self.canvas, self.canvas.winfo_width(), self.canvas.winfo_height()
        self._draw_caption(step)
        data = step.data
        rows, active, base = data["rows"], data["active"], data["base"]

        n = len(rows)
        top = 84
        row_h = max(12, min(40, (h - top - 20) / max(n, 1)))
        num_size = 14 if row_h >= 26 else (12 if row_h >= 18 else 11)
        x_before, x_op, x_prod, x_int, x_rest = 140, 192, 322, 352, 432

        headers = [(x_before, "小数部分"), (x_op + 8, "运算"), (x_prod, "乘积"),
                   (x_int + 24, "取整数位"), (x_rest, "剩余小数")]
        for x, text in headers:
            anchor = "e" if text in ("小数部分", "乘积") else "w"
            c.create_text(x, top - 20, text=text, font=self.f(9), fill=C_MUTED, anchor=anchor)
        c.create_text(w - 60, top - 20, text="正序", font=self.f(9, bold=True), fill="#B45309", anchor="e")

        for i, row in enumerate(rows):
            y = top + i * row_h + row_h / 2
            if i == active:
                c.create_rectangle(24, y - row_h / 2 + 2, 600, y + row_h / 2 - 2,
                                   fill=C_ACTIVE_BG, outline="")
            c.create_text(x_before, y, text=fmt(row["before"]), anchor="e",
                          font=self.f(num_size, mono=True), fill=C_TEXT)
            c.create_text(x_op, y, text=f"× {base} =", font=self.f(12, mono=True), fill=C_MUTED)
            c.create_text(x_prod, y, text=fmt(row["product"]), anchor="e",
                          font=self.f(num_size, mono=True), fill=C_TEXT)
            c.create_rectangle(x_int, y - row_h / 2 + 5, x_int + 46, y + row_h / 2 - 5,
                               fill="#DCFCE7" if i == active else "#F8FAFC",
                               outline=C_GREEN, width=2 if i == active else 1)
            c.create_text(x_int + 23, y, text=str(row["digit"]),
                          font=self.f(num_size - 1, mono=True, bold=True), fill=C_GREEN)
            c.create_text(x_rest, y, text=fmt(row["after"]), font=self.f(num_size - 1, mono=True), fill=C_TEXT)
            c.create_text(w - 60, y, text=str(row["digit"]), anchor="e",
                          font=self.f(num_size - 1, mono=True, bold=(i == active)),
                          fill="#B45309" if i != active else C_RED)

        y_top = top + 0.5 * row_h
        c.create_line(w - 26, y_top - 16, w - 26, top + (n - 0.5) * row_h - 6,
                      arrow="last", fill="#B45309", width=2)
        c.create_text(w - 26, y_top - 28, text="↓", font=self.f(10), fill="#B45309")

    # ---- 按权展开 ----
    def _draw_weight(self, step: Step) -> None:
        c, w, h = self.canvas, self.canvas.winfo_width(), self.canvas.winfo_height()
        self._draw_caption(step)
        data = step.data
        digits, point, base, active = data["digits"], data["point"], data["base"], data["active"]

        n = len(digits)
        box = max(30, min(52, (w - 180) / max(n, 1)))
        gap = 6
        total_w = n * box + (n - 1) * gap
        x0 = (w - total_w) / 2
        y_box = 84
        box_h = box

        for i, digit in enumerate(digits):
            x = x0 + i * (box + gap)
            exp = point - 1 - i
            is_active = (i == active)
            value = digit * (base ** exp)
            c.create_text(x + box / 2, y_box - 12, text=f"{base}{sup(exp)}",
                          font=self.f(10), fill=C_ACCENT if is_active else C_MUTED)
            c.create_rectangle(x, y_box, x + box, y_box + box_h,
                               fill=C_ACTIVE_BG if is_active else "#F8FAFC",
                               outline=C_ACTIVE_LINE if is_active else C_LINE,
                               width=2 if is_active else 1)
            c.create_text(x + box / 2, y_box + box_h / 2, text=str(digit),
                          font=self.f(18, mono=True, bold=True),
                          fill=C_TEXT if digit else "#9CA3AF")
            c.create_text(x + box / 2, y_box + box_h + 16, text=fmt(value),
                          font=self.f(10, mono=True),
                          fill=C_ACTIVE_LINE if is_active else C_MUTED)
            if i == point - 1 and point < n:
                c.create_text(x + box + gap / 2 + 1, y_box + box_h / 2, text=".",
                              font=self.f(20, mono=True, bold=True), fill=C_TEXT)

        y_terms = y_box + box_h + 48
        expr = "  +  ".join(f"{t['digit']}×{base}{sup(t['exp'])}" for t in data["terms"])
        c.create_text(w / 2, y_terms, text=expr, font=self.f(11, mono=True),
                      fill="#374151", width=w - 120, justify="center")
        c.create_text(w / 2, h - 34, text=f"累加到当前 = {fmt(data['partial'])}",
                      font=self.f(15, bold=True), fill=C_ACCENT)

    # ---- 分组法 ----
    def _draw_group(self, step: Step) -> None:
        c, w, h = self.canvas, self.canvas.winfo_width(), self.canvas.winfo_height()
        self._draw_caption(step)
        data = step.data
        groups, active, gs = data["groups"], data["active"], data["group_size"]
        src, dst = data["src"], data["dst"]

        bit_w = 24
        group_w = gs * bit_w + 16
        gap = 10
        total_w = len(groups) * group_w + (len(groups) - 1) * gap
        x = (w - total_w) / 2
        y_top = 96
        box_h = 54

        for i, group in enumerate(groups):
            is_active = (i == active)
            c.create_rectangle(x, y_top, x + group_w, y_top + box_h,
                               fill=C_ACTIVE_BG if is_active else "#F8FAFC",
                               outline=C_ACTIVE_LINE if is_active else C_LINE,
                               width=2 if is_active else 1)
            for j, ch in enumerate(group["bits"]):
                c.create_text(x + 8 + j * bit_w + bit_w / 2, y_top + box_h / 2, text=ch,
                              font=self.f(16, mono=True), fill=C_TEXT)
            c.create_text(x + group_w / 2, y_top + box_h + 26, text=group["digit"],
                          font=self.f(20, mono=True, bold=True),
                          fill=C_ACCENT if is_active else C_TEXT)
            if group["is_frac"] and i > 0 and not groups[i - 1]["is_frac"]:
                c.create_text(x - gap / 2, y_top + box_h / 2, text=".",
                              font=self.f(22, mono=True, bold=True), fill=C_TEXT)
            x += group_w + gap

        c.create_text(w / 2, y_top + box_h + 62,
                      text=f"每一组 {gs} 位二进制对应 {BASE_NAME[dst] if src == 2 else BASE_NAME[src]} 的一位",
                      font=self.f(10), fill=C_MUTED)
        c.create_text(w / 2, h - 30, text="分组顺序：整数部分从右往左，小数部分从左往右",
                      font=self.f(11), fill="#B45309")

    # ---- 读数 / 结果 ----
    def _draw_read(self, step: Step) -> None:
        c, w, h = self.canvas, self.canvas.winfo_width(), self.canvas.winfo_height()
        self._draw_caption(step)
        data = step.data
        digits = data.get("digits", "")
        order = data.get("order", "forward")

        if order == "reverse":
            arrow = "↑  自下而上读"
        elif order == "forward":
            arrow = "↓  自上而下读"
        else:
            arrow = "逐项相加"
        c.create_text(w / 2, 110, text=arrow, font=self.f(11), fill=C_MUTED)
        c.create_text(w / 2, 160, text=digits, font=self.f(30, mono=True, bold=True), fill=C_TEXT)
        c.create_text(w / 2, h - 40, text=_clean(step.note), font=self.f(11),
                      fill="#374151", width=w - 140, justify="center")

    def _draw_result(self, step: Step) -> None:
        c, w, h = self.canvas, self.canvas.winfo_width(), self.canvas.winfo_height()
        data = step.data
        approx = data.get("approx", False)
        text = ("≈ " if approx else "") + data["result"] + BASE_SUFFIX[data["base"]]

        c.create_text(w / 2, 100, text="最终结果", font=self.f(13), fill=C_MUTED)
        c.create_text(w / 2, 160, text=text, font=self.f(30, mono=True, bold=True), fill=C_GREEN)
        c.create_text(w / 2, h - 56, text=_clean(step.note), font=self.f(11),
                      fill="#374151", width=w - 140, justify="center")


def run() -> None:
    root = tk.Tk()
    try:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("微软雅黑", 10), padding=4)
    except tk.TclError:
        pass
    ConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    run()
