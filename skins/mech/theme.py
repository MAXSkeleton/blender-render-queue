"""「机械」外观：机械键盘画风 —— 铝灰外壳、45° 硬投影、双层键帽、OLED 屏。

画法来自 MK-75 那套键盘风格稿（mech-keyboard.html），搬到 Tkinter 上：
  外壳 case（圆角 + 上沿高光 + 下沿厚度）＋ 右下 45° 硬投影
  键帽 = 硬投影 + 底座 + 梯形顶面（按下时底座沉 3px、投影缩到 1px）
  三种键：字母键（银灰）/ 功能键（石墨）/ 强调键（陶土橙）
  数字、状态栏用 OLED 黑底等宽字

配色刻意压得很淡：键帽不是纯白而是笔记本外壳那种冷灰银，强调色是哑光陶土橙，
整屏只有「铝灰 / 石墨 / 一点橙」三种东西。
"""
import math
import tkinter as tk
from tkinter import font as tkfont

# --- 颜色 ---------------------------------------------------------------
# 整屏只有三种东西：铝灰（外壳 / 字母键）、石墨（功能键 / OLED）、一点陶土橙。
# 键帽不用纯白 —— 用笔记本铝合金那种冷灰银，橙色也压成哑光，避免刺眼。
BG = "#a0a4a9"             # 桌面底（面板之间的缝）
PANEL = "#b9bcc1"          # 外壳 / 面板
PANEL_HOVER = "#c3c6ca"
HEADER = PANEL
HEADER_HOVER = "#c5c8cc"
CASE_HI = "#d3d6d9"        # 外壳上沿高光
CASE_EDGE = "#92969c"      # 外壳下沿厚度
PLATE = "#a6aab0"          # 定位板（队列区底）
BORDER = "#888d93"
BORDER_SOFT = "#9da1a7"

KEY_TOP = "#dfe1e4"        # 字母键：笔记本铝银，顶面 / 底座 / 文字 / 高光
KEY_BASE = "#9da1a7"
KEY_TEXT = "#2b2d31"
KEY_HI = "#f0f1f3"
MOD_TOP = "#4b4e53"        # 功能键（石墨）
MOD_BASE = "#313336"
MOD_TEXT = "#e2e4e6"
MOD_HI = "#64686d"
MOD_DIM = "#989ca2"        # 功能键上的次要文字
ACC_TOP = "#b5542f"        # 强调键（哑光陶土橙）
ACC_BASE = "#8a3f24"
ACC_TEXT = "#f7f3ef"
ACC_HI = "#cc7d58"
DIS_TOP = "#c0c3c7"        # 禁用键：平贴、没有投影
DIS_BASE = "#b3b6bb"
DIS_TEXT = "#72767c"

TEXT = "#26282c"
MUTED = "#4d5157"
DIM = "#6f7379"
ACCENT = ACC_TOP
ACCENT_HOVER = "#c0603a"
ACCENT_DIM = ACC_BASE
ACCENT_TEXT = "#f7f3ef"
ORANGE = "#b5542f"         # 浅底上也要看得见的橙（进度条 / 倒计时）
BLUE = "#4a7fb0"
OK = "#2e8b68"
ERR = "#b54a3c"
ON_MARK = "#f7f3ef"       # 图标里压在橙色上的浅色
TIP_BG = "#2b2d31"
TIP_TEXT = "#eceeef"

OLED = "#121315"           # OLED 屏
OLED_TEXT = "#eceeef"
OLED_DIM = "#63676d"

STATUS_BG = OLED           # 状态栏就是一条 OLED
STATUS_FG = OLED_TEXT
STATUS_EDGE = "#08090a"
STATUS_ACCENT = "#d9825f"

DARK_UI = False            # 浅色外观：标题栏别压成深色

SHADOW_INK = "#1c1e21"     # 硬投影的颜色（按透明度压在底色上）
SHADOW_ALPHA = 0.32

HOVER_TINT = "#f6f7f8"     # 悬停时键帽往这个色提亮（不是纯白，免得一悬停就刺眼）

# --- 字体 ---------------------------------------------------------------
FAMILY = "Microsoft YaHei UI"
MONO = "Consolas"
F_TITLE = (FAMILY, 10, "bold")
F_BODY = (FAMILY, 9)
F_BOLD = (FAMILY, 9, "bold")
F_SMALL = (FAMILY, 8)
F_CHIP = (FAMILY, 8, "bold")
F_MONO = (MONO, 9)


def mix(c1: str, c2: str, t: float) -> str:
    """在两个 #rrggbb 之间线性插值。"""
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shadow_on(bg: str, alpha: float = SHADOW_ALPHA) -> str:
    """硬投影压在某个底色上之后的实色（Tk 没有 alpha，预先算好）。"""
    return mix(bg, SHADOW_INK, alpha)


def rounded_points(x1, y1, x2, y2, r, steps=5, corners="tl tr br bl"):
    """圆角矩形顶点序列（顺时针）。corners 里没列出的角保持直角。"""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    want = set(corners.split())
    pts = []
    spec = (("tr", x2 - r, y1 + r, -90), ("br", x2 - r, y2 - r, 0),
            ("bl", x1 + r, y2 - r, 90), ("tl", x1 + r, y1 + r, 180))
    for name, cx, cy, a0 in spec:
        if name in want and r > 0:
            for i in range(steps + 1):
                a = math.radians(a0 + 90.0 * i / steps)
                pts.extend((cx + r * math.cos(a), cy + r * math.sin(a)))
        else:
            corner = {"tr": (x2, y1), "br": (x2, y2), "bl": (x1, y2), "tl": (x1, y1)}[name]
            pts.extend(corner)
    return pts


def round_rect(canvas, x1, y1, x2, y2, r, fill, outline=None, width=1, tags=(),
               corners="tl tr br bl"):
    return canvas.create_polygon(
        rounded_points(x1, y1, x2, y2, r, corners=corners), fill=fill,
        outline=outline or fill, width=width, tags=tags, joinstyle="round")


def chevron(canvas, x, y, direction, color, size=4.0, width=1.5, tags=()):
    """细线折角箭头：direction 取 down / right / up / left。"""
    s = size
    if direction == "down":
        pts = (x - s, y - s * 0.5, x, y + s * 0.5, x + s, y - s * 0.5)
    elif direction == "up":
        pts = (x - s, y + s * 0.5, x, y - s * 0.5, x + s, y + s * 0.5)
    elif direction == "left":
        pts = (x + s * 0.5, y - s, x - s * 0.5, y, x + s * 0.5, y + s)
    else:
        pts = (x - s * 0.5, y - s, x + s * 0.5, y, x - s * 0.5, y + s)
    return canvas.create_line(*pts, fill=color, width=width, capstyle="round",
                              joinstyle="round", tags=tags)


# --- 键帽 ---------------------------------------------------------------
_KINDS = {
    "alpha": (KEY_TOP, KEY_BASE, KEY_HI, KEY_TEXT),
    "mod": (MOD_TOP, MOD_BASE, MOD_HI, MOD_TEXT),
    "accent": (ACC_TOP, ACC_BASE, ACC_HI, ACC_TEXT),
    "dis": (DIS_TOP, DIS_BASE, DIS_TOP, DIS_TEXT),
}

KEY_SHADOW = 4      # 硬投影偏移（也是控件要给投影留的边）
KEY_DEPTH = 5       # 底座露出来的厚度
KEY_SINK = 3        # 按下时底座下沉的距离


def key_fg(kind):
    """键帽上的文字颜色。"""
    return _KINDS.get(kind, _KINDS["alpha"])[3]


def key(c, x1, y1, x2, y2, kind="alpha", down=False, hover=False, bg=None,
        depth=KEY_DEPTH, r=6, tags=(), top_tags=()):
    """画一枚键帽：45° 硬投影 + 底座 + 梯形顶面。

    返回顶面的内框 (tx1, ty1, tx2, ty2)，文字画在它的中心。
    调用方必须给右下各留 KEY_SHADOW 像素，否则投影会被控件边界切掉。
    top_tags 只打在顶面上 —— 悬停改色时只动顶面，投影和底座保持原样。
    """
    top, base, hi, _ = _KINDS.get(kind, _KINDS["alpha"])
    if hover and kind != "dis":
        k = 0.55 if kind == "alpha" else 0.14
        top = mix(top, HOVER_TINT, k)
        base = mix(base, HOVER_TINT, k * 0.45)
    if kind == "dis":
        round_rect(c, x1, y1, x2, y2, r, fill=base, tags=tags)
        tx1, ty1, tx2, ty2 = x1 + 3, y1 + 3, x2 - 3, y2 - depth + 1
    else:
        off = 1 if down else KEY_SHADOW
        dx = KEY_SINK if down else 0
        round_rect(c, x1 + off, y1 + off, x2 + off, y2 + off, r,
                   fill=shadow_on(bg or PANEL), tags=tags)
        round_rect(c, x1 + dx, y1 + dx, x2 + dx, y2 + dx, r, fill=base, tags=tags)
        tx1, ty1, tx2, ty2 = x1 + dx + 3, y1 + dx + 3, x2 + dx - 3, y2 + dx - depth
    # 梯形顶面：上窄下宽，跟真键帽一个透视
    c.create_polygon(tx1 + 3, ty1, tx2 - 3, ty1, tx2, ty2, tx1, ty2,
                     fill=top, outline=top, tags=tuple(tags) + tuple(top_tags),
                     joinstyle="round")
    c.create_line(tx1 + 5, ty1 + 1, tx2 - 5, ty1 + 1, fill=hi, width=1, tags=tags)
    return tx1, ty1, tx2, ty2


def oled(c, x1, y1, x2, y2, r=6, tags=()):
    """一块内嵌的 OLED 屏：黑底 + 顶部一圈很淡的内阴影。"""
    round_rect(c, x1, y1, x2, y2, r, fill=OLED, tags=tags)
    c.create_line(x1 + r, y1 + 1, x2 - r, y1 + 1, fill="#242220", width=1, tags=tags)
    return x1, y1, x2, y2


def font_obj(size=9, weight="normal", family=None):
    return tkfont.Font(family=family or FAMILY, size=size, weight=weight)


def ellipsis(font, text, max_w):
    """按像素宽度截断并加省略号。"""
    if not text or max_w <= 0:
        return ""
    if font.measure(text) <= max_w:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if font.measure(text[:mid] + "…") <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + "…"


# 共用控件（skins/menu.py）用的 token
MENU_BG = KEY_TOP
MENU_HOVER = "#eceef0"
MENU_EDGE = BORDER
MENU_SEL_MIX = 0.18
