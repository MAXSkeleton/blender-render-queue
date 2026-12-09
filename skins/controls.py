"""共享控件内核：两套皮肤只负责"长什么样"，交互与绘制都走这里。

约定
----
* 模块级 ``T`` 由 :func:`skins.load` 注入当前皮肤的 theme 模块。
* 皮肤差异全部收敛到 ``T.STYLE`` 字典（见两套 ``theme.py`` 末尾的 STYLE），
  这个文件里不出现 ``if skin == ...`` 之类的分支。
* 新增控件时先问：它是"长得不一样"还是"行为不一样"。行为一样就放这里，
  视觉差异写成 STYLE 里的一个键。
"""

import tkinter as tk

T = None  # 由 skins.load() 注入


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------
def _style(key, default=None):
    """取当前皮肤的样式值；主题没写就用默认值。"""
    return getattr(T, "STYLE", {}).get(key, default)


def _tok(name, default=None):
    """取主题里的颜色 token；两套皮肤的 token 集合不完全相同。"""
    return getattr(T, name, default)


def _font(size=9, weight="normal"):
    return T.font_obj(size, weight)


def _tint(color, other, k):
    return T.mix(color, other, k) if hasattr(T, "mix") else color


# ---------------------------------------------------------------------------
# 悬停提示
# ---------------------------------------------------------------------------
class Tooltip:
    """悬停 320ms 出提示；离开、按下、6 秒兜底都会收掉。"""

    def __init__(self, widget, text, delay=None):
        self.widget = widget
        self.text = text
        self.delay = delay if delay is not None else _style("tip_delay", 320)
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
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.attributes("-topmost", True)
        tip.configure(bg=T.BORDER)
        padx, pady = _style("tip_pad", (9, 6))
        lbl = tk.Label(tip, text=self.text, bg=getattr(T, "TIP_BG", T.HEADER),
                       fg=T.TEXT, font=T.F_SMALL, justify="left", padx=padx, pady=pady)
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


# ---------------------------------------------------------------------------
# 图标：一条绘制配方，笔画粗细由皮肤决定
# ---------------------------------------------------------------------------
def draw_icon(c, kind, cx, cy, color, s=1.0, tags=()):
    k = _style("stroke", 1.0) * s
    if kind == "plus":
        c.create_line(cx - 4.5 * s, cy, cx + 4.5 * s, cy, fill=color, width=1.5 * k,
                      capstyle="round", tags=tags)
        c.create_line(cx, cy - 4.5 * s, cx, cy + 4.5 * s, fill=color, width=1.5 * k,
                      capstyle="round", tags=tags)
    elif kind == "trash":
        c.create_line(cx - 5 * s, cy - 4 * s, cx + 5 * s, cy - 4 * s, fill=color,
                      width=1.4 * k, capstyle="round", tags=tags)
        c.create_line(cx - 2.5 * s, cy - 6.5 * s, cx + 2.5 * s, cy - 6.5 * s, fill=color,
                      width=1.4 * k, capstyle="round", tags=tags)
        p = T.rounded_points(cx - 4 * s, cy - 2.5 * s, cx + 4 * s, cy + 6 * s,
                             1.6 * s, steps=2)
        c.create_polygon(p, fill="", outline=color, width=1.3 * k, tags=tags)
        c.create_line(cx - 1.5 * s, cy, cx - 1.5 * s, cy + 3.5 * s, fill=color,
                      width=1.1 * k, tags=tags)
        c.create_line(cx + 1.5 * s, cy, cx + 1.5 * s, cy + 3.5 * s, fill=color,
                      width=1.1 * k, tags=tags)
    elif kind == "folder":
        c.create_line(cx - 6 * s, cy - 1 * s, cx - 6 * s, cy - 4 * s, cx - 2 * s, cy - 4 * s,
                      cx - 1 * s, cy - 2.5 * s, cx + 6 * s, cy - 2.5 * s, cx + 6 * s, cy + 4 * s,
                      cx - 6 * s, cy + 4 * s, cx - 6 * s, cy - 1 * s,
                      fill=color, width=1.3 * k, joinstyle="round", tags=tags)
    elif kind == "close":
        c.create_line(cx - 4 * s, cy - 4 * s, cx + 4 * s, cy + 4 * s, fill=color,
                      width=1.6 * k, capstyle="round", tags=tags)
        c.create_line(cx + 4 * s, cy - 4 * s, cx - 4 * s, cy + 4 * s, fill=color,
                      width=1.6 * k, capstyle="round", tags=tags)
    elif kind == "play":
        c.create_polygon(cx - 3.5 * s, cy - 5 * s, cx + 5 * s, cy, cx - 3.5 * s, cy + 5 * s,
                         fill=color, outline=color, joinstyle="round", tags=tags)
    elif kind == "stop":
        c.create_polygon(T.rounded_points(cx - 4.5 * s, cy - 4.5 * s, cx + 4.5 * s,
                                          cy + 4.5 * s, 1.2 * s, steps=2),
                         fill=color, outline=color, tags=tags)
    elif kind == "chevron":
        c.create_line(cx - 4 * s, cy - 2 * s, cx, cy + 2 * s, cx + 4 * s, cy - 2 * s,
                      fill=color, width=1.6 * k, capstyle="round", joinstyle="round",
                      tags=tags)
    elif kind == "chevron-left":
        c.create_line(cx + 2 * s, cy - 2.5 * s, cx - 1.5 * s, cy, cx + 2 * s, cy + 2.5 * s,
                      fill=color, width=1.6 * k, capstyle="round", joinstyle="round",
                      tags=tags)
    elif kind == "chevron-right":
        c.create_line(cx - 2 * s, cy - 2.5 * s, cx + 1.5 * s, cy, cx - 2 * s, cy + 2.5 * s,
                      fill=color, width=1.6 * k, capstyle="round", joinstyle="round",
                      tags=tags)
    elif kind == "check":
        c.create_line(cx - 4.5 * s, cy, cx - 1 * s, cy + 3.5 * s, cx + 4.5 * s, cy - 4 * s,
                      fill=color, width=1.8 * k, capstyle="round", joinstyle="round",
                      tags=tags)
    elif kind == "refresh":
        c.create_arc(cx - 4.5 * s, cy - 4.5 * s, cx + 4.5 * s, cy + 4.5 * s, start=40,
                     extent=280, style="arc", outline=color, width=1.4 * k, tags=tags)
        c.create_line(cx + 3.6 * s, cy - 3.2 * s, cx + 5.2 * s, cy - 0.4 * s, tags=tags,
                      fill=color, width=1.4 * k, capstyle="round")
        c.create_line(cx + 5.2 * s, cy - 0.4 * s, cx + 2.4 * s, cy - 0.9 * s, tags=tags,
                      fill=color, width=1.4 * k, capstyle="round")


# ---------------------------------------------------------------------------
# 图标按钮
# ---------------------------------------------------------------------------
class IconButton(tk.Canvas):
    """只有图标的小按钮（plus / trash / folder / close / refresh / chevron…）。"""

    def __init__(self, master, icon, command=None, size=None,
                 color=T.MUTED if T else None, hover=T.TEXT if T else None,
                 bg=T.PANEL if T else None, tip=None):
        bg = bg or T.PANEL
        color = color or T.MUTED
        hover = hover or T.TEXT
        size = size or _style("iconbtn_size", (26, 22))
        super().__init__(master, width=size[0], height=size[1], bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.icon = icon
        self.command = command
        self.color = color
        self.hover_color = hover
        self._bg = bg
        self._hovering = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self._draw()
        if tip:
            Tooltip(self, tip)

    def _draw(self):
        self.delete("all")
        w, h = int(self["width"]), int(self["height"])
        c = self.color if not self._hovering else self.hover_color
        draw_icon(self, self.icon, w / 2, h / 2, c, s=_style("iconbtn_scale", 1.0))

    def _enter(self, _e):
        self._hovering = True
        self._draw()

    def _leave(self, _e):
        self._hovering = False
        self._draw()

    def _click(self, _e):
        if self.command:
            self.command()


# ---------------------------------------------------------------------------
# 文字按钮（可带图标）
# ---------------------------------------------------------------------------
class TextButton(tk.Canvas):
    def __init__(self, master, text, command=None, icon=None, primary=False,
                 width=None, height=None, bg=None, tip=None):
        bg = bg or T.PANEL
        height = height or _style("btn_h", 24)
        self._font = _font(9, "bold" if (primary and _style("btn_bold_primary"))
                           else "normal")
        icon_w = _style("btn_icon_w", 16) if icon else 0
        w = width or (self._font.measure(text) + icon_w + _style("btn_pad", 22))
        super().__init__(master, width=w, height=height, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.text = text
        self.icon = icon
        self.primary = primary
        self.command = command
        self.enabled = True
        self._bg = bg
        self._hover = False
        self.bind("<Enter>", lambda e: self._draw(True))
        self.bind("<Leave>", lambda e: self._draw(False))
        self.bind("<Button-1>", lambda e: self.command and self.enabled and self.command())
        self._draw()
        if tip:
            Tooltip(self, tip)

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

    def _colors(self, hover):
        if not self.enabled:
            return (_style("btn_disabled_fill", _tok("FIELD_DISABLED")),
                    _style("btn_disabled_border"), T.DIM)
        if self.primary:
            fill = T.ACCENT_HOVER if hover else T.ACCENT
            return fill, (fill if _style("btn_primary_border") else None), \
                _style("btn_primary_fg", _tok("ACCENT_TEXT"))
        base = _style("btn_fill")
        if base:                      # 有固定底色的皮肤（带描边）
            fill = _style("btn_fill_hover", base) if hover else base
            return fill, _style("btn_border"), _style("btn_fg", T.TEXT)
        return (_tok("FIELD_HOVER") if hover else _tok("FIELD")), None, T.TEXT

    def _draw(self, hover=False):
        self.delete("all")
        w, h = int(self["width"]), int(self["height"])
        hover = hover and self.enabled
        fill, border, fg = self._colors(hover)
        radius = _style("btn_radius", 4)
        if border:
            T.round_rect(self, 0.5, 0.5, w - 0.5, h - 0.5, radius, fill=fill,
                         outline=border, width=1)
        else:
            T.round_rect(self, 0, 0, w, h, radius, fill=fill)
        if self.icon:
            cx = _style("btn_icon_cx", 13)
            draw_icon(self, self.icon, cx, h / 2, fg, s=_style("btn_icon_scale", 1.0))
            self.create_text(cx + _style("btn_icon_gap", 12), h / 2, text=self.text,
                             anchor="w", fill=fg, font=self._font)
        else:
            self.create_text(w / 2, h / 2, text=self.text, anchor="center",
                             fill=fg, font=self._font)


# ---------------------------------------------------------------------------
# 勾选框
# ---------------------------------------------------------------------------
class CheckBox(tk.Canvas):
    def __init__(self, master, text, value=False, command=None, bg=None):
        bg = bg or T.PANEL
        self._font = _font(9)
        h = _style("check_h", 20)
        w = _style("check_w", 24) + self._font.measure(text)
        super().__init__(master, width=w, height=h, bg=bg, highlightthickness=0,
                         bd=0, cursor="hand2")
        self.text = text
        self.value = bool(value)
        self.command = command
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw(hover=False))
        self._draw()

    def _draw(self, hover=False):
        self.delete("all")
        x, y = _style("check_left", 1), _style("check_top", 3)
        s = _style("check_box", 14)
        if self.value:
            fill = _style("check_on_fill", _tok("ON"))
            border = _style("check_on_border")
            mark = _style("check_mark", _tok("ON_MARK"))
        else:
            fill = _tok("FIELD_HOVER") if hover else _style("check_off_fill", _tok("FIELD"))
            border = _style("check_off_border")
            mark = None
        T.round_rect(self, x, y, x + s, y + s, _style("check_radius", 3),
                     fill=fill, outline=border, width=1)
        if self.value:
            self.create_line(x + 3.3, y + 7.2, x + 6.1, y + 10.2, x + 10.8, y + 4.2,
                             fill=mark, width=_style("check_mark_w", 1.9),
                             capstyle="round", joinstyle="round")
        self.create_text(x + s + _style("check_pad", 7), _style("check_h", 20) / 2,
                         text=self.text, anchor="w",
                         fill=T.TEXT if self.value else T.MUTED, font=T.F_BODY)

    def _click(self, _e):
        self.value = not self.value
        self._draw()
        if self.command:
            self.command(self.value)


# ---------------------------------------------------------------------------
# 单选（成组用 menu.RadioGroup）
# ---------------------------------------------------------------------------
class Radio(tk.Canvas):
    def __init__(self, master, text, group, value, command=None, bg=None):
        bg = bg or T.PANEL
        self._font = _font(9)
        h = _style("radio_h", 20)
        w = _style("radio_w", 24) + self._font.measure(text)
        super().__init__(master, width=w, height=h, bg=bg, highlightthickness=0,
                         bd=0, cursor="hand2")
        self.text = text
        self.group = group
        self.value = value
        self.command = command
        self.enabled = True
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw(hover=False))
        self._draw()

    def _draw(self, hover=False):
        self.delete("all")
        cx = _style("radio_left", 1) + _style("radio_r", 7)
        cy = _style("radio_h", 20) / 2
        r = _style("radio_r", 7)
        on = self.group.value == self.value
        if _style("radio_style") == "outline":
            color = T.ACCENT if on else (T.MUTED if self.enabled else T.DIM)
            border = color if (on or hover) else T.BORDER
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=T.BG,
                             outline=border, width=1.2)
            if on:
                self.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=color, outline=color)
            fg = T.TEXT if (on and self.enabled) else (T.MUTED if self.enabled else T.DIM)
        else:
            if not self.enabled:
                fill, mark, fg = _tok("WELL_DISABLED"), None, T.DIM
            elif on:
                fill, mark, fg = _tok("ON"), _tok("ON_MARK"), T.TEXT
            else:
                fill, mark, fg = (_tok("FIELD_HOVER") if hover else _tok("FIELD")), None, T.MUTED
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill, outline=fill)
            if mark:
                self.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=mark, outline=mark)
        self.create_text(cx + r + _style("radio_pad", 7), cy, text=self.text,
                         anchor="w", fill=fg, font=T.F_BODY)

    def set_enabled(self, flag):
        self.enabled = flag
        self.configure(cursor="hand2" if flag else "arrow")
        self._draw()

    def _click(self, _e):
        if not self.enabled:
            return
        self.group.set(self.value)


# ---------------------------------------------------------------------------
# 折叠框（Blender 面板头 / 扁平标题条两种画法，行为一致）
# ---------------------------------------------------------------------------
class Section(tk.Frame):
    def __init__(self, master, title, opened=False, on_toggle=None):
        detail = _style("sec_detail", False)
        super().__init__(master, bg=_style("sec_bg", T.BG))
        self.title = title
        self.opened = opened
        self.on_toggle = on_toggle
        self._hover = False
        self._detail = detail

        h = _style("sec_header_h", 30)
        self.header = tk.Canvas(self, height=h, bg=_style("sec_header_bg", T.HEADER),
                                highlightthickness=0, bd=0, cursor="hand2")
        self.header.pack(fill="x")
        self.header.bind("<Configure>", lambda e: self._draw_header())
        self.header.bind("<Button-1>", lambda e: self.toggle())
        self.header.bind("<Enter>", self._enter)
        self.header.bind("<Leave>", self._leave)

        self.body_outer = tk.Frame(self, bg=T.PANEL)
        self.body = tk.Frame(self.body_outer, bg=T.PANEL)
        padx, pady = _style("sec_body_pad", (10, (8, 10)))
        self.body.pack(fill="both", expand=True, padx=padx, pady=pady)

        # Blender 面板下方那条细脚（让面板看起来贴着上一块）
        self.footer = None
        if _style("sec_footer", 0):
            self.footer = tk.Canvas(self, height=_style("sec_footer", 0),
                                    bg=_style("sec_bg", T.BG),
                                    highlightthickness=0, bd=0)
            self.footer.bind("<Configure>", lambda e: self._draw_footer())

        if opened:
            self._pack_open()
        self._draw_header()

    def _pack_open(self):
        self.body_outer.pack(fill="x")
        if self.footer is not None:
            self.footer.pack(fill="x")

    def _pack_close(self):
        self.body_outer.pack_forget()
        if self.footer is not None:
            self.footer.pack_forget()

    def _enter(self, _e):
        self._hover = True
        if _style("sec_hover_fill"):
            self.header.configure(bg=T.HEADER_HOVER)
        self._draw_header()

    def _leave(self, _e):
        self._hover = False
        if _style("sec_hover_fill"):
            self.header.configure(bg=_style("sec_header_bg", T.HEADER))
        self._draw_header()

    def toggle(self):
        self.opened = not self.opened
        if self.opened:
            self._pack_open()
        else:
            self._pack_close()
        self._draw_header()
        if self.on_toggle:
            self.on_toggle(self.opened)

    def _draw_header(self):
        c = self.header
        c.delete("all")
        w = c.winfo_width() or 400
        h = _style("sec_header_h", 30)
        if _style("sec_flat"):
            if self._detail:
                c.create_line(0, h - 1, w, h - 1, fill=T.BORDER_SOFT)
            x, y = 13, h / 2
            if self.opened:
                c.create_polygon(x - 4, y - 2, x + 4, y - 2, x, y + 3,
                                 fill=T.TEXT, outline=T.TEXT)
            else:
                c.create_polygon(x, y - 4, x, y + 4, x + 4, y,
                                 fill=T.MUTED, outline=T.MUTED)
            c.create_text(26, y, text=self.title, anchor="w",
                          fill=T.TEXT if (self.opened or not self._detail) else T.MUTED,
                          font=T.F_TITLE)
            return
        fill = T.PANEL_HOVER if self._hover else T.PANEL
        corners = "tl tr" if self.opened else "tl tr br bl"
        T.round_rect(c, 0, 0, w, h, 4, fill=fill, corners=corners)
        y = h / 2
        T.chevron(c, 13, y, "down" if self.opened else "right", T.TEXT,
                  size=3.6, width=1.4)
        c.create_text(25, y, text=self.title, anchor="w", fill=T.TEXT, font=T.F_TITLE)
        if _style("sec_grip"):
            for i in range(3):
                for j in range(2):
                    gx = w - 21 + i * 4
                    gy = y - 2 + j * 4
                    c.create_rectangle(gx, gy, gx + 1, gy + 1, fill=T.DIM, outline="")

    def _draw_footer(self):
        c = self.footer
        if c is None:
            return
        c.delete("all")
        w = c.winfo_width() or 400
        T.round_rect(c, 0, 0, w, _style("sec_footer", 0), 4, fill=T.PANEL,
                     corners="bl br")


# ---------------------------------------------------------------------------
# 数字步进器：两种画法共用一套取值/夹紧/编辑逻辑
#   inline —— 一个框，左右箭头常驻（Blender 数字字段）
#   triple —— [−][输入][+]，输入框可直接打字（原生）
# ---------------------------------------------------------------------------
class Stepper(tk.Frame):
    H = 22

    def __init__(self, master, value, minimum, maximum, step=1, suffix="",
                 command=None, width=None, bg=None):
        bg = bg or T.PANEL
        super().__init__(master, bg=bg)
        self.min = minimum
        self.max = maximum
        self.step = step
        self.suffix = suffix
        self.command = command
        self.enabled = True
        self._value = int(value)
        self._hover = False
        self._side = None
        self._editor = None
        self._mode = _style("step_mode", "inline")
        self.width = width or _style("step_w", 58)
        self._font = _font(9)
        if self._mode == "triple":
            self._build_triple(bg)
        else:
            self._build_inline(bg)

    # -- 构建 ---------------------------------------------------------
    def _build_inline(self, bg):
        self.canvas = tk.Canvas(self, width=self.width, height=self.H, bg=bg,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.bind("<Enter>", lambda e: self._set_hover(True))
        self.canvas.bind("<Leave>", lambda e: self._set_hover(False))
        self.canvas.bind("<Motion>", self._motion)
        self.canvas.bind("<Button-1>", self._click)
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Button-4>", lambda e: self._step(1))
        self.canvas.bind("<Button-5>", lambda e: self._step(-1))
        self._draw()

    def _build_triple(self, bg):
        self._bg = bg
        self.minus = self._px_button("minus", lambda: self.set(self._value - self.step))
        self._px = {"minus": self.minus, "plus": None}
        self.minus.pack(side="left")
        self.entry = tk.Entry(self, width=4, justify="center", bg=T.BG, fg=T.TEXT,
                              insertbackground=T.TEXT, relief="flat", font=T.F_BODY,
                              highlightthickness=1, highlightbackground=T.BORDER,
                              highlightcolor=T.ACCENT, disabledbackground=T.BG,
                              disabledforeground=T.DIM)
        self.entry.pack(side="left", padx=2, ipady=2)
        self.entry.bind("<Return>", lambda e: self._commit())
        self.entry.bind("<FocusOut>", lambda e: self._commit())
        self.entry.bind("<MouseWheel>", lambda e: self.set(
            self._value + (self.step if e.delta > 0 else -self.step)))
        self.plus = self._px_button("plus", lambda: self.set(self._value + self.step))
        self._px["plus"] = self.plus
        self.plus.pack(side="left")
        self.entry.insert(0, str(self._value))

    def _px_button(self, kind, cb):
        c = tk.Canvas(self, width=20, height=22, bg=T.BG, highlightthickness=1,
                      highlightbackground=T.BORDER, bd=0, cursor="hand2")
        self._paint_px(c, kind, T.TEXT)
        c.bind("<Button-1>", lambda e: cb() if self.enabled else None)
        c.bind("<Enter>", lambda e: c.configure(
            bg=T.CARD_HOVER if self.enabled else _style("step_disabled_bg", "#202020")))
        c.bind("<Leave>", lambda e: c.configure(
            bg=T.BG if self.enabled else _style("step_disabled_bg", "#202020")))
        return c

    @staticmethod
    def _paint_px(c, kind, color):
        c.delete("all")
        c.create_line(5, 11, 15, 11, fill=color, width=1.5, capstyle="round")
        if kind == "plus":
            c.create_line(10, 6, 10, 16, fill=color, width=1.5, capstyle="round")

    # -- 绘制（inline）------------------------------------------------
    def _draw(self):
        if self._mode == "triple":
            return
        c = self.canvas
        c.delete("all")
        w, h = int(c["width"]), self.H
        if not self.enabled:
            fill, fg = _tok("FIELD_DISABLED", _tok("FIELD", T.CARD)), T.DIM
        else:
            fill = _tok("FIELD_HOVER", T.BG) if self._hover else _tok("FIELD", T.CARD)
            fg = T.TEXT
        T.round_rect(c, 0, 0, w, h, 4, fill=fill)
        c.create_text(w / 2, h / 2, text=f"{self._value}{self.suffix}", fill=fg,
                      font=self._font)
        if self.enabled:
            left = T.TEXT if self._side == "left" else T.MUTED
            right = T.TEXT if self._side == "right" else T.MUTED
            T.chevron(c, 9, h / 2, "left", left, size=3.0, width=1.4)
            T.chevron(c, w - 9, h / 2, "right", right, size=3.0, width=1.4)
            c.configure(cursor="xterm" if self._side is None else "hand2")
        else:
            c.configure(cursor="arrow")

    def _set_hover(self, flag):
        self._hover = flag
        if not flag:
            self._side = None
        self._draw()

    def _motion(self, event):
        if self._editor or self._mode == "triple":
            return
        w = int(self.canvas["width"])
        if event.x <= _style("step_edge", 18):
            side = "left"
        elif event.x >= w - _style("step_edge", 18):
            side = "right"
        else:
            side = None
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

    def _click(self, event):
        if not self.enabled or self._editor:
            return
        w = int(self.canvas["width"])
        if event.x <= _style("step_edge", 18):
            self._step(-1)
        elif event.x >= w - _style("step_edge", 18):
            self._step(1)
        else:
            self._edit()

    def _edit(self):
        if self._editor:
            return
        w = int(self.canvas["width"])
        e = tk.Entry(self.canvas, justify="center", bg=_tok("FIELD", T.CARD), fg=T.TEXT,
                     insertbackground=T.TEXT, relief="flat", font=T.F_BODY,
                     highlightthickness=0, bd=0)
        e.insert(0, str(self._value))
        e.place(x=2, y=2, width=w - 4, height=self.H - 4)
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
        if self._mode == "triple":
            txt = self.entry.get().strip()
        else:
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
        if self._mode == "triple":
            self.entry.delete(0, "end")
            self.entry.insert(0, str(self._value))
        else:
            self._draw()
        if self.command:
            self.command(self._value)

    def set_enabled(self, flag):
        self.enabled = bool(flag)
        if self._mode == "triple":
            dis_bg = _style("step_disabled_bg", "#202020")
            self.entry.configure(state="normal" if flag else "disabled",
                                 bg=T.BG if flag else dis_bg)
            self.entry.configure(highlightbackground=T.BORDER if flag else "#2a2a2a")
            for kind, c in self._px.items():
                if c is None:
                    continue
                c.configure(cursor="hand2" if flag else "arrow",
                            bg=T.BG if flag else dis_bg,
                            highlightbackground=T.BORDER if flag else "#2a2a2a")
                self._paint_px(c, kind, T.TEXT if flag else T.DIM)
        else:
            if not self.enabled:
                self._close_editor()
            self._draw()

    def set_max(self, maximum):
        self.max = max(self.min, maximum)
        if self._value > self.max:
            self.set(self.max)


# ---------------------------------------------------------------------------
# 任务队列（平涂条目 / 描边卡片两种画法；拖拽排序、就地进度刷新共用）
# ---------------------------------------------------------------------------
class QueueView(tk.Frame):
    CARD_H = 88

    def __init__(self, master, on_delete, on_change_output, on_start=None,
                 on_reorder=None):
        super().__init__(master, bg=T.PANEL)
        self.GAP = _style("qv_gap", 6)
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

        self.canvas = tk.Canvas(self, bg=T.PANEL, highlightthickness=0, bd=0,
                                height=int(self.CARD_H * 2.5 + self.GAP * 2))
        self.canvas.pack(side="left", fill="x")
        self.bar = tk.Canvas(self, width=6, bg=T.PANEL, highlightthickness=0, bd=0)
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
        T.round_rect(self.bar, 1, top, w - 1, top + th, 3,
                     fill=_style("qv_thumb", _tok("FIELD", T.CARD)))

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
        y = self.canvas.canvasy(y_view)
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
        for item in self.canvas.find_overlapping(event.x, event.y,
                                                 event.x, event.y):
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
        y = 0
        for i, t in enumerate(self.tasks):
            self._draw_card(i, t, y, w)
            y += self.CARD_H + self.GAP
        if not self.tasks:
            c.create_text(w / 2, 96, text="队列为空 · 点击「添加任务」选择 .blend",
                          fill=T.DIM, font=T.F_BODY)
        total_h = max(y - self.GAP, 1)
        c.configure(scrollregion=(0, 0, w, total_h))
        view = c.winfo_height() or 1
        if total_h <= view:
            c.yview_moveto(0)
        self._draw_thumb()

    def _draw_card(self, index, t, y, w):
        c = self.canvas
        pad_l, pad_r = _style("qv_pad", (0, 10))
        x1, x2 = pad_l, w - pad_r
        y1, y2 = y, y + self.CARD_H
        uid = t["uid"]
        status = t.get("status", "pending")
        rendering = status == "rendering"
        failed = status == "failed"

        fill = _tok("CARD_ACTIVE", T.CARD) if rendering else T.CARD
        border = None
        if _style("qv_border"):
            border = T.BORDER
            if rendering:
                border = _tok("ACCENT_DIM", T.ACCENT)
            elif failed:
                border = T.ERR
        if uid == self._drag_uid:
            fill = T.mix(fill, T.ORANGE, _style("qv_drag_tint", 0.18))
            if _style("qv_border"):
                border = T.ORANGE
        card_tag = f"card:{uid}"
        radius = _style("qv_radius", 4)
        if border:
            T.round_rect(c, x1, y1, x2, y2, radius, fill=fill, outline=border,
                         width=1, tags=(card_tag,))
        else:
            T.round_rect(c, x1, y1, x2, y2, radius, fill=fill, tags=(card_tag,))

        # 左侧状态色条（只有原版皮肤有）
        if _style("qv_stripe") and (rendering or failed):
            stripe = T.ORANGE if rendering else T.ERR
            T.round_rect(c, x1, y1, x1 + 4, y2, radius, fill=stripe,
                         corners="tl bl")

        if status in ("pending", "rendering"):
            c.tag_bind(card_tag, "<Enter>",
                       lambda e, u=uid: self._hover_card(u, True))
            c.tag_bind(card_tag, "<Leave>",
                       lambda e, u=uid: self._hover_card(u, False))

        # 第一行：删除图标 / 文件名 / 序号
        row1 = y1 + 20
        del_tag = f"del:{uid}"
        del_idle = _style("qv_del", _tok("CARD_MUTED", T.MUTED))
        if uid not in self._bound:
            self._bound.add(uid)
            c.tag_bind(del_tag, "<Button-1>", lambda e, u=uid: self.on_delete(u))
            c.tag_bind(del_tag, "<Enter>", lambda e: (c.configure(cursor="hand2"),
                                                      c.itemconfigure(del_tag, fill=T.ERR)))
            c.tag_bind(del_tag, "<Leave>", lambda e: (c.configure(cursor=""),
                                                      c.itemconfigure(del_tag, fill=del_idle)))
        draw_icon(c, "trash", 20, row1, del_idle, tags=(del_tag,))

        # 序号（右对齐的小标签）
        num = str(index + 1)
        chip_w = 20 if len(num) < 2 else 26
        chip_x2 = x2 - 10
        chip_x1 = chip_x2 - chip_w
        if _style("qv_chip_style") == "solid":
            chip_fill = (_tok("ACCENT_DIM", T.ACCENT) if rendering
                         else _tok("BORDER_SOFT", T.BORDER))
            chip_fg = T.ACCENT if rendering else T.MUTED
        else:
            chip_fill = T.mix(fill, "#000000", 0.22)
            chip_fg = T.ORANGE if rendering else _tok("CARD_MUTED", T.MUTED)
        T.round_rect(c, chip_x1, row1 - 8, chip_x2, row1 + 8, 3, fill=chip_fill,
                     outline=chip_fill if _style("qv_chip_style") == "solid" else None)
        c.create_text((chip_x1 + chip_x2) / 2, row1, text=num, fill=chip_fg,
                      font=T.F_CHIP)

        # 失败标记放在序号左边，序号始终保留
        name_right = chip_x1 - 8
        if failed:
            c.create_text(name_right, row1, text="失败", anchor="e", fill=T.ERR,
                          font=T.F_CHIP)
            name_right -= 26

        # 文件名
        max_w = name_right - 42 - 8
        c.create_text(42, row1, text=T.ellipsis(self._f_name, t["name"], max_w),
                      anchor="w", fill=_style("qv_text", T.TEXT), font=T.F_BOLD)

        # 第二行：.blend 路径
        c.create_text(42, y1 + 44,
                      text=T.ellipsis(self._f_small, t["blend"], x2 - 52),
                      anchor="w", fill=_style("qv_path", T.DIM), font=T.F_SMALL)

        # 第三行：输出位置（可点）
        out_tag = f"out:{uid}"
        out_key = f"{uid}:out"
        out_idle = _style("qv_out", T.MUTED)
        if out_key not in self._bound:
            self._bound.add(out_key)
            c.tag_bind(out_tag, "<Button-1>", lambda e, u=uid: self.on_change_output(u))
            c.tag_bind(out_tag, "<Enter>", lambda e: (
                c.configure(cursor="hand2"),
                c.itemconfigure(out_tag, fill=_style("qv_out_hover", T.ACCENT))))
            c.tag_bind(out_tag, "<Leave>", lambda e: (c.configure(cursor=""),
                                                      c.itemconfigure(out_tag, fill=out_idle)))
        draw_icon(c, "folder", 24, y1 + 62, out_idle, s=0.95, tags=(out_tag,))
        c.create_text(42, y1 + 63,
                      text=T.ellipsis(self._f_small, t["out"], x2 - 52),
                      anchor="w", fill=out_idle, font=T.F_SMALL, tags=(out_tag,))

        # 渲染中的细进度条（fill 段带 tag，进度变化时只改这一条线，不整表重绘）
        self._geo.pop(uid, None)
        if rendering:
            prog = max(0.0, min(1.0, t.get("progress", 0.0)))
            base_y = y2 - 5
            inset = _style("qv_prog_inset", 12)
            px1, px2 = x1 + inset, x2 - inset
            prog_tag = f"prog:{uid}"
            track = (_tok("BORDER_SOFT", T.BORDER) if _style("qv_prog_style") == "solid"
                     else T.mix(fill, "#000000", 0.3))
            c.create_line(px1, base_y, px2, base_y, fill=track, width=2,
                          capstyle="round")
            c.create_line(px1, base_y, px1 + (px2 - px1) * prog, base_y,
                          fill=_style("qv_prog", T.ORANGE), width=2,
                          capstyle="round", tags=(prog_tag,),
                          state="hidden" if prog <= 0 else "normal")
            self._geo[uid] = (px1, px2, base_y)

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
        tag = f"card:{uid}"
        base = _tok("CARD_ACTIVE", T.CARD) if t.get("status") == "rendering" else T.CARD
        self.canvas.itemconfigure(
            tag, fill=T.mix(base, "#ffffff", _style("qv_hover_tint", 0.06)) if on else base)
