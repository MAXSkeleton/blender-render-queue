"""两套外观共用、只靠主题 token 区分外观的控件。

这里放的是「结构完全一样、只有配色不同」的控件：下拉菜单和单选组。
皮肤包里只保留各自在画法上真正不同的控件（折叠框、卡片、步进框等）。
"""
import tkinter as tk

T = None        # 由 skins.load() 在切换外观时注入当前 theme 模块


class RadioGroup:
    def __init__(self, value):
        self.value = value
        self.members = []
        self.on_change = None

    def add(self, radio):
        self.members.append(radio)
        return radio

    def set(self, value):
        self.value = value
        for r in self.members:
            r._draw()
        if self.on_change:
            self.on_change(value)


# --------------------------------------------------------------------------
# 下拉框：选 Blender 用（点开是自动扫描出来的候选列表，不是输入框）
# --------------------------------------------------------------------------
class Dropdown(tk.Canvas):
    """显示当前选中的 Blender，点开弹出候选列表。

    item = {"label": "Blender 5.0.1", "sub": "桌面快捷方式", "path": "E:\\...\\blender.exe"}
      label —— 主行（版本号）
      sub   —— 右侧小字（来源）
      path  —— 次行灰字（安装路径）
    on_open   —— 每次点开前调用（app 里在这里重新扫描本机）
    on_select —— 选中一项后调用，参数是该 item
    """

    ROW_H = 38
    PAD = 10
    POP_BG = None  # 由 T.MENU_* 提供

    def __init__(self, master, placeholder="未选择", on_select=None, on_open=None,
                 height=44, bg=None):
        bg = bg or T.PANEL
        super().__init__(master, height=height, bg=bg, highlightthickness=0, bd=0,
                         cursor="hand2")
        self._f_main = T.font_obj(9)
        self._f_row = T.font_obj(9)
        self._f_sub = T.font_obj(8)
        self._items = []
        self._index = -1
        self._note = ""
        self._placeholder = placeholder
        self.on_select = on_select
        self.on_open = on_open
        self._hover = False
        self._popup = None
        self._pop_canvas = None
        self._pop_scroll = 0
        self._hover_row = -1
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self._draw()

    # ---------------- 对外 ----------------
    def set_items(self, items, keep=True):
        """换一批候选项；keep=True 时尽量保留当前选中项。"""
        cur = self.current()
        self._items = list(items)
        self._index = -1
        if keep and cur:
            for i, item in enumerate(self._items):
                if item.get("path") and item["path"] == cur.get("path"):
                    self._index = i
                    break
        self._note = "" if self._items else "没有找到 Blender，点右侧刷新重试"
        self._draw()
        if self._popup:
            self._draw_pop()

    def set_selected_path(self, path):
        self._index = -1
        for i, item in enumerate(self._items):
            if item.get("path") == path:
                self._index = i
                break
        self._draw()

    def set_preview(self, label, path="", note=""):
        """没扫描也能先显示当前值（比如启动时直接读配置）。"""
        if self._items:
            return
        self._note = note
        self._preview = {"label": label, "path": path}
        self._draw()

    def current(self):
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return getattr(self, "_preview", None)

    def close(self):
        if self._popup is None:
            return
        try:
            self._popup.grab_release()
        except Exception:
            pass
        try:
            self._popup.destroy()
        except Exception:
            pass
        self._popup = None
        self._pop_canvas = None
        self._hover_row = -1

    # ---------------- 画本体 ----------------
    def _enter(self, _e):
        self._hover = True
        self._draw()

    def _leave(self, _e):
        self._hover = False
        self._draw()

    def _draw(self):
        self.delete("all")
        # 还没布好局时 winfo_width() 是 1，按一个够用的宽度先画，等 <Configure> 再重画
        w = self.winfo_width()
        w = w if w > 40 else 320
        h = int(self["height"])
        edge = T.mix(T.MENU_EDGE, T.ACCENT, 0.55) if self._hover else T.MENU_EDGE
        T.round_rect(self, 1, 1, w - 2, h - 2, 4,
                     fill=T.mix(T.MENU_BG, "#ffffff", 0.04) if self._hover else T.MENU_BG,
                     outline=edge)
        item = self.current()
        main = (item or {}).get("label") or self._note or self._placeholder
        sub = (item or {}).get("path", "")
        self.create_text(self.PAD, h / 2 - (7 if sub else 0),
                         text=T.ellipsis(self._f_main, main, w - 38), anchor="w",
                         fill=T.TEXT if item else T.DIM, font=self._f_main)
        if sub:
            self.create_text(self.PAD, h / 2 + 9, text=T.ellipsis(self._f_sub, sub, w - 38),
                             anchor="w", fill=T.DIM, font=self._f_sub)
        cx, cy = w - 13, h / 2
        self.create_line(cx - 4, cy - 2, cx, cy + 2, cx + 4, cy - 2, fill=T.MUTED,
                         width=1.6, capstyle="round", joinstyle="round")

    # ---------------- 弹出层 ----------------
    def _click(self, _e=None):
        if self._popup:
            self.close()
            return
        if self.on_open:
            try:
                self.on_open()
            except Exception:
                pass
        self.open()

    def open(self):
        if self._popup:
            return
        w = max(self.winfo_width(), 250)
        rows = len(self._items)
        h = min(rows, 8) * self.ROW_H + 8 if rows else 44
        top = tk.Toplevel(self)
        top.wm_overrideredirect(True)
        top.attributes("-topmost", True)
        px, py = self.winfo_rootx(), self.winfo_rooty()
        below = py + self.winfo_height() + 2
        if below + h > self.winfo_screenheight() - 8:
            below = max(4, py - h - 2)      # 下面放不下就翻到上方
        top.geometry(f"{w}x{h}+{px}+{below}")
        top.configure(bg=T.MENU_EDGE)
        c = tk.Canvas(top, bg=T.MENU_BG, highlightthickness=0, bd=0)
        c.pack(fill="both", expand=True, padx=1, pady=1)
        self._popup, self._pop_canvas = top, c
        self._pop_scroll = 0
        self._hover_row = -1
        c.bind("<Button-1>", self._pop_click)
        c.bind("<Motion>", self._pop_motion)
        c.bind("<MouseWheel>", self._pop_wheel)
        # 弹出层刚建出来时 Canvas 还是 1px，等它真正有了尺寸再画一遍
        c.bind("<Configure>", lambda _e: self._draw_pop())
        top.bind("<Escape>", lambda _e: self.close())
        self._draw_pop()
        c.after_idle(self._draw_pop)
        top.grab_set()
        top.focus_force()

    def _row_at(self, y):
        return self._pop_scroll + int(y // self.ROW_H)

    def _pop_motion(self, e):
        row = self._row_at(e.y)
        row = row if 0 <= row < len(self._items) else -1
        if row != self._hover_row:
            self._hover_row = row
            self._draw_pop()

    def _pop_wheel(self, e):
        rows = len(self._items)
        if rows <= 8:
            return
        step = -1 if e.delta > 0 else 1
        self._pop_scroll = max(0, min(rows - 8, self._pop_scroll + step))
        self._draw_pop()

    def _pop_click(self, e):
        c = self._pop_canvas
        if c is None:
            return
        inside = 0 <= e.x <= c.winfo_width() and 0 <= e.y <= c.winfo_height()
        row = self._row_at(e.y)
        if not inside or not (0 <= row < len(self._items)):
            self.close()
            return
        self._index = row
        item = self._items[row]
        self.close()
        self._draw()
        if self.on_select:
            self.on_select(item)

    def _draw_pop(self):
        c = self._pop_canvas
        if c is None:
            return
        c.delete("all")
        w = c.winfo_width()
        w = w if w > 40 else 320
        if not self._items:
            c.create_text(w / 2, 22, text=self._note or "没有可选项",
                          fill=T.DIM, font=self._f_sub)
            return
        for i, item in enumerate(self._items):
            y = i * self.ROW_H + 4 - self._pop_scroll * self.ROW_H
            if y + self.ROW_H < 0 or y > c.winfo_height() + self.ROW_H:
                continue
            sel = i == self._index
            hov = i == self._hover_row
            if sel:
                fill = T.mix(T.MENU_BG, T.ACCENT, T.MENU_SEL_MIX)
            elif hov:
                fill = T.MENU_HOVER
            else:
                fill = ""
            if fill:
                T.round_rect(c, 4, y + 1, w - 4, y + self.ROW_H - 3, 3,
                             fill=fill, outline="")
            c.create_text(self.PAD, y + 13,
                          text=T.ellipsis(self._f_row, item.get("label", ""), w - 84),
                          anchor="w", fill=T.TEXT, font=self._f_row)
            if item.get("path"):
                c.create_text(self.PAD, y + 27,
                              text=T.ellipsis(self._f_sub, item["path"], w - 34),
                              anchor="w", fill=T.MUTED if sel else T.DIM,
                              font=self._f_sub)
            if item.get("sub"):
                c.create_text(w - 26, y + 13, text=item["sub"], anchor="e",
                              fill=T.MUTED, font=self._f_sub)
            if sel:
                cx = w - 13
                c.create_line(cx - 4, y + 13, cx - 1, y + 16, cx + 4, y + 9,
                              fill=T.TEXT, width=1.8, capstyle="round",
                              joinstyle="round")
