# -*- coding: utf-8 -*-
"""进位制转换步骤演示器 —— 界面层

职责划分：
- :mod:`conversion_core` 只负责「算」，输出一串带结构化数据的 :class:`Step`；
- 本模块只负责「画」和「交互」：根据 Step.kind 选择绘制函数，把每一步画出来。

界面分四块：
- 顶部：渐变标题栏，右侧可切换深色 / 浅色外观；
- 左上：输入区与步骤控制条（含进度条）；
- 左中：Canvas 画布，把当前步骤画成图（除法竖式 / 乘法表格 / 权值方块 / 分组框）；
- 左下：步骤日志，点击任意一行可跳转到对应步骤；
- 右侧：当前步骤的详细讲解、最终转换结果、知识点卡片。

实现说明：
- 所有颜色都集中在 :data:`PALETTES`，切换外观时按新配色整体重建界面并重画当前步骤；
- Tkinter 原生不支持圆角和阴影：圆角用「沿四分之一圆弧取点的平滑多边形」模拟（见 :func:`_rrect`），
  卡片投影用三层逐级变浅的边框叠加模拟（见 :meth:`ConverterApp._shell`）；
- 按钮用 :class:`PillButton`（Canvas 自绘）代替 ttk 按钮，才有圆角和悬停反馈；
- 已经算过的行 / 位、正在算的、还没算到的，用三种不同底色区分，一眼能看出进度。
"""

from __future__ import annotations

import math
import random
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

# ---------------- 配色 ----------------
# 每套配色是一张「调色板」，界面、画布、ttk 样式都只从这里取色。
PALETTES = {
    "dark": {
        "bg": "#0E1219",
        "card": "#161B26",
        "line": "#272E3D",
        "shadow": ("#131823", "#181E2B", "#1E2534"),
        "text": "#E2E6EF",
        "title": "#F4F6FA",
        "muted": "#98A1B5",
        "faint": "#66708A",
        "accent": "#7B8BFF",
        "accent_hover": "#8F9CFF",
        "accent_text": "#A9B3FF",
        "accent_soft": "#222A48",
        "accent_line": "#343E68",
        "on_accent": "#0B0F1A",
        "header": ("#10152A", "#1B2440"),
        "header_sub": "#8D98B6",
        "header_line": "#323D5E",
        "header_tag": "#C5CEE4",
        "amber": "#F2A93B",
        "amber_soft": "#3A2E0E",
        "on_amber": "#1B1503",
        "hl_bg": "#2E2508",
        "hl_line": "#F2A93B",
        "hl_text": "#F6C453",
        "red": "#FF8080",
        "red_soft": "#3A1D1D",
        "green": "#3FCF8E",
        "green_soft": "#122A20",
        "green_line": "#1F5A42",
        "state_done": ("#1E2742", "#4E61B8"),
        "state_todo": ("#1A202D", "#2B3345"),
        "ink_todo": "#5E6880",
        "btn_hover": "#1E2534",
        "btn_disabled": "#1A1F2B",
        "subtle": "#1B2130",
        "scrollbar": "#2E3648",
        "scrollbar_active": "#3C465C",
        "trough": "#272E3D",
    },
    "light": {
        "bg": "#F3F4F7",
        "card": "#FFFFFF",
        "line": "#E4E7EE",
        "shadow": ("#ECEEF4", "#E4E8F0", "#D9DFEA"),
        "text": "#1B2233",
        "title": "#131A2B",
        "muted": "#68718A",
        "faint": "#9AA2B4",
        "accent": "#4A5BE0",
        "accent_hover": "#3B4CCF",
        "accent_text": "#3546C2",
        "accent_soft": "#ECEFFE",
        "accent_line": "#C9D4FA",
        "on_accent": "#FFFFFF",
        "header": ("#141B30", "#243059"),
        "header_sub": "#A9B4D0",
        "header_line": "#3A466F",
        "header_tag": "#C5CEE4",
        "amber": "#F2A93B",
        "amber_soft": "#FCE9BE",
        "on_amber": "#1B1503",
        "hl_bg": "#FFF6DE",
        "hl_line": "#F2A93B",
        "hl_text": "#8A5200",
        "red": "#D64545",
        "red_soft": "#FDEEEE",
        "green": "#138A5A",
        "green_soft": "#EAF8F1",
        "green_line": "#B9E8D2",
        "state_done": ("#E9EEFC", "#B9C4F5"),
        "state_todo": ("#F5F6FA", "#E4E7EE"),
        "ink_todo": "#8A93A8",
        "btn_hover": "#F3F5FA",
        "btn_disabled": "#F1F3F7",
        "subtle": "#F6F7FA",
        "scrollbar": "#CBD3E1",
        "scrollbar_active": "#AEB8CA",
        "trough": "#E4E7EE",
    },
}

CN_FONT_CANDIDATES = (
    "MiSans", "HarmonyOS Sans SC", "思源黑体 CN", "Source Han Sans CN", "Noto Sans CJK SC",
    "Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑", "PingFang SC", "SimHei",
)
MONO_FONT_CANDIDATES = (
    "Cascadia Code", "Cascadia Mono", "JetBrains Mono", "Fira Code", "Consolas",
    "SF Mono", "Menlo", "Courier New",
)

EXAMPLES = [
    ("45.625", 10, 2),
    ("101101.101", 2, 10),
    ("2D.A", 16, 2),
    ("0.1", 10, 2),
    ("1101101.101", 2, 8),
    ("725", 8, 16),
]

HINT_TEXT = "支持小数与负数，如 45.625、-2D.A"


def _clean(text: str) -> str:
    """把 Markdown 加粗标记去掉，界面里用不着。"""
    return text.replace("**", "")


def _rgb(color: str):
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def _mix(a: str, b: str, t: float) -> str:
    """按比例 t 混合两种 #RRGGBB 颜色，用于画渐变。"""
    ca, cb = _rgb(a), _rgb(b)
    return "#%02X%02X%02X" % tuple(int(x + (y - x) * t) for x, y in zip(ca, cb))


def _rrect(canvas, x1, y1, x2, y2, r=8, **kw):
    """在 Canvas 上画圆角矩形。

    沿四个角的四分之一圆弧各取若干点，连成平滑多边形，比只放角点的写法更接近真正的圆角。
    """
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    if r < 1:
        return canvas.create_rectangle(x1, y1, x2, y2, **kw)
    points: List[float] = []
    corners = (
        (x2 - r, y1 + r, -90, 0), (x2 - r, y2 - r, 0, 90),
        (x1 + r, y2 - r, 90, 180), (x1 + r, y1 + r, 180, 270),
    )
    for cx, cy, a0, a1 in corners:
        for i in range(7):
            angle = math.radians(a0 + (a1 - a0) * i / 6)
            points += [cx + r * math.cos(angle), cy + r * math.sin(angle)]
    return canvas.create_polygon(points, smooth=True, **kw)


class PillButton(tk.Canvas):
    """用 Canvas 自绘的圆角按钮：有悬停变色，不可用时变灰。"""

    def __init__(self, master, app, text: str, command, primary: bool = False):
        self.app = app
        self.text = text
        self.command = command
        self.primary = primary
        self.enabled = True
        self.hover = False
        self._font = app.f(10, bold=primary)
        width = tkfont.Font(font=self._font).measure(text) + 28
        super().__init__(master, width=width, height=34, bg=app.p["card"],
                         highlightthickness=0, bd=0, cursor="hand2")
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._paint()

    def _on_enter(self, _event) -> None:
        self.hover = True
        self._paint()

    def _on_leave(self, _event) -> None:
        self.hover = False
        self._paint()

    def _on_click(self, _event) -> None:
        if self.enabled:
            self.command()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._paint()

    def _paint(self) -> None:
        p = self.app.p
        self.delete("all")
        if not self.enabled:
            fill, fg, outline = p["btn_disabled"], p["faint"], ""
        elif self.primary:
            fill = p["accent_hover"] if self.hover else p["accent"]
            fg, outline = p["on_accent"], ""
        else:
            fill = p["btn_hover"] if self.hover else p["card"]
            fg, outline = p["text"], p["line"]
        w, h = int(self["width"]), int(self["height"])
        _rrect(self, 0.5, 0.5, w - 0.5, h - 0.5, 10, fill=fill, outline=outline, width=1)
        self.create_text(w / 2, h / 2, text=self.text, font=self._font, fill=fg)


class ConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("进位制转换步骤演示器")
        root.geometry("1280x820")
        root.minsize(1240, 700)
        self.theme = "dark"
        self.p = PALETTES[self.theme]

        self._init_fonts()
        self.steps: List[Step] = []
        self.index = 0
        self.result: Optional[ConversionResult] = None
        self.auto_playing = False
        self._after_id: Optional[str] = None
        self._header_theme_box = None

        self._build_layout()
        self._draw_welcome()
        self._bind_shortcuts()
        self.root.after(60, self._load_example)

    # ------------------------------------------------------------------ 字体与样式

    def _init_fonts(self) -> None:
        families = set(tkfont.families())
        self.cn = next((f for f in CN_FONT_CANDIDATES if f in families), "TkDefaultFont")
        self.mono = next((f for f in MONO_FONT_CANDIDATES if f in families), "TkDefaultFont")
        self.scale = 1.0

    def f(self, size: int, bold: bool = False, mono: bool = False) -> tuple:
        """按当前窗口缩放比例生成字体元组。"""
        family = self.mono if mono else self.cn
        weight = "bold" if bold else "normal"
        return (family, max(8, int(round(size * self.scale))), weight)

    def _setup_styles(self) -> None:
        """按当前配色统一定义 ttk 控件的外观（下拉框、进度条、滑块、细滚动条）。"""
        p = self.p
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        # 下拉列表的配色（必须在创建下拉框之前设置）
        for key, value in (
            ("*TCombobox*Listbox.background", p["card"]),
            ("*TCombobox*Listbox.foreground", p["text"]),
            ("*TCombobox*Listbox.selectbackground", p["accent"]),
            ("*TCombobox*Listbox.selectforeground", p["on_accent"]),
        ):
            self.root.option_add(key, value)
        self.root.option_add("*TCombobox*Listbox.font", (self.cn, 10))

        style.configure("TCombobox", font=(self.cn, 10), padding=6, arrowsize=13,
                        bordercolor=p["line"], lightcolor=p["line"], darkcolor=p["line"],
                        arrowcolor=p["muted"], background=p["card"], foreground=p["text"])
        style.map("TCombobox",
                  fieldbackground=[("readonly", p["card"])],
                  foreground=[("readonly", p["text"])],
                  background=[("readonly", p["card"])],
                  arrowcolor=[("disabled", p["faint"])],
                  bordercolor=[("focus", p["accent"])],
                  lightcolor=[("focus", p["accent"])],
                  darkcolor=[("focus", p["accent"])])

        style.configure("Step.Horizontal.TProgressbar", troughcolor=p["trough"],
                        background=p["accent"], bordercolor=p["trough"],
                        lightcolor=p["accent"], darkcolor=p["accent"], thickness=6)

        style.configure("TScale", background=p["accent"], troughcolor=p["trough"],
                        bordercolor=p["trough"], lightcolor=p["accent"], darkcolor=p["accent"])

        style.layout("Slim.Vertical.TScrollbar", [(
            "Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
                ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"}),
            ]},
        )])
        style.configure("Slim.Vertical.TScrollbar", gripamount=0, width=9,
                        background=p["scrollbar"], darkcolor=p["card"], lightcolor=p["card"],
                        troughcolor=p["card"], bordercolor=p["card"], arrowcolor=p["muted"])
        style.map("Slim.Vertical.TScrollbar",
                  background=[("pressed", p["scrollbar_active"]), ("active", p["scrollbar_active"])])

        style.configure("TSeparator", background=p["line"])

    # ------------------------------------------------------------------ 布局

    def _shell(self, parent, width=None, height=None):
        """卡片外壳：三层逐级变浅的边框叠出柔和投影。

        返回 (最外层框架, 卡片本体)。投影只出现在右侧和下方，模拟左上方来的光。
        """
        p = self.p
        outer = tk.Frame(parent, bg=p["shadow"][0])
        mid = tk.Frame(outer, bg=p["shadow"][1])
        mid.pack(fill="both", expand=True, padx=(0, 1), pady=(0, 1))
        inner = tk.Frame(mid, bg=p["shadow"][2])
        inner.pack(fill="both", expand=True, padx=(0, 1), pady=(0, 1))
        card = tk.Frame(inner, bg=p["card"], highlightthickness=1, highlightbackground=p["line"])
        card.pack(fill="both", expand=True, padx=(0, 1), pady=(0, 1))
        if width is not None or height is not None:
            outer.configure(width=width or 1, height=height or 1)
            outer.pack_propagate(False)
        return outer, card

    def _card(self, parent, number: int, title: str, hint: str = ""):
        """带编号徽标标题的卡片。返回 (最外层框架, 内容区)，由调用方决定如何布局。"""
        p = self.p
        outer, card = self._shell(parent)
        head = tk.Frame(card, bg=p["card"])
        head.pack(fill="x", padx=18, pady=(12, 8))

        badge = tk.Canvas(head, width=24, height=24, bg=p["card"], highlightthickness=0)
        badge.pack(side="left")
        _rrect(badge, 1, 1, 23, 23, 7, fill=p["accent"], outline="")
        badge.create_text(12, 12, text=str(number), fill=p["on_accent"], font=self.f(10, bold=True))

        tk.Label(head, text=title, bg=p["card"], fg=p["title"],
                 font=self.f(12, bold=True)).pack(side="left", padx=(10, 0))
        if hint:
            tk.Label(head, text=hint, bg=p["card"], fg=p["faint"],
                     font=self.f(9)).pack(side="right")

        inner = tk.Frame(card, bg=p["card"])
        inner.pack(fill="both", expand=True)
        return outer, inner

    def _section(self, parent, text: str) -> None:
        p = self.p
        tk.Label(parent, text=text, bg=p["card"], fg=p["muted"], anchor="w",
                 font=self.f(9, bold=True)).pack(fill="x", padx=20, pady=(14, 4))

    def _field(self, parent, label: str, width: int, height: int, **pack):
        """「标题在上、输入框在下」的字段：自己负责布局，返回放输入框的固定宽高容器。"""
        p = self.p
        box = tk.Frame(parent, bg=p["card"])
        box.pack(side="left", **pack)
        tk.Label(box, text=label, bg=p["card"], fg=p["muted"],
                 font=self.f(9), anchor="w").pack(fill="x")
        holder = tk.Frame(box, bg=p["card"], width=width, height=height)
        holder.pack(fill="x", pady=(4, 0))
        holder.pack_propagate(False)
        return holder

    def _build_layout(self) -> None:
        p = self.p
        self.root.configure(bg=p["bg"])
        self._setup_styles()

        # ---------------- 顶部渐变标题栏 ----------------
        self.header = tk.Canvas(self.root, height=84, bg=p["header"][0], highlightthickness=0)
        self.header.pack(fill="x")
        self.header.bind("<Configure>", self._draw_header)
        self.header.bind("<Button-1>", self._on_header_click)
        self.header.bind("<Motion>", self._on_header_motion)

        self.body = tk.Frame(self.root, bg=p["bg"])
        self.body.pack(fill="both", expand=True, padx=20, pady=(16, 16))

        # ======================================================== 右侧说明区
        # 先布局右栏，再布局左栏：这样窗口变窄时被压缩的是左栏，右栏保持固定宽度
        right, rcard = self._shell(self.body, width=380)
        right.pack(side="right", fill="y")

        self._section(rcard, "当前步骤")
        self.lbl_step_no = tk.Label(rcard, text="准备就绪", bg=p["card"], fg=p["faint"],
                                    font=self.f(9), anchor="w")
        self.lbl_step_no.pack(fill="x", padx=20)
        self.lbl_step_title = tk.Label(rcard, text="输入数值，开始一次转换", bg=p["card"],
                                       fg=p["accent_text"], font=self.f(13, bold=True),
                                       anchor="w", justify="left", wraplength=338)
        self.lbl_step_title.pack(fill="x", padx=20, pady=(2, 0))

        self.txt_note = tk.Text(rcard, font=self.f(10), bg=p["card"], fg=p["text"],
                                wrap="word", bd=0, highlightthickness=0, height=5,
                                padx=20, pady=8, spacing3=4, cursor="arrow")
        self.txt_note.pack(fill="x")
        self.txt_note.insert("1.0", "每一步都会在左边画布上画出当前在算什么，这里同步给出讲解。\n\n"
                                    "快捷键：→ 下一步，← 上一步，空格键播放 / 暂停。")
        self.txt_note.config(state="disabled")

        ttk.Separator(rcard).pack(fill="x", padx=20, pady=(8, 2))

        self._section(rcard, "转换结果")
        self.result_box = tk.Frame(rcard, bg=p["green_soft"], highlightthickness=1,
                                   highlightbackground=p["green_line"])
        self.result_box.pack(fill="x", padx=20, pady=(2, 2))
        self.lbl_result = tk.Label(self.result_box, text="—", bg=p["green_soft"], fg=p["faint"],
                                   font=self.f(22, bold=True, mono=True), pady=12)
        self.lbl_result.pack(fill="x", padx=8)
        self.lbl_detail = tk.Label(self.result_box, text="", bg=p["green_soft"], fg=p["muted"],
                                   font=self.f(9), anchor="w", justify="left", wraplength=320)
        self.lbl_detail.pack(fill="x", padx=14, pady=(0, 12))

        ttk.Separator(rcard).pack(fill="x", padx=20, pady=(12, 2))

        self._section(rcard, "知识点")
        self.txt_knowledge = tk.Text(rcard, font=self.f(9), bg=p["card"], fg=p["muted"],
                                     wrap="word", bd=0, highlightthickness=0,
                                     padx=20, pady=4, spacing3=3, cursor="arrow")
        self.txt_knowledge.pack(fill="both", expand=True, pady=(0, 12))
        self.txt_knowledge.tag_configure("h", font=self.f(10, bold=True), foreground=p["title"], spacing1=7)
        self.txt_knowledge.tag_configure("dot", foreground=p["accent_text"])
        self.txt_knowledge.tag_configure("b", foreground=p["muted"])
        for heading, body in (
            ("十进制 → R 进制", "整数：除基取余，余数倒序读；\n小数：乘基取整，整数正序读。"),
            ("R 进制 → 十进制", "按权展开：每位数字 × 基数^权值，再求和。"),
            ("二进制 ↔ 八 / 十六进制", "以小数点为界分组，3 位一组对应八进制，\n4 位一组对应十六进制，不足补 0。"),
        ):
            self.txt_knowledge.insert("end", "● ", "dot")
            self.txt_knowledge.insert("end", heading + "\n", "h")
            self.txt_knowledge.insert("end", body + "\n", "b")
        self.txt_knowledge.config(state="disabled")

        # ======================================================== 左侧主区
        left = tk.Frame(self.body, bg=p["bg"])
        left.pack(side="left", fill="both", expand=True)

        # ---------- ① 转换控制台：第一行输入与操作，第二行步骤控制 ----------
        ctrl, inner = self._card(left, 1, "转换控制台")
        ctrl.pack(fill="x")

        row1 = tk.Frame(inner, bg=p["card"])
        row1.pack(fill="x", padx=18, pady=(2, 0))

        holder = self._field(row1, "数值", 196, 38)
        self.var_value = tk.StringVar(value="45.625")
        self.entry = tk.Entry(holder, textvariable=self.var_value, font=self.f(15, mono=True),
                              relief="flat", bd=0, justify="center", bg=p["card"], fg=p["text"],
                              insertbackground=p["text"], highlightthickness=2,
                              highlightbackground=p["line"], highlightcolor=p["accent"])
        self.entry.pack(fill="both", expand=True, ipady=6)
        self.entry.bind("<Return>", lambda _e: self.convert())

        holder = self._field(row1, "源进制", 100, 36, padx=(12, 0))
        self.var_src = tk.StringVar(value="十进制")
        self.cmb_src = ttk.Combobox(holder, textvariable=self.var_src, state="readonly",
                                    values=[BASE_NAME[b] for b in SUPPORTED_BASES])
        self.cmb_src.pack(fill="both", expand=True)

        arrow = tk.Frame(row1, bg=p["card"])
        arrow.pack(side="left", padx=(6, 0))
        tk.Label(arrow, text="→", bg=p["card"], fg=p["faint"],
                 font=self.f(13, bold=True)).pack(side="bottom", pady=(0, 6))

        holder = self._field(row1, "目标进制", 100, 36, padx=(6, 0))
        self.var_dst = tk.StringVar(value="二进制")
        self.cmb_dst = ttk.Combobox(holder, textvariable=self.var_dst, state="readonly",
                                    values=[BASE_NAME[b] for b in SUPPORTED_BASES])
        self.cmb_dst.pack(fill="both", expand=True)

        PillButton(row1, self, "开始转换  ⏎", self.convert, primary=True).pack(side="right")
        PillButton(row1, self, "清空", self.clear_all).pack(side="right", padx=(0, 8))
        PillButton(row1, self, "随机示例", self.load_random_example).pack(side="right", padx=(0, 8))

        # ---------- 步骤控制 ----------
        bar = tk.Frame(inner, bg=p["card"])
        bar.pack(fill="x", padx=18, pady=(12, 12))

        self.btn_prev = PillButton(bar, self, "◀ 上一步", self.prev_step)
        self.btn_prev.pack(side="left")
        self.btn_next = PillButton(bar, self, "下一步 ▶", self.next_step)
        self.btn_next.pack(side="left", padx=(6, 0))
        self.btn_auto = PillButton(bar, self, "▶ 自动播放", self.toggle_auto)
        self.btn_auto.pack(side="left", padx=(6, 0))
        self.btn_reset = PillButton(bar, self, "↺ 回到第 1 步", self.reset_steps)
        self.btn_reset.pack(side="left", padx=(6, 0))

        # 次要控件（进度条、播放间隔）放在独立的子框架里：窗口较窄时整体隐藏，避免被裁切
        self.bar_extra = tk.Frame(bar, bg=p["card"])
        tk.Label(self.bar_extra, text="间隔", bg=p["card"], fg=p["muted"],
                 font=self.f(9)).pack(side="left", padx=(12, 6))
        self.var_speed = tk.DoubleVar(value=900)
        self.lbl_speed_val = tk.Label(self.bar_extra, text="0.9 秒", bg=p["card"], fg=p["muted"],
                                      font=self.f(9, mono=True), width=6, anchor="w")
        ttk.Scale(self.bar_extra, from_=200, to=2000, length=62, variable=self.var_speed,
                  command=lambda v: self.lbl_speed_val.config(text=f"{float(v) / 1000:.1f} 秒")
                  ).pack(side="left")
        self.lbl_speed_val.pack(side="left")
        self.var_progress_value = tk.DoubleVar(value=0)
        ttk.Progressbar(self.bar_extra, style="Step.Horizontal.TProgressbar", length=64,
                        maximum=100, variable=self.var_progress_value).pack(side="left", padx=(12, 0))

        self.var_progress = tk.StringVar(value="尚未开始转换")
        self.lbl_progress = tk.Label(bar, textvariable=self.var_progress, bg=p["card"],
                                     fg=p["accent_text"], font=self.f(10, bold=True))
        self.lbl_progress.pack(side="left", padx=(16, 0))
        self.bar_extra.pack(side="right")

        # ---------- ② 可视化画布 ----------
        canvas_card, canvas_inner = self._card(left, 2, "转换过程可视化", hint="画布 · 当前这一步在算什么")
        canvas_card.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(canvas_inner, bg=p["card"], highlightthickness=0, height=200)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._canvas_size = (0, 0)
        # 画布尺寸变化（窗口缩放、切换外观后重建）时重画，否则图形会按旧尺寸停留在画布上
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        # ---------- ③ 步骤日志 ----------
        log_card, log_inner = self._card(left, 3, "步骤日志", hint="点击任意一行可跳转")
        log_card.configure(height=158)
        log_card.pack_propagate(False)
        log_card.pack(fill="x")

        self.txt_log = tk.Text(log_inner, font=self.f(10), bg=p["card"], fg=p["text"],
                               wrap="word", bd=0, highlightthickness=0, cursor="hand2",
                               padx=12, pady=6, spacing1=2, spacing3=2)
        scroll = ttk.Scrollbar(log_inner, command=self.txt_log.yview, style="Slim.Vertical.TScrollbar")
        scroll.pack(side="right", fill="y", padx=(0, 6), pady=6)
        self.txt_log.pack(side="left", fill="both", expand=True)
        self.txt_log.config(yscrollcommand=scroll.set, state="disabled")

        # 标签的创建顺序决定优先级：越靠后优先级越高，所以状态标记放在最后
        self.txt_log.tag_configure("done", foreground=p["faint"])
        self.txt_log.tag_configure("active", background=p["accent_soft"],
                                   foreground=p["accent_text"], font=self.f(10, bold=True))
        self.txt_log.tag_configure("mark_done", foreground=p["accent_text"])
        self.txt_log.tag_configure("mark_active", foreground=p["amber"])
        self.txt_log.tag_configure("mark_todo", foreground=p["faint"])
        self.txt_log.bind("<Button-1>", self._on_log_click)

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Left>", lambda _e: self.prev_step())
        self.root.bind("<Right>", lambda _e: self.next_step())
        self.root.bind("<space>", lambda _e: self.toggle_auto())
        self.root.bind("<Configure>", self._on_resize)

    # ------------------------------------------------------------------ 标题栏

    def _draw_header(self, _event=None) -> None:
        c, p = self.header, self.p
        w, h = c.winfo_width(), c.winfo_height()
        if w < 2 or h < 2:
            return
        c.delete("all")
        self._header_theme_box = None

        top, bottom = p["header"]
        for i in range(h):
            c.create_line(0, i, w, i, fill=_mix(top, bottom, i / max(h - 1, 1)))

        # 右侧两道淡淡的圆弧作装饰
        c.create_oval(w - 250, -170, w + 130, 210, outline=p["header_line"], width=1)
        c.create_oval(w - 190, -130, w + 70, 170, outline=p["header_line"], width=1)

        cy = h / 2
        _rrect(c, 24, cy - 22, 68, cy + 22, 12, fill=p["amber"], outline="")
        c.create_text(46, cy, text="进", font=self.f(20, bold=True), fill=p["on_amber"])
        c.create_text(84, cy - 12, text="进位制转换步骤演示器", anchor="w",
                      font=self.f(19, bold=True), fill="#FFFFFF")
        c.create_text(85, cy + 14, text="把「除基取余、乘基取整、按权展开、分组法」一步一步画给你看",
                      anchor="w", font=self.f(10), fill=p["header_sub"])

        # 右侧：外观切换 + 进制范围标签
        tag_w = 168
        tx1, tx2 = w - 28 - tag_w, w - 28
        _rrect(c, tx1, cy - 16, tx2, cy + 16, 16, fill="", outline=p["header_line"], width=1)
        c.create_text((tx1 + tx2) / 2, cy, text="2 · 8 · 10 · 16 进制互转",
                      font=self.f(10), fill=p["header_tag"])

        sw = 98
        sx2 = tx1 - 14
        sx1 = sx2 - sw
        _rrect(c, sx1, cy - 16, sx2, cy + 16, 16, fill="", outline=p["header_line"], width=1)
        ix, iy = sx1 + 21, cy
        if self.theme == "dark":
            # 太阳图标：表示点一下切到浅色
            c.create_oval(ix - 4.5, iy - 4.5, ix + 4.5, iy + 4.5, fill=p["amber"], outline="")
            for k in range(8):
                angle = math.radians(k * 45)
                c.create_line(ix + 7 * math.cos(angle), iy + 7 * math.sin(angle),
                              ix + 10 * math.cos(angle), iy + 10 * math.sin(angle),
                              fill=p["amber"], width=1.5)
            label = "浅色模式"
        else:
            # 月亮图标：表示点一下切到深色
            c.create_oval(ix - 6.5, iy - 6.5, ix + 6.5, iy + 6.5, fill=p["header_sub"], outline="")
            c.create_oval(ix - 3, iy - 7.5, ix + 9.5, iy + 4.5,
                          fill=_mix(top, bottom, cy / max(h - 1, 1)), outline="")
            label = "深色模式"
        c.create_text(sx1 + 36, cy, text=label, anchor="w", font=self.f(10), fill=p["header_tag"])
        self._header_theme_box = (sx1, cy - 16, sx2, cy + 16)

    def _in_theme_button(self, x, y) -> bool:
        box = self._header_theme_box
        return bool(box) and box[0] <= x <= box[2] and box[1] <= y <= box[3]

    def _on_header_click(self, event) -> None:
        if self._in_theme_button(event.x, event.y):
            self.toggle_theme()

    def _on_header_motion(self, event) -> None:
        self.header.configure(cursor="hand2" if self._in_theme_button(event.x, event.y) else "")

    def toggle_theme(self) -> None:
        """切换深色 / 浅色外观：换一套配色，然后整体重建界面并恢复到当前步骤。"""
        self._stop_auto()
        self.theme = "light" if self.theme == "dark" else "dark"
        self.p = PALETTES[self.theme]
        self.root.configure(bg=self.p["bg"])
        self.header.destroy()
        self.body.destroy()
        self._build_layout()
        if self.steps:
            self._fill_log()
            self._render_result()
            self._show_step(self.index)
        else:
            self._draw_welcome()
        self._on_resize(None)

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
            self._show_error(str(exc))
            return

        self.entry.config(highlightbackground=self.p["line"])
        self.result = result
        self.steps = result.steps
        self.index = 0
        self._stop_auto()
        self._fill_log()
        self._render_result()
        self._show_step(0)

    def _show_error(self, message: str) -> None:
        """输入不合法时：数值框描红，并在右栏说明原因。"""
        p = self.p
        self.entry.config(highlightbackground=p["red"])
        self.lbl_step_no.config(text="无法转换")
        self.lbl_step_title.config(text="输入有误", fg=p["red"])
        self.txt_note.config(state="normal")
        self.txt_note.delete("1.0", "end")
        self.txt_note.insert("1.0", f"{message}\n\n{HINT_TEXT}。")
        self.txt_note.config(state="disabled")

    def _render_result(self) -> None:
        """把转换结果写到右栏的结果框。"""
        p = self.p
        result = self.result
        if result is None:
            return
        src = self._base_of(self.var_src.get())
        dst = self._base_of(self.var_dst.get())
        shown = ("≈ " if result.approx else "") + result.text + BASE_SUFFIX[dst]
        self.lbl_result.config(text=shown, fg=p["green"],
                               font=self.f(20 if len(shown) > 13 else 22, bold=True, mono=True))
        self.lbl_detail.config(text=f"{BASE_NAME[src]} → {BASE_NAME[dst]}   ·   {result.formula}")

    def _fill_log(self) -> None:
        t = self.txt_log
        t.config(state="normal")
        t.delete("1.0", "end")
        for step in self.steps:
            t.insert("end", "○  ")
            t.insert("end", f"{step.title}\n")
        t.config(state="disabled")

    def _show_step(self, index: int) -> None:
        if not self.steps:
            return
        self.index = max(0, min(index, len(self.steps) - 1))
        step = self.steps[self.index]
        self._draw_current()

        # 右侧说明
        p = self.p
        self.lbl_step_no.config(text=f"第 {self.index + 1} 步  /  共 {len(self.steps)} 步")
        self.lbl_step_title.config(text=step.title, fg=p["accent_text"])
        self.txt_note.config(state="normal")
        self.txt_note.delete("1.0", "end")
        self.txt_note.insert("1.0", _clean(step.note))
        self.txt_note.config(state="disabled")

        # 进度与按钮
        self.var_progress.set(f"第 {self.index + 1} / {len(self.steps)} 步")
        self.var_progress_value.set((self.index + 1) / len(self.steps) * 100)
        self.btn_prev.set_enabled(self.index > 0)
        self.btn_next.set_enabled(self.index < len(self.steps) - 1)

        # 日志：已走过的行变灰并换成实心圆点，当前行高亮
        t = self.txt_log
        current = self.index + 1
        t.config(state="normal")
        for i in range(len(self.steps)):
            line = i + 1
            t.delete(f"{line}.0", f"{line}.1")
            t.insert(f"{line}.0", "●" if line <= current else "○")
        t.config(state="disabled")
        for tag in ("active", "done", "mark_done", "mark_active", "mark_todo"):
            t.tag_remove(tag, "1.0", "end")
        for line in range(1, len(self.steps) + 1):
            if line < current:
                t.tag_add("done", f"{line}.0", f"{line}.end")
                t.tag_add("mark_done", f"{line}.0", f"{line}.0 +1 chars")
            elif line == current:
                t.tag_add("active", f"{line}.0", f"{line}.end")
                t.tag_add("mark_active", f"{line}.0", f"{line}.0 +1 chars")
            else:
                t.tag_add("mark_todo", f"{line}.0", f"{line}.0 +1 chars")
        t.see(f"{current}.0")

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
            self.btn_auto.text = "⏸ 暂停播放"
            self.btn_auto._paint()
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
            self.btn_auto.text = "▶ 自动播放"
            self.btn_auto._paint()

    def clear_all(self) -> None:
        p = self.p
        self._stop_auto()
        self.var_value.set("")
        self.steps = []
        self.result = None
        self.index = 0
        self.var_progress.set("尚未开始转换")
        self.var_progress_value.set(0)
        self.lbl_step_no.config(text="准备就绪")
        self.lbl_step_title.config(text="输入数值，开始一次转换", fg=p["accent_text"])
        self.lbl_result.config(text="—", fg=p["faint"], font=self.f(22, bold=True, mono=True))
        self.lbl_detail.config(text="")
        self.txt_note.config(state="normal")
        self.txt_note.delete("1.0", "end")
        self.txt_note.insert("1.0", "在左上角填好数值与进制，点击「开始转换」，"
                                    "或点「随机示例」看一个典型例子。")
        self.txt_note.config(state="disabled")
        self.txt_log.config(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.config(state="disabled")
        self._draw_current()

    def load_random_example(self) -> None:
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
        if not hasattr(self, "bar_extra") or not hasattr(self, "txt_note"):
            return  # 界面尚未建好
        try:
            if not self.bar_extra.winfo_exists():
                return  # 界面正在重建，忽略这一帧
        except tk.TclError:
            return
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        # 窄窗口：隐藏进度条与间隔滑块；矮窗口：压缩讲解区高度，给知识点留出位置
        extra_wanted = width >= 1270
        if extra_wanted != bool(self.bar_extra.winfo_ismapped()):
            if extra_wanted:
                self.bar_extra.pack(side="right")
            else:
                self.bar_extra.pack_forget()
        self.txt_note.config(height=5 if height >= 780 else 2)
        new_scale = max(0.8, min(1.35, width / 1280))
        if abs(new_scale - self.scale) > 0.02:
            self.scale = new_scale
            if self.steps:
                self._show_step(self.index)
            else:
                self._draw_current()

    # ------------------------------------------------------------------ 画布绘制

    def _pill(self, x1, y, width, height, text, fill, outline, fg, font, radius=7):
        """画一个带底色的「数字胶囊」：高度太小时退化成纯文字，避免挤成一团。"""
        c = self.canvas
        if height >= 9:
            _rrect(c, x1, y - height / 2, x1 + width, y + height / 2, radius,
                   fill=fill, outline=outline, width=1)
        c.create_text(x1 + width / 2, y, text=text, font=font, fill=fg)

    def _draw_current(self) -> None:
        """按当前步骤和画布的实际尺寸重画整个画布。"""
        self.canvas.delete("all")
        if not self.steps:
            self._draw_welcome()
            return
        step = self.steps[self.index]
        drawer = {
            "div": self._draw_div, "mul": self._draw_mul, "weight": self._draw_weight,
            "group": self._draw_group, "read": self._draw_read, "result": self._draw_result,
            "note": self._draw_note,
        }.get(step.kind, self._draw_note)
        drawer(step)

    def _on_canvas_resize(self, event) -> None:
        size = (event.width, event.height)
        if size == self._canvas_size:
            return
        self._canvas_size = size
        self._draw_current()

    def _draw_welcome(self) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        c.create_text(w / 2, h / 2 - 46, text="输入数值，点击「开始转换」",
                      font=self.f(20, bold=True), fill=p["title"])
        c.create_text(w / 2, h / 2 - 8, text="除基取余 · 乘基取整 · 按权展开 · 分组法",
                      font=self.f(11), fill=p["muted"])
        tips = ["← → 切换步骤", "空格 播放 / 暂停", "点击日志行跳转"]
        bw, gap = 132, 12
        x = (w - (len(tips) * bw + (len(tips) - 1) * gap)) / 2
        for tip in tips:
            _rrect(c, x, h / 2 + 26, x + bw, h / 2 + 56, 15, fill=p["accent_soft"], outline="")
            c.create_text(x + bw / 2, h / 2 + 41, text=tip, font=self.f(9), fill=p["accent_text"])
            x += bw + gap

    def _draw_caption(self, step: Step) -> None:
        """画布左上角的步骤标题，下方加一条极淡的分隔线。"""
        c, p = self.canvas, self.p
        w = c.winfo_width()
        _rrect(c, 22, 22, 27, 50, 2.5, fill=p["accent"], outline="")
        c.create_text(40, 36, text=step.title, anchor="w",
                      font=self.f(14, bold=True), fill=p["title"])
        c.create_line(22, 66, w - 22, 66, fill=p["line"])

    def _state_colors(self, i: int, active: int):
        """返回 (底色, 边框色)：已算过 / 正在算 / 未算到。"""
        p = self.p
        if i < active:
            return p["state_done"]
        if i == active:
            return (p["hl_bg"], p["hl_line"])
        return p["state_todo"]

    def _draw_note(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        self._draw_caption(step)
        pw, ph = min(w - 120, 680), 150
        x1, y1 = (w - pw) / 2, h / 2 - ph / 2 + 8
        _rrect(c, x1, y1, x1 + pw, y1 + ph, 16, fill=p["subtle"], outline=p["line"], width=1)
        c.create_text(w / 2, h / 2 + 8, text=_clean(step.note), font=self.f(13),
                      fill=p["text"], width=pw - 64, justify="center")

    # ---- 除基取余 ----
    def _draw_div(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        self._draw_caption(step)
        data = step.data
        rows, active, base = data["rows"], data["active"], data["divisor"]

        n = len(rows)
        top = 104
        # 行高自适应：步骤多时压紧，步骤少时放宽
        row_h = max(12, min(42, (h - top - 24) / max(n, 1)))
        num_size = 16 if row_h >= 28 else (14 if row_h >= 18 else 12)
        x_div, x_op, x_quot, x_rem = 150, 196, 332, 364

        hy = top - 24
        c.create_text(x_rem + 23, hy, text="余数", font=self.f(9), fill=p["muted"])
        c.create_text(x_quot, hy, text="商", font=self.f(9), fill=p["muted"], anchor="e")
        c.create_text(x_div, hy, text="被除数", font=self.f(9), fill=p["muted"], anchor="e")
        c.create_text(w - 30, hy, text="倒序读 ↑", font=self.f(9, bold=True),
                      fill=p["hl_text"], anchor="e")

        cell_h = max(9, min(row_h - 8, 30))
        for i, row in enumerate(rows):
            y = top + i * row_h + row_h / 2
            on = (i == active)
            fill, outline = self._state_colors(i, active)
            width = 2 if on else 1
            ink = p["text"] if i <= active else p["ink_todo"]

            if on:
                _rrect(c, 30, y - row_h / 2 + 2, min(w - 108, 650), y + row_h / 2 - 2, 8,
                       fill=p["hl_bg"], outline="")

            c.create_text(x_div, y, text=str(row["dividend"]), anchor="e",
                          font=self.f(num_size, mono=True, bold=on), fill=ink)
            c.create_text(x_op, y, text=f"÷ {base} =", font=self.f(12, mono=True), fill=p["muted"])
            c.create_text(x_quot, y, text=str(row["quotient"]), anchor="e",
                          font=self.f(num_size, mono=True, bold=on), fill=ink)
            self._pill(x_rem, y, 46, cell_h, str(row["remainder"]),
                       p["red_soft"] if on else p["state_todo"][0],
                       p["red"] if on else p["state_todo"][1],
                       p["red"], self.f(num_size - 2, bold=True, mono=True))

            # 右侧竖排：每一步产生的位，自下而上读
            self._pill(w - 80, y, 32, cell_h, str(row["remainder"]),
                       fill, outline, p["hl_text"], self.f(num_size - 1, bold=on, mono=True))

        # 自下而上的读数箭头
        y_bottom = top + (n - 0.5) * row_h
        c.create_line(w - 36, y_bottom - 6, w - 36, top + 4, arrow="last", fill=p["amber"], width=2)

    # ---- 乘基取整 ----
    def _draw_mul(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        self._draw_caption(step)
        data = step.data
        rows, active, base = data["rows"], data["active"], data["base"]

        n = len(rows)
        top = 104
        row_h = max(12, min(42, (h - top - 24) / max(n, 1)))
        num_size = 15 if row_h >= 28 else (13 if row_h >= 18 else 11)
        x_before, x_op, x_prod, x_int, x_rest = 150, 196, 332, 364, 440

        hy = top - 24
        for x, text, anchor in ((x_before, "小数部分", "e"), (x_op + 8, "运算", "w"),
                                (x_prod, "乘积", "e"), (x_int + 23, "取整数位", "center"),
                                (x_rest, "剩余小数", "w")):
            c.create_text(x, hy, text=text, font=self.f(9), fill=p["muted"], anchor=anchor)
        c.create_text(w - 30, hy, text="正序读 ↓", font=self.f(9, bold=True),
                      fill=p["hl_text"], anchor="e")

        cell_h = max(9, min(row_h - 8, 30))
        for i, row in enumerate(rows):
            y = top + i * row_h + row_h / 2
            on = (i == active)
            fill, outline = self._state_colors(i, active)
            width = 2 if on else 1
            ink = p["text"] if i <= active else p["ink_todo"]

            if on:
                _rrect(c, 30, y - row_h / 2 + 2, min(w - 108, 690), y + row_h / 2 - 2, 8,
                       fill=p["hl_bg"], outline="")

            c.create_text(x_before, y, text=fmt(row["before"]), anchor="e",
                          font=self.f(num_size, mono=True), fill=ink)
            c.create_text(x_op, y, text=f"× {base} =", font=self.f(12, mono=True), fill=p["muted"])
            c.create_text(x_prod, y, text=fmt(row["product"]), anchor="e",
                          font=self.f(num_size, mono=True), fill=ink)
            self._pill(x_int, y, 46, cell_h, str(row["digit"]),
                       p["green_soft"] if on else p["state_todo"][0],
                       p["green"] if on else p["state_todo"][1],
                       p["green"], self.f(num_size - 1, bold=True, mono=True))
            c.create_text(x_rest, y, text=fmt(row["after"]),
                          font=self.f(num_size - 1, mono=True), fill=ink)
            self._pill(w - 80, y, 32, cell_h, str(row["digit"]),
                       fill, outline, p["hl_text"], self.f(num_size - 1, bold=on, mono=True))

        y_top = top + 0.5 * row_h
        c.create_line(w - 36, y_top - 16, w - 36, top + (n - 0.5) * row_h - 6,
                      arrow="last", fill=p["amber"], width=2)

    # ---- 按权展开 ----
    def _draw_weight(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        self._draw_caption(step)
        data = step.data
        digits, point, base, active = data["digits"], data["point"], data["base"], data["active"]

        n = len(digits)
        box = max(30, min(54, (w - 200) / max(n, 1), (h - 150) * 0.45))
        gap = 8
        total_w = n * box + (n - 1) * gap
        x0 = (w - total_w) / 2
        y_box = 92
        box_h = box
        # 画布较矮时省略中间的展开式，只保留方块与累加结果
        show_expr = h >= 260

        for i, digit in enumerate(digits):
            x = x0 + i * (box + gap)
            exp = point - 1 - i
            on = (i == active)
            fill, outline = self._state_colors(i, active)
            width = 2 if on else 1
            c.create_text(x + box / 2, y_box - 14, text=f"{base}{sup(exp)}",
                          font=self.f(10, bold=on),
                          fill=p["accent_text"] if on else p["muted"])
            _rrect(c, x, y_box, x + box, y_box + box_h, 10, fill=fill, outline=outline, width=width)
            if digit:
                digit_color = p["text"] if i <= active else p["ink_todo"]
            else:
                digit_color = p["faint"]
            c.create_text(x + box / 2, y_box + box_h / 2, text=str(digit),
                          font=self.f(18, bold=True, mono=True), fill=digit_color)
            if on:
                term_color = p["hl_text"]
            elif i < active:
                term_color = p["text"]
            else:
                term_color = p["faint"]
            c.create_text(x + box / 2, y_box + box_h + 18, text=fmt(digit * (base ** exp)),
                          font=self.f(10, bold=on, mono=True), fill=term_color)
            if i == point - 1 and point < n:
                c.create_text(x + box + gap / 2 + 1, y_box + box_h / 2, text=".",
                              font=self.f(22, bold=True, mono=True), fill=p["text"])

        if data["terms"] and show_expr:
            expr = "  +  ".join(f"{t['digit']}×{base}{sup(t['exp'])}" for t in data["terms"])
            c.create_text(w / 2, y_box + box_h + 50, text=expr, font=self.f(11, mono=True),
                          fill=p["text"], width=w - 120, justify="center")

        text = f"累加到当前  =  {fmt(data['partial'])}"
        tw = 120 + len(text) * 11
        y = h - 46
        _rrect(c, (w - tw) / 2, y - 22, (w + tw) / 2, y + 22, 22, fill=p["accent_soft"], outline="")
        c.create_text(w / 2, y, text=text, font=self.f(14, bold=True), fill=p["accent_text"])

    # ---- 分组法 ----
    def _draw_group(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        self._draw_caption(step)
        data = step.data
        groups, active, gs = data["groups"], data["active"], data["group_size"]
        src, dst = data["src"], data["dst"]

        bit_w = 26
        group_w = gs * bit_w + 20
        gap = 16
        total_w = len(groups) * group_w + (len(groups) - 1) * gap
        x = (w - total_w) / 2
        y_top = 112
        box_h = 58

        for i, group in enumerate(groups):
            on = (i == active)
            fill, outline = self._state_colors(i, active)
            width = 2 if on else 1
            _rrect(c, x, y_top, x + group_w, y_top + box_h, 10,
                   fill=fill, outline=outline, width=width)
            for j, ch in enumerate(group["bits"]):
                c.create_text(x + 10 + j * bit_w + bit_w / 2, y_top + box_h / 2, text=ch,
                              font=self.f(16, mono=True),
                              fill=p["text"] if i <= active else p["ink_todo"])
            cx, cy = x + group_w / 2, y_top + box_h + 32
            r = 17
            c.create_oval(cx - r, cy - r, cx + r, cy + r,
                          fill=p["amber_soft"] if on else p["state_todo"][0],
                          outline=p["hl_line"] if on else p["state_todo"][1], width=width)
            c.create_text(cx, cy, text=group["digit"], font=self.f(18, bold=True, mono=True),
                          fill=p["hl_text"] if on else p["text"])
            if group["is_frac"] and i > 0 and not groups[i - 1]["is_frac"]:
                c.create_text(x - gap / 2, y_top + box_h / 2, text=".",
                              font=self.f(24, bold=True, mono=True), fill=p["text"])
            x += group_w + gap

        other = BASE_NAME[dst] if src == 2 else BASE_NAME[src]
        c.create_text(w / 2, y_top + box_h + 72,
                      text=f"每一组 {gs} 位二进制，对应 {other} 的一位",
                      font=self.f(10), fill=p["muted"])
        c.create_text(w / 2, h - 32, text="分组顺序：整数部分从右往左，小数部分从左往右",
                      font=self.f(11), fill=p["hl_text"])

    # ---- 读数 / 结果 ----
    def _hero_card(self, w, h, label, big, fill, outline, big_color, size=30):
        """画布中央的大卡片：用于「读数」和「最终结果」两种步骤。"""
        c = self.canvas
        cw = max(340, min(w - 80, 640))
        # 画布较矮时卡片跟着变矮，并缩小数字字号，避免和顶部标题重叠
        ch = max(96, min(168, h - 100))
        compact = ch < 150
        x1, y1 = (w - cw) / 2, h / 2 - ch / 2 - 6
        _rrect(c, x1, y1, x1 + cw, y1 + ch, 18, fill=fill, outline=outline, width=1)
        c.create_text(w / 2, y1 + (24 if compact else 34), text=label, font=self.f(11), fill=self.p["muted"])
        c.create_text(w / 2, y1 + (ch - 34 if compact else 100), text=big,
                      font=self.f(22 if compact else size, bold=True, mono=True), fill=big_color)
        return y1 + ch

    def _draw_read(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        self._draw_caption(step)
        data = step.data
        digits = data.get("digits", "")
        arrow = {"reverse": "↑  自下而上读", "forward": "↓  自上而下读"}.get(data.get("order"), "逐项相加")
        self._hero_card(w, h, arrow, digits, p["accent_soft"], p["accent_line"], p["title"], size=34)
        c.create_text(w / 2, h - 34, text=_clean(step.note), font=self.f(11),
                      fill=p["text"], width=w - 140, justify="center")

    def _draw_result(self, step: Step) -> None:
        c, p = self.canvas, self.p
        w, h = c.winfo_width(), c.winfo_height()
        data = step.data
        approx = data.get("approx", False)
        text = ("≈ " if approx else "") + data["result"] + BASE_SUFFIX[data["base"]]
        self._hero_card(w, h, "最终结果", text, p["green_soft"], p["green_line"], p["green"],
                        size=30 if len(text) <= 14 else 24)
        c.create_text(w / 2, h - 34, text=_clean(step.note), font=self.f(11),
                      fill=p["text"], width=w - 140, justify="center")


def run() -> None:
    root = tk.Tk()
    ConverterApp(root)

    # 窗口居中
    root.update_idletasks()
    x = (root.winfo_screenwidth() - 1280) // 2
    y = max(0, (root.winfo_screenheight() - 820) // 2 - 20)
    root.geometry(f"+{x}+{y}")
    root.mainloop()


if __name__ == "__main__":
    run()
