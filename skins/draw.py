"""绘图工具：两套皮肤共用的一份实现。

只有"怎么画"在这里；"画什么颜色"由各皮肤的 theme 提供 token。
blender 的 ``rounded_points`` 多一个 corners 参数（面板头只圆上面两角），
这里统一保留该参数，native 用默认值即可。
"""

import math
import tkinter.font as tkfont

FAMILY = "Microsoft YaHei UI"


def mix(c1: str, c2: str, t: float) -> str:
    """在两个 #rrggbb 之间线性插值。"""
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rounded_points(x1, y1, x2, y2, r, steps=5, corners="tl tr br bl"):
    """圆角矩形顶点序列（顺时针）。

    corners 里没列出的角保持直角 —— 用来画「只有上边圆角」的面板头、
    「只有下边圆角」的面板尾。
    """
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
    """Blender 那种细线折角箭头：direction 取 down / right / up / left。"""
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


def font_obj(size=9, weight="normal"):
    return tkfont.Font(family=FAMILY, size=size, weight=weight)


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
