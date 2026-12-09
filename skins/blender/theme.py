"""Blender 风格主题：颜色、字体、绘图小工具。

色值全部从 Blender 4.x/5.x 深色界面截图里取样得到，不是凭感觉调的：
  编辑器底色 #303030 / 面板 #3d3d3d / 控件 #545454 / 内嵌输入框 #1d1d1d
  选中蓝 #4772b3 / 活动橙 #e19658 / 正文 #e4e4e4 / 图标 #a0a0a0
  折叠行之间是「一亮一暗」两条 1px 线（#4a4a4a 压在 #303030 上）
"""
import math
import tkinter as tk

from ..draw import (chevron, ellipsis, font_obj, mix, round_rect,  # noqa: F401
                    rounded_points)
from tkinter import font as tkfont

# --- 颜色 ---------------------------------------------------------------
BG = "#303030"             # 窗口 / 编辑器底色
PANEL = "#3d3d3d"          # 面板（折叠框）底色
PANEL_HOVER = "#484848"    # 面板标题条悬停
HEADER = PANEL             # 折叠框标题条（Blender 里与面板同色）
HEADER_HOVER = PANEL_HOVER
FIELD = "#545454"          # 按钮 / 数字框等凸起控件
FIELD_HOVER = "#626262"
FIELD_DISABLED = "#464646"
INSET = "#1d1d1d"          # 内嵌输入框（搜索框那种）
INSET_BORDER = "#545454"
WELL = "#282828"           # 勾选框 / 单选的「凹坑」
WELL_DISABLED = "#333333"
ON = "#e6e6e6"             # 勾选框 / 单选打开时的亮填充
ON_MARK = "#303030"        # 亮填充上的勾 / 点
BORDER = "#4a4a4a"         # 亮分隔线
BORDER_SOFT = "#303030"    # 暗分隔线（压在亮线下面，形成细凹槽）
CARD = "#545454"           # 任务卡（等同 UI list item）
CARD_HOVER = "#626262"
CARD_ACTIVE = "#655c54"    # 渲染中的任务卡：往活动橙偏一点
TEXT = "#e4e4e4"
MUTED = "#b4b4b4"
DIM = "#8a8a8a"
CARD_TEXT = "#e4e4e4"      # 卡片上的文字（底色更亮，所以次级色也要跟着提亮）
CARD_MUTED = "#cbcbcb"
CARD_DIM = "#adadad"
ACCENT = "#4772b3"         # Blender 选中蓝
ACCENT_HOVER = "#5686c8"
ACCENT_DIM = "#334d80"
ACCENT_TEXT = "#ffffff"
ORANGE = "#e19658"         # Blender 活动橙
ORANGE_DIM = "#8a6238"
BLUE = ACCENT
OK = "#71b06a"
ERR = "#d0625a"
TIP_BG = "#282828"
STATUS_BG = "#282828"

# --- 字体 ---------------------------------------------------------------
FAMILY = "Microsoft YaHei UI"
F_TITLE = (FAMILY, 10)
F_BODY = (FAMILY, 9)
F_BOLD = (FAMILY, 9, "bold")
F_SMALL = (FAMILY, 8)
F_CHIP = (FAMILY, 8, "bold")


MENU_BG = INSET
MENU_HOVER = mix(INSET, "#ffffff", 0.12)
MENU_EDGE = INSET_BORDER
MENU_SEL_MIX = 0.55

# 共用控件（skins/controls.py）的几何与线宽，颜色仍用上面的 token
STYLE = {
    "tip_pad": (9, 6), "tip_delay": 320, "stroke": 1.0,
    "iconbtn_size": (26, 22), "iconbtn_scale": 1.0,
    "btn_h": 24, "btn_pad": 22, "btn_icon_w": 16, "btn_icon_cx": 13,
    "btn_icon_gap": 12, "btn_icon_scale": 0.9, "btn_radius": 4,
    "btn_bold_primary": False, "btn_primary_fg": ACCENT_TEXT,
    "btn_disabled_fill": FIELD_DISABLED, "btn_disabled_border": None,
    "check_h": 20, "check_w": 24, "check_box": 14, "check_top": 3, "check_left": 1,
    "check_pad": 7, "check_radius": 3, "check_on_fill": ON, "check_on_border": None,
    "check_mark": ON_MARK, "check_mark_w": 1.9, "check_off_fill": FIELD,
    "check_off_border": None,
    "radio_h": 20, "radio_w": 24, "radio_r": 7, "radio_left": 1, "radio_pad": 7,
    "radio_style": "fill",
}
STYLE.update({
    "sec_bg": BG, "sec_header_h": 27, "sec_header_bg": BG, "sec_flat": False,
    "sec_grip": True, "sec_footer": 5, "sec_body_pad": (10, (0, 9)),
    "step_mode": "inline", "step_w": 58, "step_edge": 18,
})
STYLE.update({
    "qv_gap": 6, "qv_pad": (0, 10), "qv_radius": 4, "qv_stripe": True,
    "qv_thumb": FIELD, "qv_del": CARD_MUTED, "qv_text": CARD_TEXT, "qv_path": CARD_DIM,
    "qv_out": CARD_MUTED, "qv_out_hover": ON, "qv_chip_style": "tint",
    "qv_prog": ORANGE, "qv_prog_inset": 12, "qv_drag_tint": 0.18, "qv_hover_tint": 0.06,
})
