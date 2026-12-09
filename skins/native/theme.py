"""「原生」外观：最初那一版的配色 —— 深色底 + 橙色强调、描边卡片。

app.py 对两套外观一视同仁，所以这里补了几个与「原版」对齐的别名。
"""
import math
import tkinter as tk

from ..draw import (chevron, ellipsis, font_obj, mix, round_rect,  # noqa: F401
                    rounded_points)
from tkinter import font as tkfont

# --- 颜色 ---------------------------------------------------------------
BG = "#1d1d1d"            # 窗口底色
PANEL = "#232323"         # 面板区域
HEADER = "#2c2c2c"        # 折叠框标题条
HEADER_HOVER = "#383838"  # 标题条悬停
BORDER = "#3b3b3b"        # 描边
BORDER_SOFT = "#303030"   # 次级描边
CARD = "#272727"          # 任务卡
CARD_HOVER = "#2f2f2f"
CARD_ACTIVE = "#312a22"   # 渲染中的卡片（暖色）
TEXT = "#e6e6e6"
MUTED = "#a0a0a0"
DIM = "#6d6d6d"
ACCENT = "#e88a2c"        # Blender 橙
ACCENT_HOVER = "#f79b3d"
ACCENT_DIM = "#8a5a26"
BLUE = "#4772b3"
OK = "#71b06a"
ERR = "#d06a5f"

# --- 与「原版」对齐的别名（app.py 共用同一套逻辑） -----------------------
STATUS_BG = PANEL         # 这一版状态栏跟面板同色
ORANGE = ACCENT           # 「渲染中 / 定时」用的暖色
ON_MARK = "#1d1d1d"       # 图标里压在橙色上的深色

# --- 字体 ---------------------------------------------------------------
FAMILY = "Microsoft YaHei UI"
F_TITLE = (FAMILY, 10, "bold")
F_BODY = (FAMILY, 9)
F_BOLD = (FAMILY, 9, "bold")
F_SMALL = (FAMILY, 8)
F_CHIP = (FAMILY, 8, "bold")


MENU_BG = CARD
MENU_HOVER = CARD_HOVER
MENU_EDGE = BORDER
MENU_SEL_MIX = 0.28

# 共用控件（skins/controls.py）的几何与线宽，颜色仍用上面的 token
STYLE = {
    "tip_pad": (8, 5), "tip_delay": 320, "stroke": 1.0,
    "iconbtn_size": (26, 24), "iconbtn_scale": 1.0,
    "btn_h": 26, "btn_pad": 26, "btn_icon_w": 18, "btn_icon_cx": 13,
    "btn_icon_gap": 7, "btn_icon_scale": 1.0, "btn_radius": 4,
    "btn_bold_primary": True, "btn_primary_fg": "#1a1a1a", "btn_primary_border": True,
    "btn_fill": "#2e2e2e", "btn_fill_hover": CARD_HOVER, "btn_fg": "#d8d8d8",
    "btn_border": BORDER, "btn_disabled_fill": "#262626",
    "btn_disabled_border": BORDER_SOFT,
    "check_h": 22, "check_w": 28, "check_box": 14, "check_top": 4, "check_left": 1,
    "check_pad": 8, "check_radius": 3, "check_on_fill": ACCENT, "check_on_border": ACCENT,
    "check_mark": "#ffffff", "check_mark_w": 1.7, "check_off_fill": BG,
    "check_off_border": BORDER,
    "radio_h": 22, "radio_w": 28, "radio_r": 6.5, "radio_left": 1, "radio_pad": 7,
    "radio_style": "outline",
}
STYLE.update({
    "sec_bg": PANEL, "sec_header_h": 30, "sec_header_bg": HEADER, "sec_flat": True,
    "sec_detail": True, "sec_hover_fill": True, "sec_body_pad": (10, (8, 10)),
    "step_mode": "triple", "step_w": 52, "step_disabled_bg": "#202020",
})
STYLE.update({
    "qv_gap": 8, "qv_pad": (8, 12), "qv_radius": 5, "qv_border": True,
    "qv_thumb": "#4a4a4a", "qv_del": MUTED, "qv_text": TEXT, "qv_path": DIM,
    "qv_out": MUTED, "qv_out_hover": ACCENT, "qv_chip_style": "solid",
    "qv_prog": ACCENT, "qv_prog_style": "solid", "qv_prog_inset": 8,
    "qv_drag_tint": 0.16, "qv_hover_tint": 0.05,
})
