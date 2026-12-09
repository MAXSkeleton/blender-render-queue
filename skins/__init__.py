"""外观（皮肤）注册表。

每套外观是一个独立的小包，里面自带 theme（配色 / 绘图工具）和 widgets（自绘控件），
两者成套匹配，切换外观时由 app 整体重建界面。

  blender —— 「原版」：色值从 Blender 4.x/5.x 深色界面截图逐像素取样得到
  native  —— 「原生」：最初那一版的深色 + 橙色强调
  mech    —— 「机械」：机械键盘画风（浅色外壳 + 45° 硬投影 + 键帽 + OLED 屏），
              画法与上面两套差别太大，自带一份 widgets，不走共用控件内核
"""
import importlib

# 静态导入（PyInstaller 才能在打包时看见它们，动态 import 会被漏掉）
from . import controls                  # noqa: E402
from . import menu                      # noqa: E402
from .blender import theme as _bt        # noqa: E402
from .blender import widgets as _bw      # noqa: E402
from .native import theme as _nt         # noqa: E402
from .native import widgets as _nw       # noqa: E402

_BUILTIN = {
    "blender": (_bt, _bw),
    "native": (_nt, _nw),
}

# key -> (显示名, 说明)
SKINS = {
    "blender": ("原版", "Blender 4.x/5.x 实测配色：平涂控件、亮底勾选、选中蓝主按钮"),
    "native": ("原生", "最初版本：深色底 + 橙色强调、描边卡片、常驻 −/+ 数字框"),
}

# 「机械」是自带整套画法的皮肤；缺文件时自动跳过，不影响另外两套
try:
    from .mech import theme as _mt        # noqa: E402
    from .mech import widgets as _mw      # noqa: E402
    _BUILTIN["mech"] = (_mt, _mw)
    SKINS["mech"] = ("机械", "机械键盘画风：铝灰外壳、键帽按钮、OLED 数字屏、45° 硬投影")
except Exception:                        # noqa: BLE001 —— 皮肤可选，缺了就当没有
    pass

DEFAULT = "blender"



def load(name):
    """返回 (theme 模块, widgets 模块)。名字不认识时回退到默认外观。"""
    if name not in SKINS:
        name = DEFAULT
    pair = _BUILTIN.get(name)
    if pair:
        theme, widgets = pair
    else:
        pkg = f"{__name__}.{name}"
        theme = importlib.import_module(f"{pkg}.theme")
        widgets = importlib.import_module(f"{pkg}.widgets")
    controls.T = theme          # 共用控件内核拿到当前皮肤的配色与 STYLE
    menu.T = theme
    return theme, widgets
