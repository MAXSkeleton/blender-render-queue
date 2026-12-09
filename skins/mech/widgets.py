"""「机械」外观的自绘控件：外壳折叠框、键帽按钮、键帽勾选/单选、OLED 步进框、键帽任务卡。

画法全部来自 MK-75 键盘风格稿：
  外壳 = 圆角壳体 + 上沿高光 + 下沿厚度 + 右下 45° 硬投影
  按钮 / 卡片 = 一枚键帽（硬投影 + 底座 + 梯形顶面），按下时沉下去
  数字 = 内嵌 OLED 黑屏；状态色用橙色 LED
"""
import tkinter as tk

from . import theme as T
from ..menu import Dropdown as _Dropdown, RadioGroup  # noqa: F401

SH = T.KEY_SHADOW          # 每个键帽右下要留的投影边


# --------------------------------------------------------------------------
# 提示气泡：悬停出现，移开立即消失（深色 OLED 小屏）
# --------------------------------------------------------------------------
class Tooltip:
    def __init__(self, widget, text, delay=320):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._after = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")
        widget._tooltip = self

    def _schedule(self, _e=None):
        self._cancel()
        self._after = self.widget.after(self.delay, self.show)

    def _cancel(self):
        if self._after:
            try:
                self.widget.after_cancel(self._after)
            except Exception:
                pass
            self._after = None

    def show(self):
        if self._tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.attributes("-topmost", True)
        tip.configure(bg=T.OLED)
        lbl = tk.Label(tip, text=self.text, bg=T.TIP_BG, fg=T.TIP_TEXT,
                       font=T.F_SMALL, justify="left", padx=10, pady=7)
        lbl.pack(padx=1, pady=1)
        tip.geometry(f"+{x}+{y}")
        self._tip = tip
        self.widget.after(6000, self.hide)

    def hide(self, _e=None):
        self._cancel()
        if self._tip:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


# --------------------------------------------------------------------------
# 图标
# --------------------------------------------------------------------------
def draw_icon(c, kind, cx, cy, color, s=1.0, tags=()):
    if kind == "plus":
        c.create_line(cx - 4.5 * s, cy, cx + 4.5 * s, cy, fill=color, width=1.6,
                      capstyle="round", tags=tags)
        c.create_line(cx, cy - 4.5 * s, cx, cy + 4.5 * s, fill=color, width=1.6,
                      capstyle="round", tags=tags)
    elif kind == "trash":
        c.create_line(cx - 5 * s, cy - 4 * s, cx + 5 * s, cy - 4 * s, fill=color,
                      width=1.4, capstyle="round", tags=tags)
        c.create_line(cx - 2.5 * s, cy - 6.5 * s, cx + 2.5 * s, cy - 6.5 * s, fill=color,
                      width=1.4, capstyle="round", tags=tags)
        p = T.rounded_points(cx - 4 * s, cy - 2.5 * s, cx + 4 * s, cy + 6 * s, 1.6 * s, steps=2)
        c.create_polygon(p, fill="", outline=color, width=1.3, tags=tags)
        c.create_line(cx - 1.5 * s, cy, cx - 1.5 * s, cy + 3.5 * s, fill=color, width=1.1,
                      tags=tags)
        c.create_line(cx + 1.5 * s, cy, cx + 1.5 * s, cy + 3.5 * s, fill=color, width=1.1,
                      tags=tags)
    elif kind == "folder":
        c.create_line(cx - 6 * s, cy - 1 * s, cx - 6 * s, cy - 4 * s, cx - 2 * s, cy - 4 * s,
                      cx - 1 * s, cy - 2.5 * s, cx + 6 * s, cy - 2.5 * s, cx + 6 * s, cy + 4 * s,
                      cx - 6 * s, cy + 4 * s, cx - 6 * s, cy - 1 * s,
                      fill=color, width=1.3, joinstyle="round", tags=tags)
    elif kind == "close":
        c.create_line(cx - 4 * s, cy - 4 * s, cx + 4 * s, cy + 4 * s, fill=color, width=1.6,
                      capstyle="round", tags=tags)
        c.create_line(cx + 4 * s, cy - 4 * s, cx - 4 * s, cy + 4 * s, fill=color, width=1.6,
                      capstyle="round", tags=tags)
    elif kind == "play":
        c.create_polygon(cx - 3.5 * s, cy - 5 * s, cx + 5 * s, cy, cx - 3.5 * s, cy + 5 * s,
                         fill=color, outline=color, joinstyle="round", tags=tags)
    elif kind == "stop":
        c.create_polygon(T.rounded_points(cx - 4.5 * s, cy - 4.5 * s, cx + 4.5 * s,
                                          cy + 4.5 * s, 1.2 * s, steps=2),
                         fill=color, outline=color, tags=tags)
    elif kind == "chevron":
        c.create_line(cx - 4 * s, cy - 2 * s, cx, cy + 2 * s, cx + 4 * s, cy - 2 * s,
                      fill=color, width=1.6, capstyle="round", joinstyle="round", tags=tags)
    elif kind == "check":
        c.create_line(cx - 4.5 * s, cy, cx - 1 * s, cy + 3.5 * s, cx + 4.5 * s, cy - 4 * s,
                      fill=color, width=1.9, capstyle="round", joinstyle="round", tags=tags)
    elif kind == "refresh":
        c.create_arc(cx - 4.5 * s, cy - 4.5 * s, cx + 4.5 * s, cy + 4.5 * s, start=40,
                     extent=280, style="arc", outline=color, width=1.5, tags=tags)
        c.create_line(cx + 3.6 * s, cy - 3.2 * s, cx + 5.2 * s, cy - 0.4 * s, tags=tags,
                      fill=color, width=1.5, capstyle="round")
        c.create_line(cx + 5.2 * s, cy - 0.4 * s, cx + 2.4 * s, cy - 0.9 * s, tags=tags,
                      fill=color, width=1.5, capstyle="round")


# --------------------------------------------------------------------------
# 图标按钮：一枚小功能键
# --------------------------------------------------------------------------
class IconButton(tk.Canvas):
    """支持 plus / trash / folder / close / play / stop / refresh 的小键帽。"""

    def __init__(self, master, icon, command=None, size=(26, 22),
                 color=T.KEY_TEXT, hover=T.KEY_TEXT, bg=T.PANEL, tip=None):
        super().__init__(master, width=size[0] + SH, height=size[1] + SH, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.icon = icon
        self.command = command
        self.color = color
        self.hover_color = hover
        self._bg = bg
        self._hovering = False
        self._down = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()
        if tip:
            Tooltip(self, tip)

    def _draw(self):
        self.delete("all")
        w, h = int(self["width"]) - SH, int(self["height"]) - SH
        tx1, ty1, tx2, ty2 = T.key(self, 0, 0, w, h, kind="alpha",
                                   down=self._down, hover=self._hovering, bg=self._bg)
        draw_icon(self, self.icon, (tx1 + tx2) / 2, (ty1 + ty2) / 2,
                  self.hover_color if self._hovering else self.color, s=0.9)

    def _enter(self, _e):
        self._hovering = True
        self._draw()

    def _leave(self, _e):
        self._hovering = False
        self._down = False
        self._draw()

    def _press(self, _e):
        self._down = True
        self._draw()
        if self.command:
            self.command()

    def _release(self, _e):
        self._down = False
        self._draw()


# --------------------------------------------------------------------------
# 文字按钮：一枚带文字的键帽（主按钮＝橙色强调键）
# --------------------------------------------------------------------------
class TextButton(tk.Canvas):
    H = 24

    def __init__(self, master, text, command=None, icon=None, primary=False,
                 width=None, height=None, bg=T.PANEL, tip=None):
        self._font = T.font_obj(9, "bold" if primary else "normal")
        icon_w = 18 if icon else 0
        text_w = self._font.measure(text)
        w = width or (text_w + icon_w + 24)
        h = height or self.H
        super().__init__(master, width=w + SH, height=h + SH, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.icon = icon
        self.primary = primary
        self.command = command
        self.enabled = True
        self._bg = bg
        self._hover = False
        self._down = False
        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()
        if tip:
            Tooltip(self, tip)

    def _set(self, hover=None, down=None):
        if hover is not None:
            self._hover = hover
        if down is not None:
            self._down = down
        self._draw()

    def _press(self, _e):
        if not self.enabled:
            return
        self._set(down=True)
        if self.command:
            self.command()

    def _release(self, _e):
        self._set(down=False)

    def set_text(self, text, icon=None):
        self.text = text
        if icon is not None:
            self.icon = icon
        self._draw()

    def set_icon(self, icon):
        self.icon = icon
        self._draw()

    def set_primary(self, primary):
        self.primary = primary
        self._draw()

    def set_enabled(self, flag):
        self.enabled = flag
        self.configure(cursor="hand2" if flag else "arrow")
        self._draw()

    def _draw(self):
        self.delete("all")
        w, h = int(self["width"]) - SH, int(self["height"]) - SH
        if not self.enabled:
            kind = "dis"
        elif self.primary:
            kind = "accent"
        else:
            kind = "alpha"
        tx1, ty1, tx2, ty2 = T.key(self, 0, 0, w, h, kind=kind, down=self._down,
                                   hover=self._hover and self.enabled, bg=self._bg)
        fg = T.key_fg(kind)
        cy = (ty1 + ty2) / 2
        if self.icon:
            draw_icon(self, self.icon, tx1 + 11, cy, fg, s=0.9)
            self.create_text(tx1 + 21, cy, text=self.text, anchor="w", fill=fg,
                             font=self._font)
        else:
            self.create_text((tx1 + tx2) / 2, cy, text=self.text, anchor="center",
                             fill=fg, font=self._font)


# --------------------------------------------------------------------------
# 折叠框：键盘外壳（圆角 + 上沿高光 + 下沿厚度 + 右下硬投影）
# --------------------------------------------------------------------------
class Section(tk.Frame):
    HEADER_H = 30
    FOOT_H = 8
    SHADOW = 7          # 外壳硬投影的偏移
    RADIUS = 8

    def __init__(self, master, title, opened=False, on_toggle=None):
        super().__init__(master, bg=T.BG)
        self.title = title
        self.opened = opened
        self.on_toggle = on_toggle
        self._hover = False

        # 底层：整块硬投影（跟外壳同一个圆角矩形，往右下挪 SHADOW）
        # 尺寸必须写死成 1x1：Tk 的 Canvas 默认会申请 10cm×7cm（约 378×265），
        # 这块画布跨了两行两列，不写死的话每个折叠框都被它撑到 265px 高，永远折不回去。
        self.shadow = tk.Canvas(self, width=1, height=1, bg=T.BG,
                                highlightthickness=0, bd=0)
        self.shadow.grid(row=0, column=0, rowspan=2, columnspan=2, sticky="nsew")
        self.shadow.bind("<Configure>", lambda e: self._draw_shadow())

        self.case = tk.Frame(self, bg=T.PANEL)
        self.case.grid(row=0, column=0, sticky="nsew")
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, minsize=self.SHADOW)
        self.grid_rowconfigure(1, minsize=self.SHADOW)

        self.header = tk.Canvas(self.case, width=1, height=self.HEADER_H, bg=T.BG,
                                highlightthickness=0, bd=0, cursor="hand2")
        self.header.pack(fill="x")
        self.header.bind("<Configure>", lambda e: self._draw_header())
        self.header.bind("<Button-1>", lambda e: self.toggle())
        self.header.bind("<Enter>", self._enter)
        self.header.bind("<Leave>", self._leave)

        self.body_outer = tk.Frame(self.case, bg=T.PANEL)
        self.body = tk.Frame(self.body_outer, bg=T.PANEL)
        self.body.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        self.footer = tk.Canvas(self.case, width=1, height=self.FOOT_H, bg=T.BG,
                                highlightthickness=0, bd=0)
        self.footer.bind("<Configure>", lambda e: self._draw_footer())

        if opened:
            self.body_outer.pack(fill="x")
            self.footer.pack(fill="x")
        self._draw_header()

    # -- 交互 ---------------------------------------------------------
    def _enter(self, _e):
        self._hover = True
        self._draw_header()

    def _leave(self, _e):
        self._hover = False
        self._draw_header()

    def toggle(self):
        self.opened = not self.opened
        if self.opened:
            self.body_outer.pack(fill="x")
            self.footer.pack(fill="x")
        else:
            self.body_outer.pack_forget()
            self.footer.pack_forget()
        self._draw_header()
        if self.on_toggle:
            self.on_toggle(self.opened)

    # -- 绘制 ---------------------------------------------------------
    def _draw_shadow(self):
        c = self.shadow
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20 or h < 20:
            return
        T.round_rect(c, self.SHADOW, self.SHADOW, w, h, self.RADIUS,
                     fill=T.shadow_on(T.BG))

    def _draw_header(self):
        c = self.header
        c.delete("all")
        w = c.winfo_width()
        w = w if w > 1 else 400
        h = self.HEADER_H
        fill = T.HEADER_HOVER if self._hover else T.HEADER
        if self.opened:
            T.round_rect(c, 0, 0, w, h + 1, self.RADIUS, fill=fill, corners="tl tr")
        else:
            # 合上时整块就是一个壳：圆角 + 下沿厚度
            T.round_rect(c, 0, 0, w, h, self.RADIUS, fill=T.CASE_EDGE)
            T.round_rect(c, 0, 0, w, h - 5, self.RADIUS, fill=fill, corners="tl tr")
        c.create_line(self.RADIUS, 1, w - self.RADIUS, 1, fill=T.CASE_HI, width=1)
        y = h / 2 - (0 if self.opened else 2)
        T.chevron(c, 16, y, "down" if self.opened else "right", T.TEXT, size=3.6,
                  width=1.6)
        c.create_text(30, y, text=self.title, anchor="w", fill=T.TEXT, font=T.F_TITLE)
        # 右侧三颗 LED：展开时第一颗点亮（跟键盘右上角那排指示灯一个意思）
        for i in range(3):
            cx = w - 20 - i * 11
            lit = self.opened and i == 0
            c.create_oval(cx - 3, y - 3, cx + 3, y + 3,
                          fill=T.ACC_TOP if lit else T.CASE_EDGE,
                          outline=T.ACC_BASE if lit else T.CASE_EDGE)

    def _draw_footer(self):
        c = self.footer
        c.delete("all")
        w = c.winfo_width()
        w = w if w > 1 else 400
        h = self.FOOT_H
        T.round_rect(c, 0, 0, w, h, self.RADIUS, fill=T.CASE_EDGE, corners="bl br")
        c.create_rectangle(0, 0, w, h - 5, fill=T.PANEL, outline=T.PANEL)


# --------------------------------------------------------------------------
# 复选框：一枚小键帽，打勾时换成橙色强调键
# --------------------------------------------------------------------------
class CheckBox(tk.Canvas):
    S = 16

    def __init__(self, master, text, value=False, command=None, bg=T.PANEL):
        self._font = T.font_obj(9)
        w = self.S + 8 + self._font.measure(text) + 4
        super().__init__(master, width=w + SH, height=self.S + 2 + SH, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.value = bool(value)
        self.command = command
        self._bg = bg
        self._hover = False
        self._down = False
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw(hover=False))
        self._draw()

    def _draw(self, hover=False):
        self._hover = hover
        self.delete("all")
        kind = "accent" if self.value else "alpha"
        tx1, ty1, tx2, ty2 = T.key(self, 0, 1, self.S, self.S + 1, kind=kind,
                                   down=self._down, hover=hover, bg=self._bg, depth=4,
                                   r=5)
        if self.value:
            cx, cy = (tx1 + tx2) / 2, (ty1 + ty2) / 2
            draw_icon(self, "check", cx, cy, T.ACC_TEXT, s=0.78)
        self.create_text(self.S + SH + 7, (ty1 + ty2) / 2, text=self.text, anchor="w",
                         fill=T.TEXT if self.value else T.MUTED, font=T.F_BODY)

    def _press(self, _e):
        self._down = True
        self._draw(self._hover)
        self.value = not self.value
        self._draw(self._hover)
        if self.command:
            self.command(self.value)

    def _release(self, _e):
        self._down = False
        self._draw(self._hover)


# --------------------------------------------------------------------------
# 单选：小键帽，选中时换成橙色强调键 + 中心白点
# --------------------------------------------------------------------------
class Radio(tk.Canvas):
    S = 16

    def __init__(self, master, text, group, value, command=None, bg=T.PANEL):
        self._font = T.font_obj(9)
        w = self.S + 8 + self._font.measure(text) + 4
        super().__init__(master, width=w + SH, height=self.S + 2 + SH, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.group = group
        self.value = value
        self.command = command
        self.enabled = True
        self._bg = bg
        self._hover = False
        self._down = False
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw(hover=False))
        self._draw()

    def _draw(self, hover=False):
        self._hover = hover
        self.delete("all")
        on = self.group.value == self.value
        if not self.enabled:
            kind = "dis"
        elif on:
            kind = "accent"
        else:
            kind = "alpha"
        tx1, ty1, tx2, ty2 = T.key(self, 0, 1, self.S, self.S + 1, kind=kind,
                                   down=self._down, hover=hover and self.enabled,
                                   bg=self._bg, depth=4, r=5)
        cx, cy = (tx1 + tx2) / 2, (ty1 + ty2) / 2
        if on:
            self.create_oval(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6,
                             fill=T.ACC_TEXT, outline=T.ACC_TEXT)
        fg = T.TEXT if (on and self.enabled) else (T.MUTED if self.enabled else T.DIM)
        self.create_text(self.S + SH + 7, cy, text=self.text, anchor="w", fill=fg,
                         font=T.F_BODY)

    def set_enabled(self, flag):
        self.enabled = flag
        self.configure(cursor="hand2" if flag else "arrow")
        self._draw(self._hover)

    def _press(self, _e):
        if not self.enabled:
            return
        self._down = True
        self._draw(self._hover)
        self.group.set(self.value)

    def _release(self, _e):
        self._down = False
        self._draw(self._hover)


# --------------------------------------------------------------------------
# 步进数字框：[−] 键 + OLED 数字屏 + [+] 键
# --------------------------------------------------------------------------
class Stepper(tk.Frame):
    H = 24
    BTN = 22          # 加减键宽度
    VAL = 52          # OLED 数字屏宽度
    GAP = 6

    def __init__(self, master, value, minimum, maximum, step=1, suffix="",
                 command=None, width=None, bg=T.PANEL):
        super().__init__(master, bg=bg)
        self.min = minimum
        self.max = maximum
        self.step = step
        self.suffix = suffix
        self.command = command
        self.enabled = True
        self._value = int(value)
        self._bg = bg
        self._side = None
        self._down = None
        self._editor = None

        self._font = T.font_obj(9)
        self._mono = T.font_obj(10, family=T.MONO)
        w = self.BTN + self.GAP + self.VAL + self.GAP + self.BTN
        self.canvas = tk.Canvas(self, width=w + SH, height=self.H + SH, bg=bg,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.bind("<Enter>", lambda e: self._set_hover(True))
        self.canvas.bind("<Leave>", lambda e: self._set_hover(False))
        self.canvas.bind("<Motion>", self._motion)
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Button-4>", lambda e: self._step(1))
        self.canvas.bind("<Button-5>", lambda e: self._step(-1))
        self._draw()

    # -- 几何 ---------------------------------------------------------
    def _zones(self):
        """(减键 x1, 减键 x2, 数字屏 x1, 数字屏 x2, 加键 x1, 加键 x2)"""
        a1, a2 = 0, self.BTN
        v1, v2 = a2 + self.GAP, a2 + self.GAP + self.VAL
        b1, b2 = v2 + self.GAP, v2 + self.GAP + self.BTN
        return a1, a2, v1, v2, b1, b2

    def _side_at(self, x):
        a1, a2, v1, v2, b1, b2 = self._zones()
        if x <= a2 + self.GAP / 2:
            return "left"
        if x >= b1 - self.GAP / 2:
            return "right"
        return None

    # -- 绘制 ---------------------------------------------------------
    def _draw(self):
        c = self.canvas
        c.delete("all")
        h = self.H
        a1, a2, v1, v2, b1, b2 = self._zones()
        kind = "alpha" if self.enabled else "dis"
        for side, x1, x2 in (("left", a1, a2), ("right", b1, b2)):
            T.key(c, x1, 0, x2, h, kind=kind, down=self._down == side,
                  hover=self._side == side and self.enabled, bg=self._bg, depth=4, r=5)
            cx, cy = (x1 + x2) / 2, (h - 4) / 2
            fg = T.key_fg(kind)
            c.create_line(cx - 4, cy, cx + 4, cy, fill=fg, width=1.6, capstyle="round")
            if side == "right":
                c.create_line(cx, cy - 4, cx, cy + 4, fill=fg, width=1.6,
                              capstyle="round")
        # 数字屏：OLED 黑底等宽字
        T.oled(c, v1, 1, v2, h - 1, r=5)
        c.create_text((v1 + v2) / 2, h / 2, text=f"{self._value}{self.suffix}",
                      fill=T.OLED_TEXT if self.enabled else T.OLED_DIM,
                      font=self._mono)
        if self.enabled:
            c.configure(cursor="xterm" if self._side is None else "hand2")
        else:
            c.configure(cursor="arrow")

    def _set_hover(self, flag):
        if not flag:
            self._side = None
            self._down = None
        self._draw()

    def _motion(self, event):
        if self._editor:
            return
        side = self._side_at(event.x)
        if side != self._side:
            self._side = side
            self._draw()

    # -- 交互 ---------------------------------------------------------
    def _wheel(self, event):
        self._step(1 if event.delta > 0 else -1)

    def _step(self, sign):
        if not self.enabled:
            return
        self.set(self._value + sign * self.step)

    def _press(self, event):
        if not self.enabled or self._editor:
            return
        side = self._side_at(event.x)
        if side is None:
            self._edit()
            return
        self._down = side
        self._draw()
        self._step(-1 if side == "left" else 1)

    def _release(self, _event):
        self._down = None
        self._draw()

    def _edit(self):
        if self._editor:
            return
        _, _, v1, v2, _, _ = self._zones()
        e = tk.Entry(self.canvas, justify="center", bg=T.OLED, fg=T.OLED_TEXT,
                     insertbackground=T.OLED_TEXT, relief="flat", font=self._mono,
                     highlightthickness=0, bd=0)
        e.insert(0, str(self._value))
        e.place(x=v1 + 2, y=3, width=self.VAL - 4, height=self.H - 6)
        e.focus_set()
        e.selection_range(0, "end")
        e.bind("<Return>", lambda ev: self._commit())
        e.bind("<Escape>", lambda ev: self._cancel())
        e.bind("<FocusOut>", lambda ev: self._commit())
        self._editor = e

    def _close_editor(self):
        # 先把引用清掉再 destroy：destroy 会触发 FocusOut，避免递归进来
        e, self._editor = self._editor, None
        if e:
            try:
                e.destroy()
            except Exception:
                pass

    def _cancel(self):
        self._close_editor()
        self._draw()

    def _commit(self, silent=False):
        if not self._editor:
            return
        txt = self._editor.get().strip()
        self._close_editor()
        try:
            v = int(txt)
        except ValueError:
            v = self._value
        self.set(v)

    # -- 对外 ---------------------------------------------------------
    def get(self):
        self._commit(silent=True)
        return self._value

    def set(self, value):
        if not self.enabled:
            return
        try:
            v = int(value)
        except (TypeError, ValueError):
            v = self._value
        self._value = max(self.min, min(self.max, v))
        self._draw()
        if self.command:
            self.command(self._value)

    def set_enabled(self, flag):
        self.enabled = bool(flag)
        if not self.enabled:
            self._close_editor()
            self._down = None
        self._draw()

    def set_max(self, maximum):
        self.max = max(self.min, maximum)
        if self._value > self.max:
            self.set(self.max)


# --------------------------------------------------------------------------
# 下拉框：一枚长键帽（弹出的候选列表沿用共用实现）
# --------------------------------------------------------------------------
class Dropdown(_Dropdown):
    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        w = w if w > 40 else 320
        h = int(self["height"])
        bg = self.cget("bg")
        tx1, ty1, tx2, ty2 = T.key(self, 0, 0, w - SH, h - SH, kind="alpha",
                                   hover=self._hover, bg=bg, depth=5, r=7)
        item = self.current()
        main = (item or {}).get("label") or self._note or self._placeholder
        sub = (item or {}).get("path", "")
        cy = (ty1 + ty2) / 2
        self.create_text(tx1 + 8, cy - (7 if sub else 0),
                         text=T.ellipsis(self._f_main, main, w - 46), anchor="w",
                         fill=T.KEY_TEXT if item else T.DIM, font=self._f_main)
        if sub:
            self.create_text(tx1 + 8, cy + 9,
                             text=T.ellipsis(self._f_sub, sub, w - 46), anchor="w",
                             fill=T.MUTED, font=self._f_sub)
        T.chevron(self, tx2 - 10, cy, "down", T.MUTED, size=3.6, width=1.6)


# --------------------------------------------------------------------------
# 可滚动的任务队列：每张任务卡都是一枚大键帽，躺在定位板上
# --------------------------------------------------------------------------
class QueueView(tk.Frame):
    CARD_H = 88
    GAP = 8
    PAD = 8

    def __init__(self, master, on_delete, on_change_output, on_start=None,
                 on_reorder=None):
        super().__init__(master, bg=T.PANEL)
        self.on_delete = on_delete
        self.on_change_output = on_change_output
        self.on_reorder = on_reorder
        self.tasks = []
        self._bound = set()
        self._geo = {}
        self.drag_enabled = True
        self._drag_uid = None
        self._drag_xy = (0, 0)
        self._drag_on = False

        self.canvas = tk.Canvas(self, width=1, bg=T.PLATE, highlightthickness=0, bd=0,
                                height=int(self.CARD_H * 2.5 + self.GAP * 2))
        self.canvas.pack(side="left", fill="x")
        self.bar = tk.Canvas(self, width=6, height=1, bg=T.PANEL, highlightthickness=0,
                             bd=0)
        self.bar.pack(side="right", fill="y", padx=(4, 0))

        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))
        self.bar.bind("<Button-1>", self._bar_click)
        self.bar.bind("<B1-Motion>", self._bar_drag)
        self.canvas.bind("<ButtonPress-1>", self._drag_press)
        self.canvas.bind("<B1-Motion>", self._drag_motion)
        self.canvas.bind("<ButtonRelease-1>", self._drag_release)

        self._f_name = T.font_obj(9, "bold")
        self._f_small = T.font_obj(8)

    # -- 数据 ---------------------------------------------------------
    def set_tasks(self, tasks):
        self.tasks = tasks
        self.redraw()

    def find(self, uid):
        for t in self.tasks:
            if t["uid"] == uid:
                return t
        return None

    # -- 滚动 ---------------------------------------------------------
    def _wheel(self, event):
        if self.canvas.bbox("all") is None:
            return
        region_h = self.canvas.bbox("all")[3]
        if region_h <= self.canvas.winfo_height():
            return
        self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        self._draw_thumb()

    def _scroll_top(self):
        return self.canvas.canvasy(0)

    def _draw_thumb(self):
        self.bar.delete("all")
        h = self.bar.winfo_height() or 1
        w = 6
        content = self.canvas.bbox("all")
        if not content:
            return
        total = max(content[3], 1)
        view = self.canvas.winfo_height() or 1
        if total <= view:
            return
        frac = view / total
        th = max(24, int(h * frac))
        top = (self._scroll_top() / total) * h
        top = max(0, min(h - th, top))
        T.round_rect(self.bar, 1, top, w - 1, top + th, 3, fill=T.MOD_BASE)

    def _bar_click(self, event):
        content = self.canvas.bbox("all")
        if not content:
            return
        total = content[3]
        view = self.canvas.winfo_height() or 1
        if total <= view:
            return
        frac = (event.y / max(1, self.bar.winfo_height()))
        self.canvas.yview_moveto(max(0.0, min(1.0, frac - (view / total) / 2)))
        self._draw_thumb()

    def _bar_drag(self, event):
        self._bar_click(event)

    # -- 拖拽排序 -----------------------------------------------------
    def index_at(self, y_view):
        """屏幕坐标 y → 卡片下标（拖拽落点用）。"""
        if not self.tasks:
            return None
        step = self.CARD_H + self.GAP
        y = self.canvas.canvasy(y_view) - self.PAD
        idx = int(max(0.0, y) // step)
        return max(0, min(len(self.tasks) - 1, idx))

    def _index_of(self, uid):
        for i, t in enumerate(self.tasks):
            if t["uid"] == uid:
                return i
        return None

    def _drag_press(self, event):
        if not self.drag_enabled or not self.tasks:
            return
        # 按下点若压在删除图标 / 输出目录行上，交给它们自己的 tag 绑定处理
        for item in self.canvas.find_overlapping(event.x, event.y, event.x, event.y):
            tags = self.canvas.gettags(item)
            if any(str(tg).startswith(("del:", "out:")) for tg in tags):
                return
        idx = self.index_at(event.y)
        if idx is None:
            return
        self._drag_uid = self.tasks[idx]["uid"]
        self._drag_xy = (event.x, event.y)
        self._drag_on = False

    def _drag_motion(self, event):
        if self._drag_uid is None:
            return
        if not self._drag_on:
            x0, y0 = self._drag_xy
            if abs(event.x - x0) < 5 and abs(event.y - y0) < 5:
                return               # 小于阈值当单击，别把点击当拖拽
            self._drag_on = True
            self.canvas.configure(cursor="hand2")
        target = self.index_at(event.y)
        cur = self._index_of(self._drag_uid)
        if target is not None and cur is not None and target != cur:
            self.tasks.insert(target, self.tasks.pop(cur))
            self.redraw()
        self._auto_scroll(event)

    def _auto_scroll(self, event):
        """拖到列表上下边缘时自动滚动，长队列也能拖到底。"""
        h = self.canvas.winfo_height() or 1
        if event.y < 12:
            self.canvas.yview_scroll(-1, "units")
            self._draw_thumb()
        elif event.y > h - 12:
            self.canvas.yview_scroll(1, "units")
            self._draw_thumb()

    def _drag_release(self, _event=None):
        moved = self._drag_on
        self._drag_uid = None
        self._drag_on = False
        try:
            self.canvas.configure(cursor="")
        except tk.TclError:
            pass
        if not moved:
            return
        if self.on_reorder:
            self.on_reorder([t["uid"] for t in self.tasks])
        else:
            self.redraw()

    # -- 绘制 ---------------------------------------------------------
    def redraw(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width() or 480
        if w < 60:
            return
        y = self.PAD
        for i, t in enumerate(self.tasks):
            self._draw_card(i, t, y, w)
            y += self.CARD_H + self.GAP
        if not self.tasks:
            c.create_text(w / 2, 96, text="队列为空 · 点击「添加任务」选择 .blend",
                          fill=T.DIM, font=T.F_BODY)
        total_h = max(y - self.GAP + self.PAD, 1)
        c.configure(scrollregion=(0, 0, w, total_h))
        view = c.winfo_height() or 1
        if total_h <= view:
            c.yview_moveto(0)
        self._draw_thumb()

    def _draw_card(self, index, t, y, w):
        c = self.canvas
        x1, x2 = self.PAD, w - self.PAD - SH - 2
        y1, y2 = y, y + self.CARD_H
        uid = t["uid"]
        status = t.get("status", "pending")
        rendering = status == "rendering"
        failed = status == "failed"

        # 渲染中 = 深色功能键，其余 = 浅色字母键；正在拖的那张沉下去
        kind = "mod" if rendering else "alpha"
        dragging = uid == self._drag_uid
        card_tag = f"card:{uid}"
        tx1, ty1, tx2, ty2 = T.key(c, x1, y1, x2, y2, kind=kind, down=dragging,
                                   bg=T.PLATE, depth=6, r=8, tags=(card_tag,),
                                   top_tags=(f"cardtop:{uid}",))
        fg = T.key_fg(kind)
        sub = T.MOD_TEXT if rendering else T.MUTED
        dim = T.MOD_DIM if rendering else T.DIM

        # 左侧状态灯条：渲染中＝橙，失败＝红
        if rendering or failed:
            stripe = T.ACC_TOP if rendering else T.ERR
            T.round_rect(c, tx1 + 3, ty1 + 5, tx1 + 7, ty2 - 5, 2, fill=stripe)

        if status in ("pending", "rendering"):
            c.tag_bind(card_tag, "<Enter>",
                       lambda e, u=uid: self._hover_card(u, True))
            c.tag_bind(card_tag, "<Leave>",
                       lambda e, u=uid: self._hover_card(u, False))

        # 第一行：删除图标 / 文件名 / 序号
        row1 = y1 + 20
        del_tag = f"del:{uid}"
        if uid not in self._bound:
            self._bound.add(uid)
            c.tag_bind(del_tag, "<Button-1>", lambda e, u=uid: self.on_delete(u))
            c.tag_bind(del_tag, "<Enter>",
                       lambda e: (c.configure(cursor="hand2"),
                                  c.itemconfigure(del_tag, fill=T.ERR)))
            c.tag_bind(del_tag, "<Leave>",
                       lambda e: (c.configure(cursor=""),
                                  c.itemconfigure(del_tag, fill=sub)))
        draw_icon(c, "trash", tx1 + 16, row1, sub, tags=(del_tag,))

        num = str(index + 1)
        chip_w = 20 if len(num) < 2 else 26
        chip_x2 = tx2 - 9
        chip_x1 = chip_x2 - chip_w
        chip_fill = T.ACC_BASE if rendering else T.KEY_BASE
        chip_fg = T.ACC_TEXT if rendering else T.KEY_TEXT
        T.round_rect(c, chip_x1, row1 - 8, chip_x2, row1 + 8, 4, fill=chip_fill)
        c.create_text((chip_x1 + chip_x2) / 2, row1, text=num, fill=chip_fg, font=T.F_CHIP)

        name_right = chip_x1 - 8
        if failed:
            c.create_text(name_right, row1, text="失败", anchor="e", fill=T.ERR,
                          font=T.F_CHIP)
            name_right -= 26

        c.create_text(tx1 + 34, row1,
                      text=T.ellipsis(self._f_name, t["name"], name_right - tx1 - 42),
                      anchor="w", fill=fg, font=T.F_BOLD)

        # 第二行：.blend 路径
        c.create_text(tx1 + 34, y1 + 44,
                      text=T.ellipsis(self._f_small, t["blend"], tx2 - tx1 - 46),
                      anchor="w", fill=dim, font=T.F_SMALL)

        # 第三行：输出位置（可点）
        out_tag = f"out:{uid}"
        out_key = f"{uid}:out"
        if out_key not in self._bound:
            self._bound.add(out_key)
            c.tag_bind(out_tag, "<Button-1>", lambda e, u=uid: self.on_change_output(u))
            c.tag_bind(out_tag, "<Enter>",
                       lambda e: (c.configure(cursor="hand2"),
                                  c.itemconfigure(out_tag, fill=T.ACC_TOP)))
            c.tag_bind(out_tag, "<Leave>",
                       lambda e: (c.configure(cursor=""),
                                  c.itemconfigure(out_tag, fill=sub)))
        draw_icon(c, "folder", tx1 + 18, y1 + 62, sub, s=0.95, tags=(out_tag,))
        c.create_text(tx1 + 34, y1 + 63,
                      text=T.ellipsis(self._f_small, t["out"], tx2 - tx1 - 46),
                      anchor="w", fill=sub, font=T.F_SMALL, tags=(out_tag,))

        # 渲染中的进度条（fill 段带 tag，进度变化时只改这一条线，不整表重绘）
        self._geo.pop(uid, None)
        if rendering:
            prog = max(0.0, min(1.0, t.get("progress", 0.0)))
            base_y = ty2 - 6
            prog_tag = f"prog:{uid}"
            xa, xb = tx1 + 10, tx2 - 10
            c.create_line(xa, base_y, xb, base_y, fill=T.MOD_BASE, width=3,
                          capstyle="round")
            c.create_line(xa, base_y, xa + (xb - xa) * prog, base_y, fill=T.ACC_TOP,
                          width=3, capstyle="round", tags=(prog_tag,),
                          state="hidden" if prog <= 0 else "normal")
            self._geo[uid] = (xa, xb, base_y)

    def update_progress(self, uid, progress):
        """只改进度条那一条线；返回 False 表示需要整表重绘。"""
        geo = self._geo.get(uid)
        if not geo:
            return False
        x_from, x_to, y = geo
        c = self.canvas
        tag = f"prog:{uid}"
        prog = max(0.0, min(1.0, progress))
        x_end = x_from + (x_to - x_from) * prog
        items = c.find_withtag(tag)
        if not items:
            return False
        if prog <= 0:
            c.itemconfigure(items[0], state="hidden")
            return True
        c.coords(items[0], x_from, y, x_end, y)
        c.itemconfigure(items[0], state="normal")
        return True

    def _hover_card(self, uid, on):
        t = self.find(uid)
        if not t or t.get("status") not in ("pending", "rendering"):
            return
        kind = "mod" if t.get("status") == "rendering" else "alpha"
        top = T.KEY_TOP if kind == "alpha" else T.MOD_TOP
        if on:
            top = T.mix(top, T.HOVER_TINT, 0.55 if kind == "alpha" else 0.14)
        self.canvas.itemconfigure(f"cardtop:{uid}", fill=top, outline=top)


# --------------------------------------------------------------------------
# 兼容层：与共用控件内核（skins/controls.py）保持同一套调用面
# --------------------------------------------------------------------------
def _compat_click(self, _e=None):
    """一键完成按下+抬起：勾选框/单选本来就是按下即切换。"""
    self._press(_e)
    self._down = False
    self._draw()


CheckBox._click = _compat_click
Radio._click = _compat_click
