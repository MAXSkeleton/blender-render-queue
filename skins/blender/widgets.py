"""自绘控件：折叠框、提示气泡、复选框、单选、步进数字框、队列列表。

全部用 Canvas 画，避免 ttk 主题在深色下的白边与系统色块。
配色与层次对齐 Blender 4.x/5.x 深色界面：
  编辑器底 #303030 → 面板 #3d3d3d（圆角 4）→ 控件 #545454（圆角 4，无描边）
  打开态用亮填充 #e6e6e6 + 深色勾，主按钮用选中蓝 #4772b3，活动态用橙 #e19658
"""
import tkinter as tk

from . import theme as T
from ..menu import Dropdown, RadioGroup  # noqa: F401 共用实现
from ..controls import (CheckBox, IconButton, QueueView, Radio, Section,
                        Stepper, TextButton, Tooltip, draw_icon)  # noqa: F401


# --------------------------------------------------------------------------
# 提示气泡：悬停出现，移开立即消失
# --------------------------------------------------------------------------
